"""Run the same verified Ollama assistant used by the web application."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from reporting.pm_assistant import main, verify  # noqa: E402, F401

if __name__ == "__main__":
    main()
