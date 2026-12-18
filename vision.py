import confidence
import ctypes as c,ctypes.wintypes as w, numpy as np,mss,cv2 as cv
u=c.windll.user32
u.SetProcessDPIAware()

g=c.windll.gdi32
# Windows USER/GDI handles are pointer-sized.
for func in (u.FindWindowW,u.GetForegroundWindow,u.GetDC,g.CreateCompatibleDC,g.CreateCompatibleBitmap,g.SelectObject):
    func.restype=c.c_void_p
def grab(hwnd):
    h=c.c_void_p(hwnd)
    rect=(c.c_long*4)()
    u.GetClientRect(h,rect)
    w,H=rect[2:]
    if H<600 or w<1.4*H:return
    dc=c.c_void_p(u.GetDC(h))
    mem=c.c_void_p(g.CreateCompatibleDC(dc))
    bitmap=c.c_void_p(g.CreateCompatibleBitmap(dc,w,H))
    old=c.c_void_p(g.SelectObject(mem,bitmap))
    try:
        if not u.PrintWindow(h,mem,3):return
        img=np.empty((H,w,4),np.uint8)
        if g.GetBitmapBits(bitmap,img.nbytes,c.c_void_p(img.ctypes.data))==img.nbytes:return img
    finally:
        g.SelectObject(mem,old)
        g.DeleteObject(bitmap)
        g.DeleteDC(mem)
        u.ReleaseDC(h,dc)
from market import *
layout=np.load(pathlib.Path(__file__).with_name('layout.npz'))
glyphs=[layout[str(i)] for i in range(10)]
cv.setNumThreads(2)
def match(a,b):
    return cv.minMaxLoc(cv.matchTemplate(a,b,cv.TM_CCOEFF_NORMED))[1]
def header(im):
    if match(cv.cvtColor(im[70:118,350:530],cv.COLOR_BGR2GRAY),layout['title'])<.82:return
    if len(im)>1210 and match(cv.cvtColor(im[1120:1360,515:815],cv.COLOR_BGR2GRAY),layout['search'])<.83:return
    for y in [259,212,165]:
        line=im[y:y+2,35:845].astype(float)
        cols=np.median(line,axis=1)
        uniform=(np.abs(line-cols[:,None,:]).max(2)<16).mean(1)
        if max(uniform)<.87:continue
        col=cols[uniform.argmax()]
        if max(col)<40:continue
        ok=np.abs(im[y-3,56:832]-col*.97).max(1)<max(18,max(col)*.22)
        sections=np.flatnonzero(np.diff(np.r_[False,ok,False])).reshape(-1,2)
        for l,r in sorted(sections,key=lambda p:p[0]-p[1]):
            if r-l<27:break
            x=56+(l+r)//2
            return y,im[y-34:y-4,max(0,x-(r-l)//2):x+(r-l)//2].copy()
with np.load(pathlib.Path(__file__).with_name('inventory.npz')) as inv:
    inventory_title=inv['title']
    inventory_edge=inv['edge']

def scale_factor(image):
    """Estimate UI scale using title distance from the left/right client edge."""
    h,wid=image.shape[:2]
    base=h/1440
    best=(.73,1.)
    for right,template in [(True,inventory_title),(False,layout['title'])]:
        roi=image[:round(160*base),-round(745*base):] if right else image[:round(160*base),:round(745*base)]
        gray=cv.resize(cv.cvtColor(roi,cv.COLOR_BGRA2GRAY),(745,160))
        if right:gray=cv.flip(gray,1);template=cv.flip(template,1)
        for percent in (100,90,110,80,120,75,85,95,105,115,125,70):
            f=percent/100
            t=cv.resize(template,None,fx=f,fy=f)
            x0=max(0,round(443*f-t.shape[1]/2)-19)
            area=gray[38:155,x0:x0+t.shape[1]+39]
            _,score,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(area,t,cv.TM_CCOEFF_NORMED))
            if score>best[0]:
                estimate=(x+x0+t.shape[1]/2)/(442.5 if right else 443.5)
                best=(score,round(estimate,2))
                if score>.88:return best[1]
    return best[1]

def panels(image,scale):
    h,wid=image.shape[:2]
    factor=h*scale/1440
    side=min(wid,round(950*factor))
    high=min(h,round(1440*factor))
    def panel(a):
        dst=cv.resize(a,(950,round(high/factor)))
        if len(dst)<1440:dst=cv.copyMakeBorder(dst,0,1440-len(dst),0,0,cv.BORDER_CONSTANT)
        return cv.cvtColor(dst,cv.COLOR_BGRA2BGR)
    return panel(image[:high,:side]),panel(image[:high,-side:])

def capture(cam,settings=None):
    hwnd=u.FindWindowW(None,'Path of Exile 2')
    if not hwnd or u.IsIconic(c.c_void_p(hwnd)):return None
    front=hwnd==u.GetForegroundWindow()
    image=grab(hwnd)
    if image is None or not image[::40,::40,:3].any():
        if not front:return None
        rect=w.RECT()
        u.GetClientRect(c.c_void_p(hwnd),c.byref(rect))
        pt=w.POINT()
        u.ClientToScreen(c.c_void_p(hwnd),c.byref(pt))
        if rect.bottom<600:return None
        image=np.asarray(cam.grab(dict(left=pt.x,top=pt.y,width=rect.right,height=rect.bottom)))
    height,width=image.shape[:2]
    if settings is None:settings={}
    if not settings.get('auto_scale',True):scale=1
    else:
        import time
        if settings.get('_resolution')!=(width,height) or time.monotonic()>settings.get('_next',0):
            settings['_factor']=scale_factor(image)
            settings['_next']=time.monotonic()+1.6
        scale=settings.get('_factor',1)
    settings['_resolution']=(width,height)
    settings['_scaled']=round(height*scale)!=1440
    settings['_display']=f'{width} × {height}   /   UI {scale:.0%}'
    left,right=panels(image,scale)
    stash_open=match(cv.cvtColor(left[70:118,350:530],cv.COLOR_BGR2GRAY),layout['title'])>.82
    settings['_hover']=False
    if front:
        mouse=w.POINT()
        u.GetCursorPos(c.byref(mouse))
        u.ScreenToClient(c.c_void_p(hwnd),c.byref(mouse))
        x,y=mouse.x*1440/height/scale,mouse.y*1440/height/scale
        if 0<x<890 and 171<y<1138:
            h=header(left)
            if not h or y>h[0]+83 or not page_id(left[h[0]:,20:866]):left=None
        if width*1440/height/scale-884<x<width*1440/height/scale-8 and 760<y<1158:settings['_hover']=True
    return left,right,stash_open,front

def inventory_grid(right):
    if right is None:return
    if match(cv.cvtColor(right[65:119,400:620],cv.COLOR_BGR2GRAY),inventory_title)<.82:return
    if match(cv.cvtColor(right[1130:1160,80:870],cv.COLOR_BGR2GRAY),inventory_edge)<.7:return
    # The 12 by 5 backpack excludes equipped items and the gold counter.
    return right[787:1139,84:928].copy()

def read_inventory(scanner,grid,scaled=False):
    canvas=np.zeros((450,950,3),np.uint8)
    canvas[10:362,4:848]=grid
    result=[]
    for row in scanner.scan(canvas,0,scaled=scaled,bag=True):
        name,q,x,y,confidence,size=row
        col=round((x-12)/70.34)
        line=round((y-17)/70.34)
        if not (0<=col<12 and 0<=line<5):continue
        if abs(x-12-col*70.34)>5 or abs(y-17-line*70.34)>5:continue
        if size!=70 or confidence<.83:row=('Unknown',q,x,y,confidence,size)
        result.append(row)
    return result

def tracked(rows,items,basic_only=False):
    # The exchange lists Omens under Ritual. All supported feeds exclude gear.
    return [r for r in rows if not basic_only or r[0] not in items or
            items[r[0]][2]=='Currency' or r[0].startswith('Omen of ')]

def cell(row):
    return round((row[2]-12)/70.34),round((row[3]-17)/70.34)

def vacant(grid,slot):
    x,y=(round(n*70.34) for n in slot)
    patch=grid[y+6:y+64,x+6:x+64]
    return patch.mean()<10 and patch.std()<7 and patch.max()<48

class BagReads:
    # While depositing, a stack can leave between two camera frames.
    # An empty slot corroborates its removal. An opaque tooltip does not.
    def __init__(self):
        self.context=None
        self.previous=None
        self.sent=None

    def feed(self,context,rows,grid,stash,hover):
        if context!=self.context:
            self.__init__()
            self.context=context
        if hover and not stash:return []
        old=self.previous
        if hover and old is not None:
            present={cell(r) for r in rows}
            rows=rows+[r for r in old if cell(r) not in present and not vacant(grid,cell(r))]
        rows=sorted(rows,key=cell)
        self.previous=rows
        if old is None:return []
        def mark(rr):return tuple((cell(r),r[0],r[1]) for r in rr)
        before,after=mark(old),mark(rows)
        if before==after:
            if after==self.sent:return []
            self.sent=after
            return [rows]
        if not stash or not set(after)<set(before):return []
        missing=[r for r in old if cell(r) not in {cell(t) for t in rows}]
        if not all(vacant(grid,cell(r)) for r in missing):return []
        if self.sent!=before:
            # One uncertain stack should not suppress the rest of the batch.
            old=[r for r in old if r not in missing or (r[0]!='Unknown' and r[4]>=.87)]
            if old==rows:return []
        # The remaining stacks agree in both frames. Deliver the before/after
        # pair in order, even during a succession of quick transfers.
        out=[rows] if self.sent==before else [old,rows]
        self.sent=after
        return out

def numbers(im,top,bag=False,quad=False):
    bw=(im.min(2)>155).astype('uint8')
    _,labels,stats,_=cv.connectedComponentsWithStats(bw)
    found=[]
    for j,(x,y,w,h,area) in enumerate(stats):
        if quad:
            if not (top<y<top+845 and 29<x<855 and 3<=w<=9 and 9<=h<=11 and 13<=area<=62):continue
            b=(labels[y:y+h,x:x+w]==j).astype('uint8')
            score,k=min((np.mean(b!=cv.resize(g,(int(w),int(h)),interpolation=cv.INTER_AREA))+.035*abs(w-g.shape[1]*.75),k) for k,g in enumerate(glyphs))
            if score<.21:found.append((int(x),int(y),int(w),k))
            continue
        if not (top<y<top+845 and (4 if bag else 29)<x<855 and 3<=w<=12 and 12<=h<=16 and 20<=area<=95):continue
        b=(labels[y:y+h,x:x+w]==j).astype('uint8')
        score,k=min((np.mean(cv.resize(b,g.shape[::-1],interpolation=0)!=g)+.04*abs(g.shape[1]-w)+.04*abs(g.shape[0]-h),k) for k,g in enumerate(glyphs))
        if score<.215:found.append((int(x),int(y),int(w),k))
    groups=[]
    for x,y,w,k in sorted(found):
        for a in groups:
            if abs(a[1]-y)<=2 and 0<=x-a[3]<=4:
                a[2]=a[2]*10+k;a[3]=x+w;break
        else:groups.append([x,y,k,x+w])
    return [a[:3] for a in groups if a[2]]

def glyphread(im,top):
 gray=im[top:top+845].min(2)
 hits=[]
 for d,g in enumerate(glyphs):
    tmpl=cv.copyMakeBorder(g*255,1,1,1,1,cv.BORDER_CONSTANT)
    r=cv.matchTemplate(gray,tmpl,cv.TM_CCOEFF_NORMED)
    for y,x in zip(*np.where((r>.65)&(r==cv.dilate(r,None)))):
        if 2<x<848 and gray[y+1:y+1+g.shape[0],x+1:x+1+g.shape[1]][g>0].mean()>112 and (d!=1 or r[y,x]>.73):hits.append((float(r[y,x]),int(x)+1,int(y)+top+1,g.shape[1],d))
 found=[]
 for score,x,y,width,k in sorted(hits,reverse=True):
    if any(abs(y-yy)<9 and min(xx+ww,x+width)-max(xx,x)>1 for xx,yy,ww,kk in found):continue
    found.append((x,y,width,k))
 groups=[]
 for x,y,width,k in sorted(found):
    for a in groups:
        if abs(a[1]-y)<=3 and 0<=x-a[3]<=4:
            a[2]=a[2]*10+k;a[3]=x+width;break
    else:groups.append([x,y,k,x+width])
 return [a[:3] for a in groups if a[2]]

def feature(im):
    a=cv.resize(im,(16,16),interpolation=cv.INTER_AREA).astype(np.float32)
    a[:5,:10]=0
    a-=a.mean()
    return a.flatten()/max(np.linalg.norm(a),1)
# Dedicated layouts adapted from PoE Wealth v1.3.10, see PoE-Wealth-LICENSE.txt.
fixed=json.loads(pathlib.Path(__file__).with_name("slots.json").read_text())
def align(rows,top):
    for kind,slots in fixed.items():
        anchors=[]
        for i,(name,q,x,y,score,s) in enumerate(rows):
            near=[n for n,a,b in slots if abs(a-x)<14 and abs(b+top-y)<14]
            if len(near)==1:anchors.append((i,near[0]))
        if len(anchors)<max(3,len(rows)*.55):continue
        if sum(rows[i][0]==n for i,n in anchors)<max(2,len(anchors)*.4):continue
        for i,n in anchors:
            if rows[i][0]=='Unknown':rows[i]=(n,*rows[i][1:])
        break
    return rows
class Scanner:
 def __init__(self,items):
    self.items=items
    self.names=[];self.pics=[]
    for name,(_,url,cat) in items.items():
        p=getpath(url)
        if not p.exists():continue
        z=cv.imdecode(np.frombuffer(p.read_bytes(),np.uint8),-1)
        if z is None or z.ndim!=3:continue
        if z.shape[2]==4:z=(z[:,:,:3]*(z[:,:,3:]/255)).astype('uint8')
        self.pics.append(z);self.names.append(name)
    self.bank=np.array([feature(a) for a in self.pics],np.float32)
    self.idols=np.array([items[n][2]=='Idols' for n in self.names],dtype=bool)
 def scan(self,im,top,page='',scaled=False,bag=False):
    if not self.names or (page=='Rune/3' and not self.idols.any()):return []
    result=[]
    candidates=glyphread(im,top) if scaled else numbers(im,top,bag)
    # Quad stash labels are smaller and inset differently from ordinary stacks.
    small=[] if bag or page else numbers(im,top,quad=True)
    for index,(x,y,q) in enumerate(candidates+small):
        quad=index>=len(candidates)
        if not bag and x<=29:continue
        if bag and (abs((x-12)/70.34-round((x-12)/70.34))>.075 or abs((y-17)/70.34-round((y-17)/70.34))>.075):continue
        opts=[]
        if quad:
            if any(abs(x-r[2])<20 and abs(y-r[3])<14 for r in result):continue
            opts=[(35,x+dx,y+dy) for dx in (-9,-8,-7) for dy in (-7,-6,-5)]
        for s in (() if quad else (70,63,34)):
            x0=x-round(.12*s);y0=y-round(.12*s)
            for dx in (-2,1):
                for dy in (-2,1):
                    opts.append((s,max(0,x0+dx),max(0,y0+dy)))
        feats=np.array([feature(im[b:b+s,a:a+s]) for s,a,b in opts])
        scores=cv.gemm(feats,self.bank.T,1,None,0)
        best=scores.max(axis=0)
        if page=='Rune/3':best[~self.idols]=-1
        elif page:best[self.idols]=-1
        j=best.argmax()
        confidence=float(best[j])
        s,a,b=opts[scores[:,j].argmax()]
        name=self.names[j]
        category=self.items[name][2]
        if confidence<(.89 if category=='Runes' else .80) or name.startswith('Thaumaturgic Flux') or (category=='Runes' and sum(v[1]==self.items[name][1] for v in self.items.values())>1):name='Unknown'
        elif self.items[name][2]=='Currency':
            for base in ['Orb of Transmutation','Orb of Augmentation','Regal Orb','Exalted Orb','Chaos Orb']:
                if name.endswith(base):
                    if name=='Transmutation Shard':break
                    mark=im[b+int(.65*s):b+s,a+int(.62*s):a+s].min(2)>180
                    bars=np.count_nonzero(np.diff(np.r_[False,mark.sum(0)>s*.14,False].astype(int))==1)
                    if x in (58,139,220) and abs(y-top-47-90*['Orb of Transmutation','Orb of Augmentation','Regal Orb','Exalted Orb','Chaos Orb'].index(base))<=3:
                        bars=1+(x-58)//81
                    name=({2:'Greater ',3:'Perfect '}.get(bars,''))+base
                    break
        if quad and (name=='Unknown' or confidence<.82):continue
        if scaled and name=='Unknown' and confidence<.74:continue
        result.append((name,q,x,y,round(confidence,3),s))
    return result if bag else align(result,top)
import base64
def encode(im):
    return base64.b64encode(cv.imencode('.png',im)[1]).decode()
def decode(s):
    return cv.imdecode(np.frombuffer(base64.b64decode(s),np.uint8),1)
def similar(a,b):
    if abs(a.shape[1]-b.shape[1])>9:return False
    a=cv.copyMakeBorder(a,0,0,10,10,cv.BORDER_REPLICATE)
    return match(a,b)>.85 and np.linalg.norm(a.mean((0,1))-b.mean((0,1)))<44
# Page selectors are identified separately from the active parent tab.
with np.load(pathlib.Path(__file__).with_name('pages.npz')) as archive:
    selectors={k:archive[k] for k in archive.files}
pages={
 'Rune':(['Runes','Kalguuran','Soul Cores','Idols','Ancient'],83,35,59),
 'Frag':(['Fragments','Tablets','Trials'],226,107,35),
 'Breach':(['Catalysts','Wombgifts'],226,107,35)
}
def page_id(part):
    # Return None during transitions so the watcher cannot erase a saved page.
    gray=cv.cvtColor(part[:90],cv.COLOR_BGR2GRAY)
    for family,template in selectors.items():
        _,score,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(gray,template,cv.TM_CCOEFF_NORMED))
        if score<.65:continue
        names,pitch,center,dy=pages[family]
        strength=[]
        for i in range(len(names)):
            cx=x+center+i*pitch
            stripe=part[y+dy-2:y+dy+3,cx-18:cx+18].astype(float)
            strength.append(float(np.median(stripe[:,:,2]-stripe[:,:,1])))
        rank=np.argsort(strength)
        if strength[rank[-1]]<25 or strength[rank[-1]]-strength[rank[-2]]<12:return None
        return family+'/'+str(rank[-1])
    return ''
def page_label(page):
    family,i=page.split('/')
    return pages[family][0][int(i)]
def upgrade(tabs):
    changed=False
    for key,t in tabs.items():
        if 'page' in t:continue
        path=root/(key+'.png')
        if not path.exists():continue
        part=cv.imread(str(path))
        if part is None:continue
        page=page_id(part)
        if page:
            t['page']=page
            if t['name'].startswith('Tab '):t['name']=page_label(page)
            else:t['name']+=' / '+page_label(page)
            changed=True
    return changed
def usable(rows):
    return any(r[0] and r[0]!='Unknown' and r[1]>0 for r in rows)

def recover_unknowns(tabs,scanner):
    # Reclassify unresolved items only, keeping the original quantities and scan time.
    if not scanner:return False
    changed=False
    for key,t in tabs.items():
        page=t.get('page','')
        if page not in ('','Rune/3') or not any(r[0]=='Unknown' for r in t['rows']):continue
        path=root/(key+'.png')
        if not path.is_file():continue
        part=cv.imread(str(path))
        if part is None or part.shape[:2]!=(846,846) or page_id(part)!=page:continue
        y=t.get('top',165)
        im=cv.copyMakeBorder(part,y,0,20,90,cv.BORDER_CONSTANT)
        matches={(r[2],r[3]):r for r in scanner.scan(im,y,page)}
        for index,row in enumerate(t['rows']):
            if row[0]!='Unknown' or row[4]<0:continue
            hit=matches.get((row[2],row[3]))
            if hit and hit[0]!='Unknown' and hit[1]==row[1]:
                if not page and (hit[4]<.87 or scanner.items.get(hit[0],[None,None,None])[2] not in ('Verisium','Forgemarks')):continue
                t['rows'][index]=list(hit)
                changed=True
    return changed

def record(tabs,badge,rows,label=None,page=''):
    if not usable(rows):return None
    if page is None:return None
    siblings={k:t for k,t in tabs.items() if similar(decode(t['badge']),badge)}
    if not page and any(t.get('page') for t in siblings.values()):return None
    key=next((k for k,t in siblings.items() if t.get('page','')==page),None)
    if page and key is None:
        key=next((k for k,t in siblings.items() if not t.get('page')),None)
        if key is not None:tabs[key]['name']=page_label(page)
    if key is None:
        key=hashlib.sha256(badge.tobytes()+page.encode()).hexdigest()[:14]
        tabs[key]={'badge':encode(badge),'name':label or (page_label(page) if page else next('Tab '+str(i) for i in range(len(tabs)+1,len(tabs)*2+2) if all(t['name']!='Tab '+str(i) for t in tabs.values())))}
    entry=tabs[key]
    confidence.update(entry,rows)
    entry.update(when=time.time(),page=page)
    return key
def value(rows,items):
    return sum(items[n][0]*q for n,q,*_ in rows if n in items)

