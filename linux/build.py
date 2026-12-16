"""Build offline x86_64 packages. Run with Python 3.12 on a Debian-family build host."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "downloads" / "linux"
OUT.mkdir(parents=True, exist_ok=True)
VERSION = "4.0.0"
DEB = OUT / f"vaptforge_{VERSION}_amd64.deb"
IMAGE = OUT / f"VAPTForge-{VERSION}-x86_64.AppImage"
RUNTIME_HASH = "617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46"
PY_HASH = "869ff4b1d2d51e48d4b8cbba2decabccf5a4dc1c57c3890079dd486070eb6dff"


def run(*cmd):
    subprocess.run(cmd, check=True)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    dest.chmod(0o644)


def build(tmp):
    if sys.version_info[:2] != (3,12):
        raise RuntimeError("Use Python 3.12")
    py = Path(os.environ["VF_PYTHON"])
    rt = Path(os.environ["VF_RUNTIME"])
    if sha(rt) != RUNTIME_HASH or sha(py/'bin/python3.12') != PY_HASH:
        raise ValueError("Check downloaded build inputs against the pinned runtime versions")
    tree = tmp/'package'
    app = tree/'usr/lib/vaptforge'
    interpreter = app/'python/bin/python3.12'
    copy(py/'bin/python3.12',interpreter)
    interpreter.chmod(0o755)
    std = app/'python/lib/python3.12'
    shutil.copytree(py/'lib/python3.12',std,ignore=shutil.ignore_patterns(
        'site-packages','__pycache__','*.pyc','ensurepip','idlelib','turtledemo',
        'tkinter','_tkinter*.so','config-3.12-*','EXTERNALLY-MANAGED'))
    copy(py/'lib/libncursesw.so.6',app/'python/lib/libncursesw.so.6')
    site = std/'site-packages'
    run(sys.executable,'-m','pip','install','--no-compile','--no-deps','--require-hashes',
        '--target',site,'--only-binary=:all:','-r',HERE/'requirements.lock')
    shutil.rmtree(site/'bin',ignore_errors=True)
    for f in (ROOT/'vaptforge').rglob('*'):
        if f.is_file() and f.suffix in {'.py','.html','.css','.js'}:
            copy(f, site/f.relative_to(ROOT))
    copy(HERE/'linux_main.py',site/'vaptforge/linux_main.py')
    for f in [HERE/'AppRun',HERE/'AppImage-LICENSE.txt',HERE/'requirements.lock',ROOT/'LICENSE',
              ROOT/'frontend/THIRD-PARTY.txt',ROOT/'docs/linux.md']:
        copy(f,app/f.name)
    (app/'AppRun').chmod(0o755)
    (app/'.vaptforge-managed').write_text('vaptforge-linux-v1\n')
    for f in app.rglob('*'):
        if f.is_dir():f.chmod(0o755)
        elif f not in (interpreter,app/'AppRun'):f.chmod(0o644)
    run(app/'AppRun','--version')
    desktop=HERE/'vaptforge.desktop'
    icon=ROOT/'windows/app.svg'
    run('desktop-file-validate',desktop)
    copy(desktop,tree/'usr/share/applications/vaptforge.desktop')
    copy(icon,tree/'usr/share/icons/hicolor/scalable/apps/vaptforge.svg')
    copy(icon,app/'vaptforge.svg')
    copy(ROOT/'LICENSE',tree/'usr/share/doc/vaptforge/copyright')
    (tree/'usr/bin').mkdir()
    (tree/'usr/bin/vaptforge').symlink_to('../lib/vaptforge/AppRun')
    size=sum((p.stat().st_size+1023)//1024 for p in tree.rglob('*') if p.is_file())
    (tree/'DEBIAN').mkdir()
    (tree/'DEBIAN/control').write_text(f"""Package: vaptforge
Version: {VERSION}
Architecture: amd64
Section: utils
Priority: optional
Maintainer: Mohammad Danish <packaging@vaptforge.invalid>
Installed-Size: {size}
Depends: libc6 (>= 2.28), libgcc-s1, libstdc++6, zlib1g, coreutils
Recommends: xdg-utils, x-terminal-emulator
Homepage: https://github.com/mrdaynish/VAPTForge
Description: Local assessment evidence and reporting workspace
 Review supplied assessment records, organize evidence, track remediation
 and export reports in a local browser. Includes an isolated Python runtime.
""")
    run('dpkg-deb','--root-owner-group','-Zxz','-z5','--threads-max=2','--build',tree,DEB)
    copy(desktop,app/'vaptforge.desktop')
    (app/'.DirIcon').symlink_to('vaptforge.svg')
    sq = tmp/'root.sqfs'
    run('mksquashfs',app,sq,'-all-root','-noappend','-comp','zstd','-Xcompression-level','12','-processors','2','-no-progress')
    with IMAGE.open('wb') as stream:
        for f in (rt,sq):
            with f.open('rb') as src:shutil.copyfileobj(src,stream)
    IMAGE.chmod(0o755)
    run(IMAGE,'--appimage-extract-and-run','--version')
    (OUT/'SHA256SUMS').write_text(''.join(f'{sha(f)}  {f.name}\n' for f in [DEB,IMAGE]))
    for name in ['install.sh','uninstall.sh']:
        dest=OUT/name
        dest.write_text((HERE/(name+'.in')).read_text().replace('@DEB_SHA256@',sha(DEB)))
        dest.chmod(0o755)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        build(Path(d))
