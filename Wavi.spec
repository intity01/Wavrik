# Run on Windows with: pyinstaller --noconfirm Wavi.spec
import re
import shutil
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo,
)

root = Path(SPECPATH)
downloader = root / "Downloader"
version = re.search(r'VERSION = "(\d+\.\d+\.\d+)"', (downloader / "src/core/config.py").read_text("utf-8")).group(1)
numbers = (*map(int, version.split(".")), 0)
# Shown under Properties > Details in Windows. A program without it looks suspicious to some antivirus tools.
version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=numbers, prodvers=numbers),
    kids=[
        StringFileInfo([StringTable("040904B0", [
            StringStruct("CompanyName", "Wavrik contributors"),
            StringStruct("FileDescription", "Wavi"),
            StringStruct("FileVersion", version),
            StringStruct("InternalName", "Wavi"),
            StringStruct("LegalCopyright", "Wavrik contributors. GNU GPL v3."),
            StringStruct("OriginalFilename", "Wavi.exe"),
            StringStruct("ProductName", "Wavi"),
            StringStruct("ProductVersion", version),
        ])]),
        VarFileInfo([VarStruct("Translation", [0x0409, 1200])]),
    ],
)
deno_candidates = [
    Path(sys.executable).resolve().with_name("deno.exe"),
    Path(sys.executable).resolve().parent / "Scripts" / "deno.exe",
]
deno = next((p for p in deno_candidates if p.is_file()), None)
if not deno:
    which_deno = shutil.which("deno")
    if which_deno:
        deno = Path(which_deno)

if not deno or not deno.is_file():
    raise SystemExit("Deno is required. Install the build dependencies before building.")

extra_binaries = [
    (str(root / name), ".")
    for name in ("rubberband.exe", "sndfile.dll")
    if (root / name).is_file()
]

a = Analysis(
    [str(downloader / "main.py")],
    pathex=[str(downloader)],
    binaries=[(str(root / "ffmpeg.exe"), "."), (str(deno), "."), *extra_binaries],
    datas=[
        (str(downloader / "src" / "core" / "app.ico"), "src/core"),
        (str(downloader / "src" / "ui" / "theme" / "fonts" / "Inter.ttf"), "src/ui/theme/fonts"),
        (str(downloader / "src" / "ui" / "theme" / "wavi"), "src/ui/theme/wavi"),
        (str(root / "LICENSE"), "."),
        (str(root / "THIRD_PARTY_NOTICES.md"), "."),
        *collect_data_files("yt_dlp_ejs"),
    ],
    hiddenimports=["numpy", *collect_submodules("yt_dlp_ejs")],
    hookspath=[],
    excludes=["PyQt6.QtWebEngineWidgets", "tkinter"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Wavi",
    icon=str(downloader / "src" / "core" / "app.ico"),
    version=version_info,
    console=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="Wavi")
