"""Check Windows artifacts and ensure all shipped app code matches this checkout."""

from build_download import ROOT, SETUP, TARGET, sha
from zipfile import ZipFile
from pathlib import Path
import struct

for path in (TARGET, SETUP):
    assert path.with_suffix(path.suffix + ".sha256").read_text().split() == [
        sha(path),
        path.name,
    ], path
    print(path.name, sha(path))


def check_pe(blob, machine):
    offset = struct.unpack_from("<I", blob, 60)[0]
    assert blob[:2] == b"MZ" and blob[offset : offset + 4] == b"PE\0\0"
    assert struct.unpack_from("<H", blob, offset + 4)[0] == machine


check_pe(SETUP.read_bytes(), 0x14C)  # NSIS bootstrap installs the x64 payload
with ZipFile(TARGET) as z:
    assert z.testzip() is None

    def read(name):
        return z.read("VAPTForge/" + name)

    check_pe(read("VAPTForge.exe"), 0x8664)
    for name in z.namelist():
        assert not set(Path(name).parts) & {
            "private",
            ".venv",
            "__pycache__",
            "node_modules",
        }
        assert not name.endswith((".sqlite3", ".db", ".pfx", ".pyc"))
        if name.endswith((".dll", ".pyd")):
            check_pe(z.read(name), 0x8664)
    assert read("runtime/python313._pth").decode().splitlines() == [
        "python313.zip",
        ".",
        "packages",
        "..",
    ]
    for name in (
        "python313.dll",
        "python313.zip",
        "sqlite3.dll",
        "_sqlite3.pyd",
        "packages/fastapi/__init__.py",
        "packages/reportlab/__init__.py",
    ):
        assert read("runtime/" + name)
    for file in (ROOT / "vaptforge").rglob("*"):
        if file.suffix in {".py", ".js", ".css", ".html"}:
            assert read(file.relative_to(ROOT).as_posix()) == file.read_bytes(), file
    for rel in [
        "windows/requirements.lock",
        "LICENSE",
        "docs/windows.md",
        "windows/Verify-Update.ps1",
        "frontend/THIRD-PARTY.txt",
    ]:
        assert read(Path(rel).name) == (ROOT / rel).read_bytes(), rel
print("Windows package checks passed")
