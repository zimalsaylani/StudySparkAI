
"""AIService — dedicated Gemini API integration.

Uses Google's modern google-genai SDK behind a clean, testable interface.
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any

from studyspark.ai import schemas
from studyspark.constants import AI_MODEL_TAG_PREFIX, MAX_NOTE_CHARS_FOR_AI

log = logging.getLogger("studyspark.ai")

DEFAULT_MODEL = "gemini-3.5-flash-lite"


class AIServiceError(Exception):
    """Base error for AI service failures (already user-safe)."""


class AINotConfiguredError(AIServiceError):
    """No API key configured."""


class RateLimitError(AIServiceError):
    """Provider rate limit / quota exceeded."""


class AIService:
    """Facade over the Gemini model."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        max_retries: int = 3,
        timeout: int = 60,
        demo_mode: bool = True,
    ) -> None:
        self._api_key = (
            api_key
            or os.environ.get("GEMINI_API_KEY")
            or os.environ.get("GOOGLE_API_KEY")
            or ""
        ).strip() or None

        self.model = (
            model or os.environ.get("GEMINI_MODEL") or DEFAULT_MODEL
        ).strip()

        self.max_retries = max(0, int(max_retries))
        self.timeout = int(timeout)
        self.demo_mode = bool(demo_mode)

        self._client: Any | None = None

    # ---------------------------------------------------------
    # Introspection
    # ---------------------------------------------------------

    @property
    def available(self) -> bool:
        """Whether real Gemini calls can be attempted."""
        return bool(self._api_key)

    @property
    def model_tag(self) -> str:
        return (
            f"{AI_MODEL_TAG_PREFIX}:{self.model}"
            if self.available
            else "demo-offline"
        )

    def masked_status(self) -> str:
        return "Configured" if self.available else "Not configured"

    # ---------------------------------------------------------
    # SDK plumbing
    # ---------------------------------------------------------

    def _ensure_configured(self) -> Any:
        """Lazily create and return the Gemini client."""

        if not self._api_key:
            raise AINotConfiguredError(
                "No Gemini API key configured. Set GEMINI_API_KEY "
                "in Streamlit Secrets or your .env file."
            )

        try:
            from google import genai
        except Exception as exc:
            raise AIServiceError(
                "The `google-genai` package is not installed. "
                "Add google-genai to requirements.txt."
            ) from exc

        if self._client is None:
            try:
                self._client = genai.Client(api_key=self._api_key)
            except Exception as exc:
                raise AIServiceError(
                    f"Could not initialize Gemini client: {exc}"
                ) from exc

        return self._client

    def _call_model(
        self,
        prompt: str,
        temperature: float,
        max_output_tokens: int,
        json_mode: bool,
    ) -> str:
        """Perform one raw Gemini API call. This is the mock point."""

        client = self._ensure_configured()

        from google.genai import types

        config_values: dict[str, Any] = {
            "temperature": temperature,
            "max_output_tokens": max_output_tokens,
        }

        if json_mode:
            config_values["response_mime_type"] = "application/json"

        config = types.GenerateContentConfig(**config_values)

        response = client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=config,
        )

        response_text = getattr(response, "text", None)

        if response_text:
            return response_text

        try:
            parts = response.candidates[0].content.parts
            joined = "".join(
                getattr(part, "text", "") for part in parts
            )
            if joined:
                return joined
        except Exception:
            pass

        raise AIServiceError("Gemini returned an empty response.")

    # ---------------------------------------------------------
    # Public API
    # ---------------------------------------------------------

    def generate_text(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_output_tokens: int = 2048,
    ) -> str:
        """Generate plain text with retry and error handling."""

        if not self.available:
            raise AINotConfiguredError(
                "No Gemini API key configured. Set GEMINI_API_KEY "
                "in Streamlit Secrets or your .env file."
            )

        return self._with_retry(
            prompt, temperature, max_output_tokens, json_mode=False
        )

    def generate_json(
        self,
        prompt: str,
        temperature: float = 0.4,
        max_output_tokens: int = 4096,
    ) -> Any:
        """Generate and parse structured JSON output with retry."""

        if not self.available:
            raise AINotConfiguredError(
                "No Gemini API key configured. Set GEMINI_API_KEY "
                "in Streamlit Secrets or your .env file."
            )

        raw = self._with_retry(
            prompt, temperature, max_output_tokens, json_mode=True
        )

        return schemas.extract_json(raw)

    def ping(self) -> bool:
        """Lightweight connectivity check."""

        try:
            output = self.generate_text(
                "Reply with the single word: OK",
                temperature=0.0,
                max_output_tokens=8,
            )
            return bool(output and output.strip())

        except AIServiceError:
            return False

        except Exception:
            return False

    # ---------------------------------------------------------
    # Retry internals
    # ---------------------------------------------------------

    def _with_retry(
        self,
        prompt: str,
        temperature: float,
        max_output_tokens: int,
        json_mode: bool,
    ) -> str:

        safe_prompt = (
            prompt
            if len(prompt) <= MAX_NOTE_CHARS_FOR_AI + 4000
            else prompt[: MAX_NOTE_CHARS_FOR_AI + 4000]
        )

        last_exc: Exception | None = None

        for attempt in range(self.max_retries + 1):
            try:
                return self._call_model(
                    safe_prompt,
                    temperature,
                    max_output_tokens,
                    json_mode,
                )

            except AINotConfiguredError:
                raise

            except Exception as exc:
                last_exc = exc
                kind = self._classify(exc)

                if kind == "ratelimit":
                    if attempt < self.max_retries:
                        time.sleep(min(2.0 * (attempt + 1), 8.0))
                        continue

                    raise RateLimitError(
                        "Gemini rate limit or quota reached. "
                        "Please wait and try again."
                    ) from exc

                if kind == "transient" and attempt < self.max_retries:
                    time.sleep(min(0.5 * (2 ** attempt), 8.0))
                    continue

                raise AIServiceError(
                    self._friendly_message(exc)
                ) from exc

        raise AIServiceError(
            self._friendly_message(last_exc or Exception("unknown"))
        )

    @staticmethod
    def _classify(exc: Exception) -> str:

        message = str(exc).lower()
        name = type(exc).__name__.lower()

        if any(term in message or term in name for term in (
            "rate limit", "rate_limit", "ratelimit", "rate-limit",
            "quota", "429", "resourceexhausted",
            "resource_exhausted", "too many requests",
        )):
            return "ratelimit"

        if any(term in message or term in name for term in (
            "timeout", "timed out", "deadline", "503", "500",
            "502", "504", "unavailable", "internal",
            "connection", "temporarily", "reset",
        )):
            return "transient"

        return "fatal"

    def _friendly_message(self, exc: Exception) -> str:

        message = str(exc)

        # Never expose the API key in error messages.
        if self._api_key:
            message = message.replace(self._api_key, "***")

        low = message.lower()

        if any(term in low for term in (
            "api key", "api_key", "permission", "401", "403",
        )):
            return (
                "Gemini rejected the request (authentication). "
                "Check that GEMINI_API_KEY is valid and has "
                "access to the selected model."
            )

        if "not found" in low or "404" in low:
            return (
                "Gemini model not found. "
                "Check GEMINI_MODEL in your settings."
            )

        if "blocked" in low or "safety" in low:
            return (
                "Gemini declined to answer this content for safety "
                "reasons. Try rephrasing."
            )

        safe_message = (
            message if len(message) < 300 else message[:300] + "…"
        )

        return f"Gemini request failed: {safe_message}"
