"""On-demand, stable GitHub release updates. Credentials stay in memory."""
import hashlib, os, re, subprocess, tempfile, shutil
from pathlib import Path
import requests

VERSION = '1.7.1'
REPO = 'ic3lik3-gif/Vault-PoE2'
API = 'https://api.github.com/repos/' + REPO + '/releases'
RELEASES = 'https://github.com/' + REPO + '/releases/latest'

def session():
    cli = shutil.which('gh.exe')
    git = shutil.which('git.exe')
    token = ''
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GCM_INTERACTIVE='never')
    for exe, args, data in [(cli, ['auth','token','--hostname','github.com'], ''),
                            (git,['credential','fill'],'protocol=https\nhost=github.com\n\n')]:
        if not exe: continue
        try:
            r = subprocess.run([exe,*args],input=data,capture_output=True,text=True,
                creationflags=subprocess.CREATE_NO_WINDOW,env=env,cwd=os.environ['LOCALAPPDATA'],timeout=20)
            if r.returncode: continue
            token = r.stdout.strip() if exe==cli else next((line[9:] for line in r.stdout.splitlines() if line.startswith('password=')),'')
            if token:break
        except (OSError,subprocess.TimeoutExpired):continue
    if not token:raise RuntimeError('Sign in with GitHub CLI or Git Credential Manager to access private releases.')
    client=requests.Session()
    client.headers.update({'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json'})
    return client

def latest():
    with session() as client:
        r=client.get(API+'/latest',timeout=20,allow_redirects=False)
        if r.status_code!=200:raise RuntimeError('Could not access private releases. Check GitHub access (HTTP %d).'%r.status_code)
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
