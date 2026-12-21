"""Exercise all three launch paths in a disposable home directory."""
import json
import os
from pathlib import Path
import secrets
import signal
import subprocess
import tempfile
import time
import urllib.request

HERE = Path(__file__).resolve().parent
KIT = HERE.parent/'downloads/linux'
base = 'http://127.0.0.1:8765'
pw = "Aa7!" + secrets.token_urlsafe(30)
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def check(env, *cmd, first=False):
    proc = subprocess.Popen([*cmd, '--no-browser'], env=env, start_new_session=True)
    try:
        for attempt in range(150):
            if proc.poll() is not None:
                raise RuntimeError('Server stopped early')
            try:
                assert json.load(opener.open(base+'/api/health',timeout=1))['ok']
                break
            except OSError:
                time.sleep(.1)
        else:
            raise RuntimeError('Timed out waiting for dashboard')
        assert b'VAPTForge' in opener.open(base+'/').read()
        headers={'X-Forge':'local','Content-Type':'application/json'}
        def post(action, **data):
            req=urllib.request.Request(base+'/api/'+action,json.dumps(data).encode(),headers)
            with opener.open(req, timeout=15) as res:
                return res.read()
        headers['X-Session']=json.loads(post('initialize' if first else 'unlock',
                                              password=pw,confirm=pw))['token']
        if first:
            post('create',actor='QA',name='Shared vault',scope='Offline test',revision=1)
            post('edit',project='Shared vault',actor='QA',title='Test record',
                 evidence='Example evidence',asset='Sample',revision=2)
        data=json.loads(post('read',project='Shared vault'))
        assert data['workspace']['records'][0]['title']=='Test record'
        assert "analytics" in data["workspace"]
        assert json.loads(post("verify",project="Shared vault",revision=data["revision"]))["ok"]
        for fmt,magic in [('pdf',b'%PDF'),('docx',b'PK')]:
            assert post('export',project='Shared vault',profile='Internal',format=fmt,
                        revision=data['revision'],style='Marine').startswith(magic)
        post('lock')
        print('Startup, vault, dashboard and export OK',cmd)
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid,signal.SIGTERM)
            proc.wait(timeout=12)


def main():
    with tempfile.TemporaryDirectory() as name:
        root=Path(name)
        home=root/'Demo User'
        home.mkdir()
        env={'HOME':str(home),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8',
             'XDG_DATA_HOME':str(home/'data'),'TMPDIR':str(root)}
        def run(*cmd):
            subprocess.run(cmd,check=True,cwd=KIT,env=env)
        run('sha256sum','-c','SHA256SUMS')
        deb=next(KIT.glob('*.deb'))
        image=next(KIT.glob('*.AppImage'))
        run('dpkg-deb','-x',deb,root/'sandbox')
        run('desktop-file-validate',root/'sandbox/usr/share/applications/vaptforge.desktop')
        check(env,root/'sandbox/usr/bin/vaptforge',first=True)
        vault=home/'data/vaptforge/private/forge.vf4'
        blob=vault.read_bytes()
        assert b'Shared vault' not in blob
        check(env,image,'--appimage-extract-and-run')
        run('sh','install.sh')
        run('sh','install.sh')
        run('desktop-file-validate',home/'data/applications/vaptforge.desktop')
        check(env,home/'.local/bin/vaptforge')
        run('sh','uninstall.sh')
        run('sh','uninstall.sh')
        assert not (home/'.local/bin/vaptforge').is_symlink()
        assert not (home/'data/applications/vaptforge.desktop').exists()
        assert not (home/'.local/lib/vaptforge').exists()
        assert vault.read_bytes()==blob
        print('Vault retained, removal OK')


if __name__=='__main__':
    main()
