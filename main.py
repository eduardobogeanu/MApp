"""
Punctul de intrare al aplicației.

O aplicație Streamlit se pornește normal cu `streamlit run app.py`.
Fișierul acesta permite și varianta clasică `python main.py`: verifică
dependențele și apoi pornește serverul Streamlit pentru app.py.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
REQUIRED_PACKAGES = ["streamlit", "pandas", "plotly"]


def missing_packages() -> list[str]:
    """Lista pachetelor necesare care nu sunt instalate."""
    return [name for name in REQUIRED_PACKAGES if importlib.util.find_spec(name) is None]


def main() -> int:
    missing = missing_packages()
    if missing:
        print(f"Lipsesc pachetele: {', '.join(missing)}")
        print("Instalează-le cu:  pip install -r requirements.txt")
        return 1

    command = [sys.executable, "-m", "streamlit", "run", str(PROJECT_DIR / "app.py"), *sys.argv[1:]]
    print("Pornesc aplicația... (oprire cu Ctrl+C)")
    try:
        # cwd=PROJECT_DIR ca Streamlit să găsească tema din .streamlit/config.toml
        return subprocess.run(command, cwd=PROJECT_DIR).returncode
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
