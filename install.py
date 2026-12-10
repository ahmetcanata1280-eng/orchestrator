#!/usr/bin/env python3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV_DIR = ROOT / ".venv"


def main() -> None:
    if sys.version_info < (3, 9):
        print("Hata: Python 3.9 veya uzeri gereklidir.")
        sys.exit(1)

    if not VENV_DIR.exists():
        print("[1/2] Izole Python ortami (.venv) olusturuluyor...")
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV_DIR)])
    else:
        print("[1/2] Mevcut .venv bulundu.")

    venv_python = VENV_DIR / "bin" / "python3"
    print("[2/2] Kurulum sihirbazi baslatiliyor...")
    subprocess.check_call([str(venv_python), "-m", "orchestrator.cli", "setup"], cwd=str(ROOT))


if __name__ == "__main__":
    main()
