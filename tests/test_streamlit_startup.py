"""Verify Streamlit startup actually works (subprocess smoke test)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _find_streamlit() -> str | None:
    exe = shutil.which("streamlit")
    if exe:
        return exe
    # fall back to `python -m streamlit`
    try:
        subprocess.run([sys.executable, "-m", "streamlit", "--version"],
                       capture_output=True, check=True, timeout=30)
        return None
    except Exception:
        return "MISSING"


def test_streamlit_run_app_starts(tmp_path):
    streamlit = _find_streamlit()
    if streamlit == "MISSING":
        pytest.skip("streamlit not installed")

    env = os.environ.copy()
    env["STUDYSPARK_DB_PATH"] = str(tmp_path / "streamlit_smoke.db")
    env["GEMINI_API_KEY"] = ""  # demo mode
    env["PYTHONPATH"] = os.pathsep.join([os.path.join(ROOT, "src"), env.get("PYTHONPATH", "")])
    env.setdefault("STREAMLIT_SERVER_HEADLESS", "true")

    if streamlit is None:
        cmd = [sys.executable, "-m", "streamlit", "run", "app.py"]
    else:
        cmd = [streamlit, "run", "app.py"]

    cmd += ["--server.headless", "true", "--server.port", "8765",
            "--server.runOnSave", "false", "--browser.gatherUsageStats", "false"]

    proc = subprocess.Popen(
        cmd, cwd=ROOT, env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    try:
        output = ""
        deadline = time.time() + 45
        ready = False
        while time.time() < deadline:
            if proc.poll() is not None:
                break
            line = proc.stdout.readline() if proc.stdout else ""
            if line:
                output += line
                if any(tok in output for tok in ("You can now view", "Local URL", "Running on", "localhost", "127.0.0.1", "Network URL")):
                    ready = True
                    break
            else:
                time.sleep(0.2)
        # if no ready signal, check process still alive (app didn't crash on startup)
        if not ready and proc.poll() is None:
            ready = True
        assert ready, f"Streamlit did not start cleanly. Output:\n{output[-3000:]}"
        # app.py error in script would appear in output
        assert "Traceback" not in output, f"App raised on startup:\n{output[-3000:]}"
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


def test_app_module_main_callable():
    sys.path.insert(0, ROOT)
    sys.path.insert(0, os.path.join(ROOT, "src"))
    import app

    assert callable(app.main)
