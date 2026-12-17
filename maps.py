"""Read only new area generation events, without saving log contents."""
from pathlib import Path
import os,re,time

LINE=re.compile(rb'\[DEBUG Client \d+\] Generating level (\d+) area "([A-Za-z0-9_]+)" with seed (\d+)')
def parse(line):
    m=LINE.search(line)
    if m:return (m[2].decode(),int(m[1]),int(m[3]))

def locate():
    candidates=[]
    for base in (os.getenv('ProgramFiles(x86)'),os.getenv('ProgramFiles')):
        if not base:continue
        candidates.extend([Path(base)/'Steam/steamapps/common/Path of Exile 2',Path(base)/'Grinding Gear Games/Path of Exile 2'])
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam') as key:
            steam=Path(winreg.QueryValueEx(key,'SteamPath')[0])
        vdf=(steam/'steamapps/libraryfolders.vdf').read_text(encoding='utf8')
        for folder in re.findall(r'"path"\s+"([^"]+)"',vdf):
            candidates.append(Path(folder)/'steamapps/common/Path of Exile 2')
    except OSError:pass
    paths=[base/'logs/Client.txt' for base in candidates if (base/'logs/Client.txt').is_file()]
    return str(max(paths,key=lambda p:p.stat().st_mtime)) if paths else ''

class Tail:
    def __init__(self,path):
        self.path=Path(path) if path else None
        self.position=None
        self.identity=None
        self.message='Choose Client.txt in Settings'

    def poll(self):
        if not self.path:return []
        try:
            with self.path.open('rb') as f:
                stat=os.fstat(f.fileno())
                first=self.position is None
                if first:
                    # Do not replay old runs. Catch a recently entered current map.
                    self.position=max(0,stat.st_size-262144) if time.time()-stat.st_mtime<90 else stat.st_size
                elif self.identity!=stat.st_ino or stat.st_size<self.position:self.position=0
                self.identity=stat.st_ino
                f.seek(self.position)
                lines=f.read(524288)
                end=lines.rfind(b'\n')+1
                self.position+=end
                if not end and len(lines)==524288:self.position+=len(lines)
            self.message='Reading Client.txt'
            events=[event for line in lines[:end].splitlines() if (event:=parse(line))]
            return events[-1:] if first else events
        except OSError:
            self.message='Client.txt unavailable'
            return []

def pretty(zone):
    return re.sub(r'(?<=[a-z])(?=[A-Z])',' ',zone[3:].replace('_',' ')).strip() or zone

class MapRuns:
    def __init__(self):
        self.runs={}
        self.active=None
        self.last=None
        self.entered=None
        self.returned=None

    def leave(self):
        if self.active is not None:
            self.runs[self.active]['seconds']+=max(0,time.monotonic()-self.entered)
            self.last=self.active
            self.returned=time.monotonic()
            self.active=None

    def area(self,zone,level,seed):
        if zone.startswith(('Abyss_','AbyssDepths')) and self.active:return
        key=f'{zone}-{seed}'
        if self.active==key:return
        self.leave()
        if not zone.startswith('Map') or zone.startswith(('MapDevice','MapRoom')):return
        run=self.runs.setdefault(key,dict(name=pretty(zone),level=level,started=time.time(),seconds=0,visits=0,total=0,items={}))
        run['visits']+=1
        self.active=key
        self.entered=time.monotonic()

    def duration(self,k):
        return self.runs[k]['seconds']+(max(0,time.monotonic()-self.entered) if k==self.active else 0)

    def recent(self):
        k=self.active
        if not k and self.last and time.monotonic()-self.returned<=90:k=self.last
        return k

    def gain(self,name,qty,value):
        k=self.recent()
        if k:
            r=self.runs[k]
            r['total']+=value
            item=r['items'].setdefault(name,[0,0])
            item[0]+=qty
            item[1]+=value
