"""Build a Windows x64 desktop kit from hashed inputs on Windows or Linux."""

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib, os, shutil, subprocess, sys, urllib.request

ROOT = Path(__file__).resolve().parents[1]
WIN = ROOT / "windows"
OUT = ROOT / "downloads"
DIST = ROOT / "dist"
APP = DIST / "VAPTForge"
RUNTIME = APP / "runtime"
TARGET = OUT / "VAPTForge-Windows.zip"
SETUP = OUT / "VAPTForge-Setup-x64.exe"
PYTHON = "https://www.python.org/ftp/python/3.13.12/python-3.13.12-embed-amd64.zip"
DIGEST = "76f238f606250c87c6beac75dccd35ee99070a13490555936abb6cb64ecce3d0"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(*args):
    subprocess.run(args, cwd=WIN, check=True)


def sign(path):
    thumb = os.getenv("VAPT_SIGN_THUMBPRINT")
    if not thumb:
        print("Unsigned build:", path.name)
        return
    if sys.platform != "win32":
        raise RuntimeError(
            "Signing requires Windows SDK SignTool and a certificate in CurrentUser/My."
        )
    run(
        "signtool",
        "sign",
        "/sha1",
        thumb,
        "/fd",
        "SHA256",
        "/tr",
        os.environ["VAPT_TIMESTAMP_URL"],
        "/td",
        "SHA256",
        path,
    )
    run("signtool", "verify", "/pa", "/all", "/tw", path)


def build_launcher():
    OUT.mkdir(exist_ok=True)
    if APP.exists():
        shutil.rmtree(APP)
    RUNTIME.mkdir(parents=True)
    embed = DIST / "embed.zip"
    if not embed.exists():
        urllib.request.urlretrieve(PYTHON, embed)
    if sha(embed) != DIGEST:
        raise ValueError("Embedded Python hash mismatch. Check dist/embed.zip.")
    with ZipFile(embed) as z:
        for name in z.namelist():
            if name not in {"python.exe", "pythonw.exe", "python.cat"}:
                z.extract(name, RUNTIME)
    (RUNTIME / "python313._pth").write_bytes(
        b"python313.zip\r\n.\r\npackages\r\n..\r\n"
    )
    run(
        sys.executable,
        "-m",
        "pip",
        "install",
        "--no-compile",
        "--no-deps",
        "--target",
        RUNTIME / "packages",
        "--platform",
        "win_amd64",
        "--python-version",
        "3.13",
        "--implementation",
        "cp",
        "--abi",
        "cp313",
        "--only-binary=:all:",
        "--require-hashes",
        "-r",
        WIN / "requirements.lock",
    )
    shutil.rmtree(RUNTIME / "packages/bin", ignore_errors=True)
    shutil.rmtree(RUNTIME / "packages/Scripts", ignore_errors=True)
    for src in (ROOT / "vaptforge").rglob("*"):
        if src.is_file() and src.suffix in {".js", ".css", ".py", ".html"}:
            target = APP / src.relative_to(ROOT)
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(src, target)
    for src in [
        "LICENSE",
        "frontend/THIRD-PARTY.txt",
        "windows/requirements.lock",
        "docs/windows.md",
        "windows/Verify-Update.ps1",
    ]:
        shutil.copyfile(ROOT / src, APP / Path(src).name)
    exe = APP / "VAPTForge.exe"
    run("zig", "rc", "/fo", "launcher.res", "launcher.rc")
    run(
        "zig",
        "cc",
        "-target",
        "x86_64-windows-gnu",
        "-municode",
        "-Os",
        "-s",
        "launcher.c",
        "launcher.res",
        "-o",
        exe,
    )


def build_installer():
    paths = sorted(APP.rglob("*"), reverse=True)
    remove_script = WIN / "remove.nsh"
    try:
        with remove_script.open("w", encoding="utf-8") as script:
            for path in paths:
                rel = str(path.relative_to(APP)).replace("/", "\\").replace("$", "$$")
                verb = "Delete" if path.is_file() else "RMDir"
                print(f'{verb} "$INSTDIR\\{rel}"', file=script)
        run("makensis", "/V2" if os.name == "nt" else "-V2", "setup.nsi")
    finally:
        remove_script.unlink(missing_ok=True)


def package():
    paths = sorted(APP.rglob("*"), reverse=True)
    with ZipFile(TARGET, "w", ZIP_DEFLATED) as archive:
        for path in paths:
            if path.is_file():
                archive.write(path, path.relative_to(DIST))
    for path in (TARGET, SETUP):
        with path.with_suffix(path.suffix + ".sha256").open(
            "w", encoding="ascii", newline="\n"
        ) as checksum:
            checksum.write(sha(path) + "  " + path.name + "\n")


def build():
    build_launcher()
    sign(APP / "VAPTForge.exe")
    build_installer()
    sign(SETUP)
    package()


if __name__ == "__main__":
    build()
