"""On-demand, stable GitHub release updates. Public downloads require no credentials."""
import hashlib, os, re, subprocess, tempfile
from pathlib import Path
import requests

VERSION = '1.7.2'
REPO = 'ic3lik3-gif/Vault-PoE2'
API = 'https://api.github.com/repos/' + REPO + '/releases'
RELEASES = 'https://github.com/' + REPO + '/releases/latest'

def session():
    client=requests.Session()
    client.headers.update({'Accept':'application/vnd.github+json'})
    return client

def latest():
    with session() as client:
        r=client.get(API+'/latest',timeout=20,allow_redirects=False)
        if r.status_code!=200:raise RuntimeError('Could not access GitHub releases (HTTP %d).'%r.status_code)
        info=r.json()
    tag=info['tag_name']
    if not re.fullmatch(r'v\d+\.\d+\.\d+',tag) or info['draft'] or info['prerelease']:
        raise RuntimeError('Unrecognized release format.')
    version=tag[1:]
    if tuple(map(int,version.split('.')))<=tuple(map(int,VERSION.split('.'))):return None
    asset=next((x for x in info['assets'] if x['name']==f'Vault-Setup-{version}-x64.exe'),None)
    if not asset or not re.fullmatch('sha256:[0-9a-f]{64}',asset.get('digest') or ''):
        raise RuntimeError('No verified Windows installer available for this release.')
    return version,asset

def download(asset,progress):
    expected=asset['digest']
    size=int(asset['size'])
    if not 0<size<350_000_000:raise RuntimeError('Unexpected installer size.')
    folder=Path(os.environ['LOCALAPPDATA'])/'VaultPoE2'/'updates'
    folder.mkdir(parents=True,exist_ok=True)
    file=Path(tempfile.mkdtemp(dir=folder))/'VaultSetup.exe'
    try:
        h=hashlib.sha256()
        with session() as client, client.get(API+'/assets/'+str(int(asset['id'])),headers={'Accept':'application/octet-stream'},stream=True,timeout=45) as r:
            if r.status_code!=200 or not r.url.startswith('https://'):raise RuntimeError('Installer download failed.')
            with file.open('xb') as f:
                for block in r.iter_content(512*1024):
                    f.write(block)
                    if f.tell()>size:raise RuntimeError('Unexpected download size.')
                    h.update(block)
                    progress(round(100*f.tell()/size))
        if file.stat().st_size!=size or 'sha256:'+h.hexdigest()!=expected:
            raise RuntimeError('Installer verification failed. Nothing was installed.')
        return file
    except Exception:
        file.unlink(missing_ok=True)
        raise


def install(file):
    # The user selected install and restart. Inno handles the relaunch after success.
    log=file.with_name('install.log')
    return subprocess.Popen([str(file),'/VERYSILENT','/SUPPRESSMSGBOXES','/SP-',
        '/NORESTART','/VAULTUPDATE=1','/LOG='+str(log)],creationflags=subprocess.CREATE_NO_WINDOW)
