"""AIService — dedicated Gemini API integration.

Wraps Google's Generative Language SDK (``google-generativeai``) behind a
clean, testable interface:

* API key read from constructor arg or env (never logged/persisted);
* lazy SDK import so the app runs even if the SDK isn't installed;
* retry with exponential backoff on transient/rate-limit errors;
* graceful, typed errors (:class:`AINotConfiguredError`,
  :class:`RateLimitError`, :class:`AIServiceError`);
* structured JSON mode + validation helpers in :mod:`studyspark.ai.schemas`.

The single network boundary is :meth:`_call_model`, which tests mock.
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
        self._api_key = (api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip() or None
        self.model = (model or os.environ.get("GEMINI_MODEL") or DEFAULT_MODEL).strip()
        self.max_retries = max(0, int(max_retries))
        self.timeout = int(timeout)
        self.demo_mode = bool(demo_mode)
        self._configured = False

    # ------------------------------------------------------------------
    # Introspection
    # ------------------------------------------------------------------
    @property
    def available(self) -> bool:
        """Whether real Gemini calls can be attempted. Never reveals key."""
        return bool(self._api_key)

    @property
    def model_tag(self) -> str:
        return f"{AI_MODEL_TAG_PREFIX}:{self.model}" if self.available else "demo-offline"

    def masked_status(self) -> str:
        return "Configured" if self.available else "Not configured"

    # ------------------------------------------------------------------
    # SDK plumbing (single network boundary; mock this in tests)
    # ------------------------------------------------------------------
    def _ensure_configured(self) -> Any:
        """Lazily import + configure the SDK; return the model instance."""
        if not self._api_key:
            raise AINotConfiguredError(
                "No Gemini API key configured. Set GEMINI_API_KEY in your .env file. "
                "See Settings for setup instructions. Non-AI features still work in demo mode."
            )
        try:
            import google.generativeai as genai  # type: ignore
        except Exception as exc:  # pragma: no cover
            raise AIServiceError(
                "The `google-generativeai` package is not installed. "
                "Install it with `pip install google-generativeai`."
            ) from exc

        if not self._configured:
            genai.configure(api_key=self._api_key)
            self._configured = True

        try:
            return genai.GenerativeModel(self.model)
        except Exception as exc:
            raise AIServiceError(f"Could not initialize Gemini model '{self.model}': {exc}") from exc

    def _call_model(self, prompt: str, temperature: float, max_output_tokens: int, json_mode: bool) -> str:
        """Perform one raw model call. Returns text. (Mock point.)"""
        model = self._ensure_configured()
        generation_config: dict[str, Any] = {
            "temperature": temperature,
            "max_output_tokens": max_output_tokens,
        }
        if json_mode:
            generation_config["response_mime_type"] = "application/json"
        try:
            response = model.generate_content(prompt, generation_config=generation_config)
        except TypeError:
            # older SDKs without response_mime_type
            generation_config.pop("response_mime_type", None)
            response = model.generate_content(prompt, generation_config=generation_config)

        text = getattr(response, "text", None)
        if text:
            return text
        # Some responses carry parts instead of `.text`.
        try:
            parts = response.candidates[0].content.parts  # type: ignore[attr-defined]
            joined = "".join(getattr(p, "text", "") for p in parts)
            if joined:
                return joined
        except Exception:
            pass
        raise AIServiceError("Gemini returned an empty response.")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def generate_text(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_output_tokens: int = 2048,
    ) -> str:
        """Generate plain text with retry + graceful error handling."""
        if not self.available:
            raise AINotConfiguredError(
                "No Gemini API key configured. Set GEMINI_API_KEY in .env."
            )
        return self._with_retry(prompt, temperature, max_output_tokens, json_mode=False)

    def generate_json(
        self,
        prompt: str,
        temperature: float = 0.4,
        max_output_tokens: int = 4096,
    ) -> Any:
        """Generate and parse structured JSON output with retry."""
        if not self.available:
            raise AINotConfiguredError(
                "No Gemini API key configured. Set GEMINI_API_KEY in .env."
            )
        raw = self._with_retry(prompt, temperature, max_output_tokens, json_mode=True)
        return schemas.extract_json(raw)

    def ping(self) -> bool:
        """Lightweight connectivity check. Returns False on any failure."""
        try:
            out = self.generate_text("Reply with the single word: OK", temperature=0.0, max_output_tokens=8)
            return bool(out and out.strip())
        except AIServiceError:
            return False
        except Exception:  # pragma: no cover - defensive
            return False

    # ------------------------------------------------------------------
    # Retry internals
    # ------------------------------------------------------------------
    def _with_retry(self, prompt: str, temperature: float, max_output_tokens: int, json_mode: bool) -> str:
        # Cap input size defensively.
        safe_prompt = prompt if len(prompt) <= MAX_NOTE_CHARS_FOR_AI + 4000 else prompt[: MAX_NOTE_CHARS_FOR_AI + 4000]
        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                return self._call_model(safe_prompt, temperature, max_output_tokens, json_mode)
            except (AINotConfiguredError,):
                raise
            except Exception as exc:  # classify + retry transient
                last_exc = exc
                kind = self._classify(exc)
                if kind == "ratelimit":
                    # one short backoff then raise typed error
                    if attempt < self.max_retries:
                        time.sleep(min(2.0 * (attempt + 1), 8.0))
                        continue
                    raise RateLimitError(
                        "Gemini rate limit or quota reached. Please wait and try again, "
                        "or reduce request size."
                    ) from exc
                if kind == "transient" and attempt < self.max_retries:
                    time.sleep(min(0.5 * (2 ** attempt), 8.0))
                    continue
                # non-transient or out of retries
                raise AIServiceError(self._friendly_message(exc)) from exc
        # Should not reach here.
        raise AIServiceError(self._friendly_message(last_exc or Exception("unknown")))

    @staticmethod
    def _classify(exc: Exception) -> str:
        msg = str(exc).lower()
        name = type(exc).__name__.lower()
        if any(t in msg or t in name for t in (
            "rate limit", "rate_limit", "ratelimit", "rate-limit", "quota",
            "429", "resourceexhausted", "resource_exhausted", "too many requests",
        )):
            return "ratelimit"
        if any(t in msg or t in name for t in (
            "timeout", "timed out", "deadline", "503", "500", "502", "504",
            "unavailable", "internal", "connection", "temporarily", "reset",
        )):
            return "transient"
        return "fatal"

    def _friendly_message(self, exc: Exception) -> str:
        msg = str(exc)
        # Never leak the API key in any surfaced/logged message.
        if self._api_key:
            msg = msg.replace(self._api_key, "***")
        low = msg.lower()
        if "api key" in low or "api_key" in low or "permission" in low or "401" in low or "403" in low:
            return ("Gemini rejected the request (authentication). Check that GEMINI_API_KEY "
                    "is valid and has access to the selected model.")
        if "not found" in low or "404" in low:
            return "Gemini model not found. Check GEMINI_MODEL in your settings."
        if "blocked" in low or "safety" in low:
            return "Gemini declined to answer this content for safety reasons. Try rephrasing."
        safe = msg if len(msg) < 300 else msg[:300] + "…"
        return f"Gemini request failed: {safe}"
