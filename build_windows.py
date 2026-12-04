"""Build the portable Windows x64 release from the active Python installation."""

from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tkinter as tk
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
NAME = "Codex-Proxy-Patch"


def bundled_tcl_tk_args():
    root = tk.Tk()
    root.withdraw()
    try:
        libraries = (("tcl", root.tk.eval("info library"), "_tcl_data"),
                     ("tk", root.tk.eval("set tk_library"), "_tk_data"))
    finally:
        root.destroy()

    args = []
    for name, library, destination in libraries:
        if not library.startswith("//zipfs:"):
            continue
        # PyInstaller needs real directories when Tcl/Tk 9 comes from ZIP mounts.
        archives = sorted((Path(sys.base_prefix) / "tcl").glob(f"lib{name}*.zip"))
        if len(archives) != 1:
            raise SystemExit(f"Expected one bundled {name} archive, found {len(archives)}")
        directory = ROOT / "build" / "tk-runtime" / archives[0].stem
        with ZipFile(archives[0]) as archive:
            archive.extractall(directory)
        args.extend(("--add-data", f"{directory / Path(library).name}:{destination}"))
    return args


def main():
    if sys.platform != "win32" or platform.machine().lower() not in ("amd64", "x86_64"):
        raise SystemExit("Use Windows x64 and an x64 Python installation.")
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir",
                    "--windowed", "--name", NAME, "--icon", "assets/codex-proxy.ico",
                    "--add-data", "assets:assets", *bundled_tcl_tk_args(), "main.py"],
                   cwd=ROOT, check=True)
    archive = shutil.make_archive(str(ROOT / "dist" / f"{NAME}-Windows-x64"), "zip", ROOT / "dist", NAME)
    print(archive)


if __name__ == "__main__":
    main()
