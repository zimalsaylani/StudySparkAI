"""StudySpark AI — application entrypoint.

Run with:

    streamlit run app.py

This thin launcher makes the ``src``-based package importable, then delegates
to :class:`studyspark.app.StudySparkApp`. Keeping path setup here means the
project works regardless of the current working directory.
"""

from __future__ import annotations

import os
import sys

# --- Make the src-based package importable ---------------------------------
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(ROOT_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from studyspark.app import StudySparkApp  # noqa: E402


def main() -> None:
    """Create the application and launch the Streamlit UI."""
    app = StudySparkApp()
    app.run()


if __name__ == "__main__":
    main()
