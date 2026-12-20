"""Сборка самодостаточного .exe через PyInstaller.

Результат: dist/MSEPresenter.exe + dist/mse_valid.dat рядом.
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
BUILD = ROOT / "build"
EXE_NAME = "MSEPresenter"
ENTRY = ROOT / "main.py"
DATA_FILE = ROOT / "mse_valid.dat"


def main():
    if not ENTRY.exists():
        sys.exit(f"Не найден {ENTRY}")
    if not DATA_FILE.exists():
        sys.exit(f"Не найден {DATA_FILE}. Сначала запустите convert_csv.py")

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name", EXE_NAME,
        "--distpath", str(DIST),
        "--workpath", str(BUILD),
        "--specpath", str(BUILD),
        str(ENTRY),
    ]
    print("Запуск:", " ".join(cmd))
    subprocess.check_call(cmd)

    # Кладём .dat рядом с .exe
    target_dat = DIST / DATA_FILE.name
    shutil.copy2(DATA_FILE, target_dat)
    print(f"Готово: {DIST / (EXE_NAME + '.exe')}")
    print(f"Данные: {target_dat}")


if __name__ == "__main__":
    main()
