import confidence
import wealth
from timeline import Timeline
from stash_summary import summarize
from insights import Insights
import maps, preferences, shortcuts
from collections import Counter
from history import clock as duration, rate as map_rate
from history import History
from history_view import HistoryView
import sqlite3
from session import Session, de, compact
import updater
from PIL import ImageOps
from vision import *
import tkinter as tk
from tkinter import ttk,simpledialog,messagebox
from PIL import Image,ImageTk
import threading,queue,traceback,os
from datetime import datetime
import sys
def stamp(ts):return datetime.fromtimestamp(ts).strftime('%d %b  %H:%M')
def read(p):return json.loads(p.read_text(encoding='utf8')) if p.exists() else {}
def run():
    global app
    if '--check-release' in sys.argv:
        updater.latest()
        return
    if '--self-test' in sys.argv:
        window=tk.Tk()
        window.withdraw()
        assert len(glyphs)==10 and len(selectors)==3 and len(fixed)==3
        check=History(':memory:')
        assert not check.list('test')
        check.db.close()
        assert inventory_title.size and inventory_edge.size and de(1234.5,2)=='1.234,50'
        assert match(layout['title'],layout['title'])>.99
        with mss.MSS() as cam: assert cam.monitors
        window.destroy()
        return
    mutex=c.windll.kernel32.CreateMutexW(None,False,'Local\\VaultPoE2Scanner')
    if c.windll.kernel32.GetLastError()==183:
        c.windll.user32.MessageBoxW(0,'Vault is already running. Check the taskbar.','Vault',0)
        return
    app=tk.Tk()

    app.title('Vault')
    app.geometry(f"{min(1200,app.winfo_screenwidth()-40)}x{min(855,app.winfo_screenheight()-90)}")
    app.minsize(975,640)
    app.tk.call('tk','scaling',1.33)
    bg='#0b1014';panel='#121b21';gold='#ebc488';fg='#f0eee7';dim='#a2b3bc';green='#69dabe'
    linecolor='#28353b'
    app.configure(bg=bg)
    app.option_add('*Font','{Segoe UI} 11')
    here=pathlib.Path(__file__).parent
    app.iconbitmap(str(here/'Vault.ico'))
    app.bind('<Map>',lambda e:app.after_idle(lambda:shortcuts.dark_caption(app)) if e.widget==app else None)
    def frame(parent,color=bg,**kw):
        w=tk.Frame(parent,bg=color);w.pack(**kw);return w
    def label(parent,text,color=fg,size=11,face='Segoe UI',**kw):
        w=tk.Label(parent,bg=parent['bg'],fg=color,text=text,font=(face,size),anchor='w',bd=0)
        w.pack(**kw);return w
    def btn(parent,text,cmd,primary=False):
        idle='#e5c28c' if primary else '#233038'
        hover='#ffe0a6' if primary else '#334650'
        w=tk.Button(parent,bg=idle,fg='#191712' if primary else fg,activebackground=hover,activeforeground='#161514' if primary else fg,text=text,command=cmd,relief='flat',bd=0,padx=13,pady=6,cursor='hand2',font=('Segoe UI Semibold',10),disabledforeground='#77878d')
        w.bind('<Enter>',lambda e:w.config(bg=hover) if w.cget('state')!='disabled' else None)
        w.bind('<Leave>',lambda e:w.config(bg=idle))
        w.pack(side='right',padx=4);return w
    events=queue.Queue()
    state=dict(enabled=True,scanner=None,active=None,gen=0,busy=False)
    league=tk.StringVar(value=(root/'league.txt').read_text() if (root/'league.txt').exists() else default)
    session=Session()
    history=History(root/'sessions.sqlite3')
    portfolio=wealth.Wealth(history.db)
    state['last_saved']=0
    def diagnostic(message):
        path=root/'scans.log'
        try:
            if path.exists() and path.stat().st_size>128*1024:
                path.replace(root/'scans.previous.log')
            with path.open('a',encoding='utf8') as log:
                log.write(datetime.now().isoformat(timespec='seconds')+' '+message+'\n')
        except OSError:pass
    diagnostic('Vault '+updater.VERSION)
    def archive():
        if session.first_seen is None:return True
        try:
            history.save(state['league'],session)
            state['last_saved']=time.monotonic()
            return True
        except sqlite3.Error as error:
            status.config(text='Session save failed • '+str(error))
            return False
    def close():
        if not archive() and not messagebox.askyesno('Session not saved','Close without saving the latest changes?',default='no'):return
        keys.stop()
        history.db.close()
        app.destroy()
    app.protocol('WM_DELETE_WINDOW',close)
    def watch():
        reads=BagReads()
        location=None
        misses=0
        panels_seen=None
        prev=done=None
        with mss.MSS() as cam:
            while True:
                time.sleep(.14 if reads.previous is not None else .32)
                try:
                    gen=state['gen']
                    run_id=state.get('run_id',0)
                    sc=state['scanner']
                    framepair=capture(cam,scaling) if state['enabled'] and sc else None
                    if framepair is None:
                        misses+=1
                        if misses<4:continue
                        if location!='off':events.put(('location',gen,'off'))
                        location='off';reads=BagReads();prev=done=None
                        continue
                    misses=0
                    im,inv,stash,front=framepair
                    scaled=scaling.get("_scaled",False)
                    mode='Game' if front else 'Background'
                    if location!=mode:events.put(('location',gen,mode))
                    location=mode
                    pack=None if state.get('finished') else inventory_grid(inv)
                    flags=(stash,pack is not None,pack is not None and scaling.get('_hover',False))
                    if flags!=panels_seen:
                        if panels_seen and panels_seen[2] and not flags[2]:reads.sent=None
                        panels_seen=flags
                        events.put(('panels',gen,flags))
                    batches=[]
                    if pack is None:
                        reads=BagReads()
                        if not stash:events.put(('away',gen,None))
                    else:
                        rr=tracked(read_inventory(sc,pack,scaled),sc.items,prefs.get('basic_only',False))
                        batches=reads.feed((gen,run_id,id(sc),stash),rr,pack,stash,scaling.get('_hover',False))
                    h=header(im) if im is not None else None
                    snapshot=None
                    if batches and stash and h:
                        top,badge=h
                        sub=page_id(im[top:top+846,20:866])
                        if sub is not None:
                            snapshot=(badge,sub,sc.scan(im,top,sub,scaled=scaled))
                    for batch in batches:
                        # During partial scans only confirm losses from visibly empty slots.
                        empty=None
                        if stash and batch is batches[-1]:
                            empty={(x,y) for x in range(12) for y in range(5) if vacant(pack,(x,y))}
                        events.put(('pack',gen,(batch,stash,run_id,snapshot,empty)))
                    if not h:
                        prev=done=None
                        continue
                    y,b=h
                    part=im[y:y+846,20:866]
                    page=page_id(part)
                    if page is None:
                        prev=None
                        continue
                    grid=part[85:] if page else part
                    sig=hashlib.blake2b((grid.min(2)>154).tobytes()+b.tobytes()+page.encode(),digest_size=12).digest()
                    if sig!=prev:
                        prev=sig
                        continue
                    sig=(gen,id(sc),sig)
                    if done==sig:continue
                    rows=snapshot[2] if snapshot else sc.scan(im,y,page,scaled=scaled)
                    events.put(('scan',gen,(b,rows,part.copy(),y,page)))
                    done=sig
                except Exception as e:
                    events.put(('error',state['gen'],str(e)));time.sleep(3)

    st=ttk.Style();st.theme_use('clam')
    st.configure('TCombobox',fieldbackground=panel,background=panel,arrowcolor=gold,foreground=fg,bordercolor=linecolor,lightcolor=panel,darkcolor=panel,padding=7,insertcolor=fg)
    st.map('TCombobox',fieldbackground=[('readonly',panel)],bordercolor=[('focus',gold)])
    app.option_add('*TCombobox*Listbox.background',panel)
    app.option_add('*TCombobox*Listbox.foreground',fg)
    head=frame(app,fill='x',padx=16,pady=11)
    bar=frame(head,side='left')
    def pause():
        state['enabled']=not state['enabled']
        state['run_id']=state.get('run_id',0)+1
        if not state['enabled']:
            session.suspend()
            archive()
        update_meter()
        toggle.config(text='Pause' if state['enabled'] else 'Resume')
        live.config(text='●   Watching' if state['enabled'] else '●   Paused',fg=green if state['enabled'] else gold)
        status.config(text='Watching PoE 2' if state['enabled'] else 'Capture paused')
    toggle=btn(head,'Pause',pause)
    live=label(head,'●   Watching',green,10,'Segoe UI Semibold',side='right',padx=(10,12))
    def refresh():
        if state['busy']:return
        state['busy']=True
        gen=state['gen'];name=state['league']
        status.config(text='Downloading prices and item icons from poe.ninja… First setup can take a few minutes.')
        def worker():
            try:
                items=update(name)
                events.put(('prices',gen,Scanner(items)))
            except Exception as e:events.put(('error',gen,'Price refresh failed • '+str(e)[:90]))
            finally:state['busy']=False
        threading.Thread(target=worker,daemon=True).start()
    def openleague():
        name=league.get().strip()
        if not name:return
        if name==state.get('league'):return
        if state['busy']:
            league.set(state['league'])
            status.config(text='Prices are updating. Switch leagues after the refresh.')
            return
        if not archive():
            league.set(state['league'])
            return
        session.__init__()
        state['run_id']=state.get('run_id',0)+1
        state.update(finished=prefs.get('stopped',False),gen=state['gen']+1,scanner=None,league=name,active=None,tabs=read(cache(name).with_suffix('.stash')))
        if upgrade(state['tabs']):persist()
        (root/'league.txt').write_text(name)
        data=read(cache(name))
        state['price_time']=data.get('when')
        if data:state['scanner']=Scanner(data['items'])
        if recover_unknowns(state['tabs'],state['scanner']):persist()
        render()
        populate(True)
        status.config(text='Watching PoE 2  •  '+name)
        if time.time()-data.get('when',0)>1800 or not {'Idols','Verisium','Forgemarks'}.issubset(v[2] for v in data.get('items',{}).values()):refresh()

    btn(head,'Open',openleague)
    combo=ttk.Combobox(head,textvariable=league,values=[default,'Standard'],width=24,font=('Segoe UI',10))
    combo.pack(side='right',padx=4)
    combo.bind('<Return>',lambda e:openleague())
    hero=tk.Canvas(app,bg=bg,height=172,highlightthickness=0)
    hero.pack(fill='x',padx=20)
    art=Image.open(here/'vault-art.png').convert('RGB')
    state.update(amount='0,00',divines=0,stats='',images={},sort='Total div',reverse=True)
    exchange_buttons={}
    def set_currency(name):
        prefs['exchange']=name
        remember()
        draw()
    for currency in ('Exalted','Chaos'):
        exchange_buttons[currency]=tk.Button(hero,text=currency,command=lambda n=currency:set_currency(n),
            cursor='hand2',bd=0,relief='flat',font=('Segoe UI Semibold',10),highlightthickness=0,
            activebackground='#ad895b',activeforeground=bg,takefocus=True)

    def draw(*_):
        w,h=hero.winfo_width(),hero.winfo_height()
        if w<10 or h<10:return
        if getattr(hero,'last',None)!=(w,h):
            hero.photo=ImageTk.PhotoImage(ImageOps.fit(art,(w,h),method=Image.Resampling.BILINEAR,centering=(.5,.47)))
            hero.last=(w,h)
        hero.delete('all')
        hero.create_image(0,0,image=hero.photo,anchor='nw')
        hero.create_rectangle(0,0,w-1,h-1,outline='#354039')
        def txt(x,y,text,font,color):
            return hero.create_text(x,y,text=text,font=font,fill=color,anchor='w')
        small=h<155
        currency=prefs.get('exchange','Exalted')
        if currency not in exchange_buttons:currency='Exalted'
        orb=currency+' Orb'
        prices=state.get('items',{})
        unit=prices.get(orb,[0])[0]
        exchange='≈  '+de(state['divines']/unit,2) if unit>0 else 'Price unavailable'
        txt(26,18 if small else 23,'Stash value',('Segoe UI Semibold',11),'#c4cfcc')
        y=49 if small else 60
        n=txt(23,y,state['amount'],('Segoe UI Semibold',23 if small else 31),'#fff4dd')
        x=hero.bbox(n)[2]+10
        icon=item_icon('Divine Orb') if prices else ''
        if icon:
            hero.create_image(x,y+1,image=icon,anchor='w')
            x+=39
        txt(x,y+3,'Divine Orbs',('Segoe UI Semibold',13 if small else 15),gold)
        ey=84 if small else 105
        orb_icon=item_icon(orb) if prices and not small else ''
        if orb_icon:hero.create_image(41,ey,image=orb_icon)
        number=txt(64 if orb_icon else 26,ey,exchange,('Segoe UI Semibold',13 if small else 15),fg)
        ex=max(186 if orb_icon else 169,hero.bbox(number)[2]+12)
        hero.create_rectangle(ex-1,ey-15,ex+166,ey+15,fill='#6d5b3e',outline='')
        for i,(name,button) in enumerate(exchange_buttons.items()):
            selected=name==currency
            button.configure(bg=gold if selected else '#142228',fg='#171916' if selected else '#cfdbdd',
                             relief='sunken' if selected else 'flat')
            hero.create_window(ex+i*83,ey,window=button,width=82,height=28,anchor='w')
        sy=115 if small else 146
        rule=103 if small else sy-18
        hero.create_line(27,rule,ex+166,rule,fill='#61513b')
        txt(26,sy,state['stats'],('Segoe UI',10),'#bfcccf')
        count=len(state.get('stale',()))
        link=txt(157,18 if small else 23,'View history  ›',('Segoe UI Semibold',10),green)
        hero.tag_bind(link,'<Button-1>',lambda e:show_chart('Net worth'))
        hero.tag_bind(link,'<Enter>',lambda e:hero.configure(cursor='hand2'))
        hero.tag_bind(link,'<Leave>',lambda e:hero.configure(cursor=''))
        if count:
            txt(320,18 if small else 23,f'{count} stale  ·  24h+',('Segoe UI Semibold',10),'#ffb277')
    def resize_art(event):
        if state.get('resize_job'):app.after_cancel(state['resize_job'])
        state['resize_job']=app.after(70,draw)
    hero.bind('<Configure>',resize_art)
    def responsive(event):
        if event.widget!=app:return
        compact_mode=event.height<775 or prefs.get('compact',False)
        if state.get('compact')==compact_mode:return
        state['compact']=compact_mode
        hero.configure(height=132 if compact_mode else 172)
        st.configure('Treeview',rowheight=prefs.get('rowheight',39 if compact_mode else 46))
    app.bind('<Configure>',responsive)
    bottom=frame(app,side='bottom',fill='x',padx=16,pady=10)
    def update_task(asset=None):
        updatebtn.config(state='disabled',text='Checking…' if asset is None else 'Downloading…')
        def worker():
            try:
                if asset is None:events.put(('version',0,updater.latest()))
                else:
                    file=updater.download(asset,lambda n:events.put(('progress',0,n)))
                    events.put(('install',0,file))
            except Exception as e:
                events.put(('update_error',0,str(e) if isinstance(e,RuntimeError) else 'GitHub could not be reached. Check the connection and try again.'))
        threading.Thread(target=worker,daemon=True).start()
    def update_result(kind,data):
        if kind=='progress':
            updatebtn.config(text=f'Downloading  {data}%')
            return
        updatebtn.config(state='normal',text='Check for updates',command=update_task)
        if kind=='version':
            if not data:
                updatebtn.config(text='Up to date')
                app.after(5000,lambda:updatebtn.config(text='Check for updates') if updatebtn.cget('text')=='Up to date' else None)
            else:
                version,asset=data
                updatebtn.config(text=f'Install {version} & restart',command=lambda:update_task(asset))
        elif kind=='install':
            if not archive():
                status.config(text='Update paused. Could not save the session.')
                return
            try:updater.install(data)
            except OSError:
                status.config(text='Windows could not start the installer.')
                return
            keys.stop()
            history.db.close()
            app.destroy()
            return True
        else:
            updatebtn.config(text='Retry update')
            status.config(text=data)
    updatebtn=btn(bottom,'Check for updates',update_task)
    version_label=label(bottom,'v'+updater.VERSION,dim,10,side='right',padx=12)
    pricebtn=btn(bottom,'Refresh prices',refresh)
    pricebtn.pack_configure(side='left')
    market=label(bottom,'',dim,10,side='left',padx=12)
    tk.Frame(bottom,bg=linecolor,width=1,height=18).pack(side='left',padx=6)
    status=label(bottom,'',dim,10,side='left',padx=4,fill='x',expand=True)
    status.bind('<Configure>',lambda e:status.config(wraplength=max(180,e.width-4)))
    meter=frame(app,panel,fill='x',padx=20,pady=(0,0))
    pref=root/'overlay.json'
    prefs=read(pref)
    state['finished']=prefs.get('stopped',False)
    scaling={'auto_scale':prefs.get('auto_scale',True)}
    detected=maps.locate()
    keys=shortcuts.Hotkeys(lambda key:events.put(('shortcut',state['gen'],key)))
    state['reader']=maps.Tail(prefs.get('logpath') or detected)
    def track_maps():
        if not prefs.get('maps',True):return
        zones=state['reader'].poll()
        if not u.FindWindowW(None,'Path of Exile 2'):
            state['zone']=None
            if session.maps.active:
                session.maps.leave()
                archive()
            return
        if zones:state['zone']=zones[-1]
        if state.get('finished') or not state['enabled']:return
        if not zones and not session.maps.active and state.get('zone') and state['zone'][0].startswith('Map'):
            zones=[state['zone']]
        previous=session.maps.active
        for event in zones:session.area(event)
        if previous!=session.maps.active:archive()

    overlay=tk.Toplevel(app)
    overlay.withdraw()
    overlay.overrideredirect(True)
    overlay.attributes('-topmost',True)
    overlay.attributes('-alpha',.97)
    tile=tk.Canvas(overlay,bg='#0c1318',highlightthickness=0,bd=0,cursor='fleur')
    tile.pack(fill='both',expand=True)
    # Draw once in logical pixels. Settings scale the complete tile together.
    pale='#ffe1a6'
    mint='#75e6c1'
    muted='#a5b6be'
    tile.create_rectangle(1,1,237,31,fill='#18242a',outline='')
    tile.create_rectangle(1,31,237,96,fill='#10191f',outline='')
    tile.create_line(1,31,237,31,fill='#324047')
    tile.create_line(14,64,224,64,fill='#223037')
    tile.create_line(1,96,237,96,fill='#324047',tags='map')
    # Faceted Vault emblem and inset corner accents.
    tile.create_polygon(13,16,22,6,31,16,22,26,outline=gold,fill='#433725')
    tile.create_polygon(17,16,22,10,27,16,22,22,fill=pale)
    tile.create_polygon(17,16,27,16,22,22,fill='#ae7942')
    scan_label=tile.create_text(39,16,text='Waiting',font=('Segoe UI Semibold',10),anchor='w',fill=gold)
    activity=tile.create_oval(139,13,145,19,fill=dim,outline='')
    mini_clock=tile.create_text(224,16,anchor='e',font=('Consolas',11),fill='#d1dce0')
    for y in (50,47,44):
        tile.create_oval(15,y,29,y+7,fill='#3c3023',outline=gold)
    tile.create_text(39,48,text='Loot',font=('Segoe UI Semibold',11),anchor='w',fill='#e8ddc8')
    mini_total=tile.create_text(224,47,anchor='e',font=('Segoe UI Semibold',16),fill=pale)
    tile.create_line(15,85,20,79,23,82,30,74,fill=mint,width=2,arrow='last',arrowshape=(5,6,2))
    tile.create_text(39,80,text='Rate',font=('Segoe UI Semibold',11),anchor='w',fill='#bedbd3')
    mini_rate=tile.create_text(224,79,anchor='e',font=('Segoe UI Semibold',15),fill=mint)
    tile.create_oval(16,104,28,116,outline=muted,tags='map')
    tile.create_polygon(18,114,21,109,26,106,23,111,fill=muted,tags='map')
    mini_map=tile.create_text(39,110,anchor='w',font=('Segoe UI',10),fill=muted,tags='map')
    map_time=tile.create_text(224,110,anchor='e',font=('Consolas',10),fill=muted,tags='map')
    for height,tag in [(124,'tall'),(97,'short')]:
        tile.create_rectangle(1,1,237,height-1,outline='#66563f',tags=tag)
        for x,dx in [(1,1),(237,-1)]:
            for y,dy in [(1,1),(height-1,-1)]:
                tile.create_line(x+10*dx,y,x,y,x,y+7*dy,fill=gold,tags=tag)
    def fit_value(item,value,size):
        zoom=state.get('zoom',1)
        tile.itemconfigure(item,text=value)
        for points in range(size,6,-1):
            tile.itemconfigure(item,font=('Segoe UI Semibold',round(points*zoom)))
            box=tile.bbox(item)
            if box and box[2]-box[0]<=146*zoom:break
    fonts={i:tile.itemcget(i,'font') for i in tile.find_all() if tile.type(i)=='text'}
    def style_overlay():
        zoom=prefs.get('zoom',100)/100
        ratio=zoom/state.get('zoom',1)
        state['zoom']=zoom
        tile.scale('all',0,0,ratio,ratio)
        for i,font in fonts.items():
            family,size=app.tk.splitlist(font)
            tile.itemconfigure(i,font=(family,round(int(size)*zoom)))
        show=prefs.get('showmap',True) and prefs.get('maps',True)
        for tag,visible in [('map',show),('tall',show),('short',not show)]:
            tile.itemconfigure(tag,state='normal' if visible else 'hidden')
        width,height=round(238*zoom),round((124 if show else 97)*zoom)
        x=max(0,min(prefs.get('x',22),app.winfo_screenwidth()-width))
        y=max(0,min(prefs.get('y',140),app.winfo_screenheight()-height))
        overlay.geometry(f'{width}x{height}+{x}+{y}')
        overlay.attributes('-alpha',prefs.get('opacity',97)/100)
        if overlay.winfo_ismapped():shortcuts.clickthrough(overlay,prefs.get('through',False))
    def drag_start(e):state['drag']=(e.x,e.y)
    def drag(e):
        x,y=state['drag']
        overlay.geometry(f'+{max(0,min(app.winfo_screenwidth()-overlay.winfo_width(),e.x_root-x))}+{max(0,min(app.winfo_screenheight()-overlay.winfo_height(),e.y_root-y))}')
    def remember(*_):
        if overlay.winfo_ismapped():prefs.update(x=overlay.winfo_x(),y=overlay.winfo_y())
        save(pref,prefs)
    def toggle_mini(*_):
        prefs['visible']=not prefs.get('visible',False)
        if prefs['visible']:
            overlay.deiconify()
            shortcuts.clickthrough(overlay,prefs.get('through',False))
        else:overlay.withdraw()
        mini.config(text='Hide overlay' if prefs['visible'] else 'Show overlay')
        remember()
    tile.bind('<Button-1>',drag_start)
    tile.bind('<B1-Motion>',drag)
    tile.bind('<ButtonRelease-1>',remember)
    tile.bind('<Button-3>',toggle_mini)
    mini=btn(meter,'Show overlay',toggle_mini)
    if prefs.get('visible',True):
        prefs['visible']=False
        app.after(300,toggle_mini)
    def change_session(start,message):
        # Drop queued inventory frames from the old session, even on a paused reset.
        state.update(run_id=state.get('run_id',0)+1,finished=not start)
        session.__init__()
        prefs['stopped']=not start
        try:remember()
        except OSError as exc:messagebox.showerror('Could not remember session state',str(exc))
        if start:
            if not state['enabled']:pause()
            session.first_seen=time.time()
            session.started=time.monotonic()
            history_view.key=session.uid
            archive()
        update_meter()
        populate(True)
        status.config(text=message)

    def start_session():
        if not state.get('finished') and session.first_seen:
            if not messagebox.askyesno('New session','Save the current session to History and start a fresh timer?',default='no'):return
            if not archive():return
        change_session(True,'New session started. Open your bag to set the baseline.')

    def reset():
        if state.get('finished'):return start_session()
        if session.first_seen and not archive():return
        change_session(False,'Session stopped. Stash snapshots are independent.')

    def clear_history():
        count=history.count()
        if not messagebox.askyesno('Clear all history',
                f'Permanently delete all {count} saved sessions across every league, including their map runs and loot breakdowns?\n\nThis also stops and discards the current session. Stash snapshots, settings and exported files stay intact.',
                icon='warning',default='no',parent=app):return
        try:history.clear_all()
        except sqlite3.Error as exc:
            messagebox.showerror('Could not clear history',str(exc))
            return
        change_session(False,'All session and map history cleared.')

    new_run=btn(meter,'New session',start_session)
    finish=btn(meter,'Stop session',reset)

    mini.pack_configure(padx=(3,10))
    rate=label(meter,'',green,13,'Segoe UI Semibold',side='left',padx=14,pady=8)
    metrics=label(meter,'',fg,10,side='left',padx=5)
    trend=tk.Canvas(meter,bg=panel,height=38,highlightthickness=0,bd=0)
    trend.pack(side='left',fill='both',expand=True,padx=(12,16),pady=4)
    def session_total():
        return session.total()+sum(state.get('manual',{}).get(session.uid,{}).values())
    def draw_trend(*_):
        w,h=trend.winfo_width(),trend.winfo_height()
        trend.delete('all')
        if w<70 or h<20:return
        if session.first_seen is None:return
        trend.create_text(w-4,h/2,text='Chart ›',fill=dim,font=('Segoe UI Semibold',10),anchor='e')
        w-=68
        if w<65 or session_total()<=0:return
        # Keep the last earnings sample for each screen column.
        end=max(1,session.seconds())
        peak=session_total()
        curve=history.detail(session.uid)[1] if state.get('manual',{}).get(session.uid) else session.curve
        points={round(4+(w-10)*min(1,x/end)):round(h-6-(h-12)*v/peak) for x,v in curve}
        points[w-5]=6
        path=[4,h-6]
        for x,y in points.items():path.extend((x,path[-1],x,y))
        trend.create_polygon(*path,w-5,h-5,4,h-5,fill='#18312f',outline='')
        trend.create_line(4,h-5,w-5,h-5,fill='#284740')
        trend.create_line(*path,fill='#5bc9b2',width=1.5)
        trend.create_oval(w-8,3,w-2,9,fill=green,outline='')
    def open_chart(uid=None):
        show_chart('Earnings',uid or session.uid)
    trend.bind('<Configure>',draw_trend)
    for control in (rate,trend):
        control.configure(cursor='hand2')
        control.bind('<Button-1>',lambda e:open_chart())
    def update_meter():
        if session.started is not None and time.monotonic()-state['last_saved']>=15:archive()
        stopped=state.get('finished',False)
        finish.config(state='disabled' if stopped else 'normal')
        new_run.config(text='Start session' if stopped or not session.first_seen else 'New session')
        seconds=int(session.seconds())
        clock=f'{seconds//3600:02d}:{seconds//60%60:02d}:{seconds%60:02d}'
        text=de(map_rate(session_total(),session.seconds()),2)+' div/h' if (session.observed or session_total()) and seconds else '— div/h'
        rate.config(text='Stopped' if stopped else text,fg=dim if stopped else green)
        scan,color=state.get('signal',('Open bag',gold))
        if stopped:scan,color='Stopped',dim
        elif not state['enabled']:scan,color='Paused',gold
        elif session.last is None and scan not in ('No game','Reading…','Move cursor'):scan,color='Open bag',gold
        tile.itemconfig(scan_label,text=scan,fill=color)
        tile.itemconfig(activity,fill=color)
        fit_value(mini_rate,text,15)
        fit_value(mini_total,de(session_total(),2)+' div',16)
        active=session.maps.active
        name=session.maps.runs[active]['name'] if active else 'Waiting for map' if state['enabled'] else 'Paused'
        tile.itemconfig(mini_map,text='Session stopped' if stopped else name)
        if active and tile.bbox(mini_map):
            while len(name)>1 and tile.bbox(mini_map)[2]>157*state['zoom']:
                name=name[:-1]
                tile.itemconfig(mini_map,text=name.rstrip()+'…')
        tile.itemconfig(map_time,text=duration(session.maps.duration(active)) if active else '')
        tile.itemconfig(mini_clock,text='Stopped' if stopped else clock if session.started is not None else ('Paused' if session.observed else 'Waiting'))
        amount=sum(q*state['items'].get(n,[0])[0] for n,q in session.current.items())
        metrics.config(text=(f'{clock}     •     Loot  {de(session_total(),2)} div     •     Bag  {de(amount)} div' if session.observed else 'Click Start session to track again' if stopped else f'{clock}     •     Open bag for baseline' if session.first_seen else 'Open bag or enter a map to begin'))
        draw_trend()
        populate()
    def tick():
        app.after(1000,tick)
        track_maps()
        if time.monotonic()>=state.get('worth_check',0):render()
        update_meter()
    body=frame(app,fill='both',expand=True,padx=20,pady=(10,0))
    stash=frame(body,bg,fill='both',expand=True)
    sidebar=frame(stash,panel,side='left',fill='y')
    right=frame(stash,panel,side='right',fill='both',expand=True,padx=(15,0))
    st.configure('Treeview',background=panel,fieldbackground=panel,foreground=fg,rowheight=46,borderwidth=0,font=('Segoe UI',11),indent=5)
    st.layout('Treeview',[('Treeview.treearea',{'sticky':'nswe'})])
    st.configure('Treeview.Heading',background='#1b282f',foreground=dim,padding=8,relief='flat',borderwidth=0,font=('Segoe UI Semibold',10))
    st.map('Treeview',background=[('selected','#224341')],foreground=[('selected','#fff1d2')])
    st.map('Treeview.Heading',background=[('active','#334459')])
    st.configure('Vertical.TScrollbar',background='#34444b',troughcolor=panel,bordercolor=panel,arrowcolor=dim,lightcolor=panel,darkcolor=panel,width=11)
    st.layout('Vertical.TScrollbar',[('Vertical.Scrollbar.trough',{'sticky':'ns','children':[('Vertical.Scrollbar.thumb',{'expand':'1','sticky':'nswe'})]})])
    st.map('Vertical.TScrollbar',background=[('active','#697f83'),('!active','#34444b')])
    def tree(parent,cols):
        t=ttk.Treeview(parent,columns=[n for n,w in cols[1:]],show='tree headings',selectmode='browse',height=3)
        for i,(n,w) in enumerate(cols):
            col=n if i else '#0'
            t.heading(col,text=n,anchor='center' if i else 'w')
            t.column(col,width=w,minwidth=60,anchor='center' if i else 'w',stretch=not i)
        scroll=ttk.Scrollbar(parent,orient='vertical',command=t.yview)
        def scrollrange(first,last):
            scroll.set(first,last)
            if float(first)<=0 and float(last)>=1:scroll.pack_forget()
            elif not scroll.winfo_manager():scroll.pack(side='right',fill='y',before=t)
        t.configure(yscrollcommand=scrollrange);t.pack(fill='both',expand=True)
        t.tag_configure('alt',background='#162128')
        return t
    pages_ui={'Stash':stash,'Inventory':tk.Frame(body,bg=panel),'Changes':tk.Frame(body,bg=panel),'Maps':tk.Frame(body,bg=panel),'History':tk.Frame(body,bg=bg),'Charts':tk.Frame(body,bg=bg)}
    tabbuttons={}
    state['page']='Stash'
    def switch(name):
        if name!=state['page']:pages_ui[state['page']].pack_forget()
        for key,button in tabbuttons.items():
            button.configure(bg=bg,fg=gold if key==name else dim)
            if key==name:button.accent.place(relx=0,rely=1,anchor='sw',relwidth=1,height=2)
            else:button.accent.place_forget()
        if name in ('History','Maps','Charts'):
            hero.pack_forget()
            archive()
        elif not hero.winfo_manager():hero.pack(fill='x',padx=20,before=meter)
        state['page']=name
        pages_ui[name].pack(fill='both',expand=True)
        populate(True)
    for name in pages_ui:
        b=tk.Button(bar,text=name,font=('Segoe UI Semibold',11),bd=0,relief='flat',cursor='hand2',padx=10,pady=8,activebackground='#334650',activeforeground=gold,command=lambda n=name:switch(n))
        b.pack(side='left',padx=2)
        b.accent=tk.Frame(b,bg=gold)
        b.bind('<Enter>',lambda e,n=name,w=b:w.config(bg='#1e2b30') if state['page']!=n else None)
        b.bind('<Leave>',lambda e,n=name,w=b:w.config(bg=bg) if state['page']!=n else None)
        tabbuttons[name]=b
    chart_page=pages_ui['Charts']
    chart_header=frame(chart_page,fill='x',pady=(0,9))
    chart_switch=frame(chart_header,side='left',padx=(0,12))
    chart_tools=frame(chart_header,side='right',fill='x',expand=True)
    chart_content=frame(chart_page,fill='both',expand=True)
    earnings_period=tk.StringVar(value='Hourly')
    chart_mode='Net worth'
    chart_uid=None
    chart_buttons={}
    chart_key=None
    chart_refresh=None
    chart_runs=()
    chart_picker=ttk.Combobox(chart_header,state='readonly',width=36,font=('Segoe UI',10))
    def show_chart(mode,uid=None):
        nonlocal chart_mode,chart_uid
        chart_mode=mode
        if uid:chart_uid=uid
        switch('Charts')
    def choose_run(*_):
        nonlocal chart_uid
        index=chart_picker.current()
        if 0<=index<len(chart_runs):
            chart_uid=chart_runs[index]
            refresh_chart()
    chart_picker.bind('<<ComboboxSelected>>',choose_run)
    for mode in ('Net worth','Earnings'):
        button=tk.Button(chart_switch,text=mode,command=lambda m=mode:show_chart(m),
            font=('Segoe UI Semibold',11),cursor='hand2',bd=0,padx=16,pady=7,relief='flat',
            activebackground='#34444b',activeforeground=gold)
        button.pack(side='left',padx=(0,1))
        chart_buttons[mode]=button
    def refresh_chart():
        nonlocal chart_key,chart_uid,chart_refresh,chart_runs
        league=state['league']
        if chart_mode=='Earnings':
            token=(league,history.revision,session.uid)
            if state.get('picker_token')!=token:
                state['picker_token']=token
                runs=history.list(league)
                chart_runs=tuple(r['id'] for r in runs)
                names=[('Live   ·   ' if r['id']==session.uid else '')+datetime.fromtimestamp(r['started']).strftime('%d %b %Y  %H:%M:%S')+
                    ('   ·   '+r['label'][:20] if r['label'] else '') for r in runs]
                chart_picker.configure(values=names)
            if chart_uid not in chart_runs:chart_uid=next(iter(chart_runs),None)
            if chart_uid and chart_picker.current()!=chart_runs.index(chart_uid):
                chart_picker.current(chart_runs.index(chart_uid))
        key=(league,chart_mode,chart_uid if chart_mode=='Earnings' else None)
        if key!=chart_key:
            chart_key=key
            chart_refresh=None
            for box in (chart_content,chart_tools):
                for child in box.winfo_children():child.destroy()
            for mode,b in chart_buttons.items():
                b.configure(bg='#25423f' if mode==chart_mode else panel,fg=gold if mode==chart_mode else dim)
            chart_picker.pack_forget()
            if chart_mode=='Net worth':
                chart_refresh=wealth.wealth_view(chart_content,chart_tools,insights,portfolio,state)
            elif chart_uid:
                chart_picker.pack(side='left',before=chart_tools,padx=6)
                view=Timeline(chart_content,chart_tools,history,session,chart_uid,(frame,label,btn,tree),(bg,panel,fg,dim,gold,green),earnings_period)
                chart_refresh=view.refresh
            else:
                label(chart_content,'Start a session to see earnings here.',dim,13,pady=48)
        if chart_refresh:chart_refresh()

    bag=pages_ui['Inventory']
    changes=pages_ui['Changes']
    bagbar=frame(bag,panel,fill='x',padx=14,pady=11)
    receipt_button=btn(bagbar,'Last deposit',lambda:insights.receipt(session.uid))
    bagtitle=label(bagbar,'Inventory',gold,14,'Georgia',side='left')
    bagsearch=tk.StringVar()
    tk.Entry(bagbar,textvariable=bagsearch,width=20,bg=bg,fg=fg,insertbackground=gold,relief='flat').pack(side='right',ipady=6,padx=6)
    label(bagbar,'Search',dim,10,side='right',padx=6)
    baginfo=label(bag,'',dim,10,side='bottom',fill='x',padx=16,pady=9)
    bagtable=tree(bag,[('Item',235),('In bag',74),('Div each',98),('Bag div',90),('Deposited',98),('Withdrew',96),('Gained',82),('Loot div',99)])
    bagtable.tag_configure('weak',foreground='#ffb277')
    changesbar=frame(changes,panel,fill='x',padx=10,pady=10)
    modes={'Since last removal':'auto','Last removal':'last','Whole session':'session','Since checkpoint':'manual'}
    period=tk.StringVar(value=next(iter(modes)))
    modebox=ttk.Combobox(changesbar,textvariable=period,values=list(modes),state='readonly',width=22,font=('Segoe UI',10))
    modebox.pack(side='left',padx=(4,12))
    summary=label(changesbar,'',gold,11,'Segoe UI Semibold',side='left')
    def checkpoint():
        if session.changes.base is None or session.unknown:return
        session.changes.mark('manual',session.observed)
        period.set('Since checkpoint')
        populate(True)
        status.config(text='Checkpoint saved from the last inventory scan. Session totals are unchanged.')
    markbtn=btn(changesbar,'Set checkpoint',checkpoint)
    changeinfo=label(changes,'',dim,10,side='bottom',fill='x',padx=16,pady=9)
    changeslist=tree(changes,[('Item',260),('Before',90),('Added',92),('Removed',102),('After',90),('Net qty',95),('Net div',115)])
    changeslist.tag_configure('gain',foreground=green)
    changeslist.tag_configure('loss',foreground='#ffab91')
    for t in (changeslist,bagtable):
        t.message=tk.Label(t,bg=panel,fg=gold,font=('Georgia',14),justify='center')
    def placeholder(t,msg):
        if t.get_children():t.message.place_forget()
        else:
            t.message.configure(text=msg)
            t.message.place(relx=.5,rely=.58,anchor='center')
    mapbox=pages_ui['Maps']
    mapbar=frame(mapbox,panel,fill='x',padx=10,pady=9)
    def edit_map(*_):
        selection=maptable.selection()
        if selection and selection[0] in state.get('map_rows',{}):
            insights.edit(state['map_rows'][selection[0]],state['league'],lambda:map_view(True))
    def refresh_corrections():
        manual=Counter()
        qty=Counter()
        for e in history.adjustments(session.uid):
            manual[e['item']]+=e['value']
            qty[e['item']]+=e['qty']
        state['manual']={session.uid:manual}
        state['manual_qty']={session.uid:qty}
        state['detail_key']=None
        update_meter()
        populate(True)
    def correct_map():
        selection=maptable.selection()
        if selection and selection[0] in state.get('map_rows',{}):
            insights.correct(state['map_rows'][selection[0]],state['items'],refresh_corrections)
    def compare():
        if archive():insights.compare(state['league'])
    btn(mapbar,'Compare strategies',compare)
    correct_button=btn(mapbar,'Correct loot',correct_map)
    edit_map_button=btn(mapbar,'Set strategy',edit_map)
    mapstatus=label(mapbar,'',gold,10,side='left',padx=5)
    mapdetail=label(mapbox,'',dim,10,side='bottom',fill='x',padx=15,pady=12)
    maptable=tree(mapbox,[('Map',170),('Strategy',150),('Level',62),('Visits',62),('Time',92),('Loot (div)',94),('Div/h',90),('Entered',135)])
    maptable.message=tk.Label(maptable,bg=panel,fg=gold,font=('Georgia',14))
    maptable.tag_configure('active',foreground=green)
    def show_map(*_):
        selection=maptable.selection()
        correct_button.config(state='normal' if selection else 'disabled')
        edit_map_button.config(state='normal' if selection else 'disabled')
        record=state.get('map_rows',{}).get(selection[0]) if selection else None
        loot=state.get('loot',{}).get(selection[0],{}) if selection else {}
        summary='    •    '.join(f'{de(q,0)} × {n}' for n,(q,v) in sorted(loot.items(),key=lambda i:-i[1][1])[:4])
        prefix=(record['strategy']+'    •    ') if record and record['strategy'] else ''
        mapdetail.config(text=prefix+(summary or ('No gains recorded' if selection else 'Select a map to assign a strategy or see its top pickups.')))
    maptable.bind('<Double-1>',lambda e:edit_map() if maptable.identify_row(e.y) else None)
    maptable.bind('<<TreeviewSelect>>',show_map)
    def map_view(force):
        reader=state['reader'].message if prefs.get('maps',True) else 'Map tracking off'
        mapstatus.config(text=reader+'     •     '+scaling.get('_display','Waiting for game')+'     •     '+('Inventory baseline set' if session.last is not None else 'Open inventory before mapping'))
        def values(row,seconds,strategy):
            return (strategy or '—',row['level'],row['visits'],duration(seconds),de(row['total'],2),de(map_rate(row['total'],seconds),2),stamp(row['started']))
        if force or state.get('map_revision')!=history.revision:
            state['map_revision']=history.revision
            state['loot']={}
            state['map_rows']={}
            keep=maptable.selection()
            maptable.delete(*maptable.get_children())
            for i,r in enumerate(history.maps(state['league'])):
                key=r['id']+r['mapkey']
                state['map_rows'][key]=r
                state['loot'][key]=json.loads(r['items'])
                maptable.insert('','end',iid=key,text='  '+r['name'],values=values(r,r['seconds'],r['strategy']),tags=('alt',) if i%2 else ())
            if keep and maptable.exists(keep[0]):maptable.selection_set(keep)
            placeholder(maptable,'Enter a map to start tracking. Check Client.txt in Settings if needed.')
            show_map()
        k=session.maps.active
        if k and maptable.exists(session.uid+k):
            r=state['map_rows'][session.uid+k]
            maptable.item(session.uid+k,text='  ●  '+r['name'],tags=('active',),values=values(r,session.maps.duration(k),state['map_rows'][session.uid+k]['strategy']))
    def signed(n,quantity=False):
        return ('+' if n>0 else '')+(de(n,0) if quantity else compact(n))
    def populate(force=False):
        page=state['page']
        if page=='Stash':return
        if page=='Charts':return refresh_chart()
        if page=='Maps':return map_view(force)
        if page=='History':
            history_view.refresh(force)
            return
        items=state['items']
        key=(page,session.observed,session.changes.revision,id(items),period.get(),bagsearch.get())
        if not force and key==state.get('detail_key'):return
        state['detail_key']=key
        def price(n):return items.get(n,[0])[0]
        if page=='Inventory':
            receipt_button.config(state='normal' if session.receipt else 'disabled')
            bagtable.delete(*bagtable.get_children())
            current=session.current
            v=sum(price(n)*q for n,q in current.items())
            bagtitle.config(text='Inventory    ·    '+de(v)+' div')
            manual=state.get('manual',{}).get(session.uid,Counter())
            extra=state.get('manual_qty',{}).get(session.uid,Counter())
            names=current.keys() | manual.keys() | session.gained.keys() | session.deposited.keys() | session.withdrawn.keys()
            names=[n for n in names if bagsearch.get().casefold().strip() in n.casefold()]
            for j,n in enumerate(sorted(names,key=lambda n:(-current[n]*price(n),-session.earned[n],n))):
                q=current[n]
                weak=session.uncertain.get(n)
                prefix=f'!  {weak:.0%}  ' if weak is not None else '  '
                bagtable.insert('','end',text=prefix+n,image=item_icon(n),values=(de(q,0),compact(price(n)) if price(n) else '—',compact(q*price(n)),de(session.deposited[n],0),de(session.withdrawn[n],0),de(session.gained[n]+extra[n],0),compact(session.earned[n]+manual[n])),tags=(('weak',) if weak is not None else ())+ (('alt',) if j%2 else ()))
            placeholder(bagtable,'Click Start session to track another run.' if state.get('finished') else 'Open your inventory for two seconds to start.' if not session.observed else 'No matching items' if bagsearch.get() else 'No recognized stacks in your inventory')
            reason='Includes estimated deposits' if session.estimated else 'Awaiting first deposit' if session.pending else 'Transfers separate from loot'
            if session.uncertain:reason='Weak matches  ·  '+str(len(session.uncertain))
            baginfo.config(text=(f'Last scan  {stamp(session.observed)}    •    {session.unknown} unpriced stacks    •    Deposited  {de(sum(q*price(n) for n,q in session.deposited.items()))} div    •    {reason}' if session.observed else 'Move your cursor off the inventory grid while scanning.'))
            return
        markbtn.configure(state='normal' if session.changes.base is not None and not session.unknown else 'disabled')
        mode=modes[period.get()]
        when,diff=session.changes.report(mode)
        changeslist.delete(*changeslist.get_children())
        net=sum((a-r)*price(n) for n,(_,a,r,_) in diff.items())
        plus=sum(a for _,a,_,_ in diff.values())
        minus=sum(r for _,_,r,_ in diff.values())
        summary.config(text=f'+{de(plus,0)} added     −{de(minus,0)} removed     {signed(net)} div net')
        for n in sorted(diff,key=lambda n:(-abs(diff[n][1]-diff[n][2])*price(n),n)):
            before,a,r,after=diff[n]
            delta=a-r
            changeslist.insert('','end',text='  '+n,image=item_icon(n),values=(de(before,0),signed(a,True),signed(-r,True),de(after,0),signed(delta,True),signed(delta*price(n)) if price(n) else '—'),tags=('gain',) if delta>0 else ('loss',) if delta<0 else ())
        msg='No changes yet'
        if not session.observed:msg='Click Start session to track another run.' if state.get('finished') else 'Open your inventory for two seconds to start.'
        elif mode=='last':msg='No removal detected yet'
        elif mode=='auto' and session.changes.last_removal:msg='No changes since removal. Select Last removal to see what left.'
        placeholder(changeslist,msg)
        origin=('Removal at ' if mode=='last' else 'From ')+stamp(when) if when else 'Waiting for a scan'
        if mode=='auto' and not session.changes.last_removal:origin='From first scan  '+stamp(when) if when else origin
        changeinfo.config(text=origin+('    •    Partial scan skipped. Clear the grid and rescan.' if session.unknown else '    •    Inventory quantities at current prices. Deposits count as removals.'))
    bagsearch.trace_add('write',lambda *_:populate())
    modebox.bind('<<ComboboxSelected>>',lambda _:populate(True))
    def persist():
        save(cache(state['league']).with_suffix('.stash'),state['tabs'])
    def rename():
        tab=state['tabs'].get(state['active'])
        if tab:
            n=simpledialog.askstring('Tab name','Display name',initialvalue=tab['name'])
            if n:tab['name']=n;persist();render()
    def forget():
        k=state['active']
        if k and messagebox.askyesno('Forget tab','Remove this local snapshot?'):
            (root/(k+".png")).unlink(missing_ok=True);state['tabs'].pop(k,None);state['active']=None;persist();render()
    def forget_all():
        name=state['league']
        if not state['tabs']:return
        if not messagebox.askyesno('Forget all tabs?',f"Remove all saved tabs and sub-tabs for {name} from Vault?\n\nCapture will pause. Your in-game stash is unaffected.",default='no'):return
        current=cache(name).with_suffix('.stash')
        try:
            shared=set()
            for other in root.glob('*.stash'):
                if other!=current:shared.update(read(other))
            keys=set(state['tabs'])-shared
            save(current,{})
        except (OSError,ValueError) as e:
            messagebox.showerror('Could not clear tabs',str(e));return
        if state['enabled']:pause()
        state.update(gen=state['gen']+1,tabs={},active=None)
        render()
        status.config(text='Tabs cleared  •  Capture paused. Click Resume to start scanning again.')
        for k in keys:
            if len(k)==14 and all(ch in '0123456789abcdef' for ch in k):
                try:(root/(k+'.png')).unlink(missing_ok=True)
                except OSError:status.config(text='Tabs cleared. Some saved images could not be removed. Capture paused.')

    clearbar=frame(sidebar,panel,side='bottom',pady=10)
    clearbtn=btn(clearbar,'Forget all',forget_all)
    clearbtn.configure(fg='#f2a799')
    forget_button=btn(clearbar,'Forget',forget)
    rename_button=btn(clearbar,'Rename',rename)
    for button in (clearbtn,forget_button,rename_button):
        button.configure(padx=8,font=('Segoe UI Semibold',9))
    sidehead=frame(sidebar,panel,fill='x',padx=14,pady=10)
    def show_all():
        if not state.get('summary'):return
        state['active']=None
        state['combined']=True
        nav.selection_remove(*nav.selection())
        select()
    all_button=tk.Canvas(sidehead,height=42,width=1,highlightthickness=0,bd=0,bg=panel)
    all_button.pack(fill='x')
    def paint_all(event=None):
        row=all_button
        row.delete('all')
        width=row.winfo_width()
        count=len(state['tabs'])
        active=count and state.get('combined')
        focused=row.focus_get()==row
        hover=count and (focused or row.winfo_containing(*row.winfo_pointerxy())==row)
        row.configure(cursor='hand2' if count else '',takefocus=int(bool(count)),
                      bg='#243339' if hover else '#1c292f' if active else panel)
        if active:row.create_rectangle(0,5,3,37,fill=gold,outline='')
        if focused:row.create_rectangle(0,0,width-1,41,outline=gold)
        ink=gold if active else dim
        row.create_polygon(13,17,21,13,29,17,21,21,fill='',outline=ink)
        for y in (21,25):row.create_line(13,y,21,y+4,29,y,fill=ink)
        label_id=row.create_text(39,21,anchor='w',text='All tabs',fill=fg if count else dim,font=('Segoe UI Semibold',10))
        end=row.bbox(label_id)[2]+8
        value_id=row.create_text(width-10,21,anchor='e',text=de(state['divines'],2)+' div' if count else '—',
                                 fill=gold if count else dim,font=('Segoe UI Semibold',10))
        if row.bbox(value_id)[0]>end+29:
            row.create_text(end,21,anchor='w',text=str(count),fill=dim,font=('Segoe UI',9))
    for event in ('<Configure>','<Enter>','<Leave>','<FocusIn>','<FocusOut>'):
        all_button.bind(event,paint_all)
    for event in ('<Button-1>','<Return>','<space>'):
        all_button.bind(event,lambda e:show_all())
    nav=tree(sidebar,[('Tab',180),('Div',78)])
    nav.tag_configure('stale',foreground='#ffb277')
    line=frame(right,panel,fill='x',padx=12,pady=10)
    title=label(line,'',fg,12,'Segoe UI Semibold',side='left',padx=5)
    def review():
        k=state['active']
        if not k:return
        p=root/(k+'.png')
        if not p.exists():return
        im=cv.imread(str(p))
        tab=state['tabs'][k]
        flagged={r[0] for r in confidence.issues(tab).values()}
        for idx,(n,q,x,y,score,s) in enumerate(tab['rows']):
            x-=29;y-=tab.get('top',165)+9
            cv.rectangle(im,(x,y),(x+s,y+s),(170,223,125) if n in state['items'] and idx not in flagged else (60,120,255),2)
        win=tk.Toplevel(app);win.title('Scan review  •  Orange needs review or unpriced')
        pic=Image.fromarray(im[:,:,::-1]);pic.thumbnail((780,app.winfo_screenheight()-110))
        win.pic=ImageTk.PhotoImage(pic);tk.Label(win,image=win.pic).pack()
        shortcuts.dark_caption(win)
    inspect=btn(line,'View scan',review)

    query=tk.StringVar()
    searchbox=tk.Entry(line,textvariable=query,width=19,bg='#0c1317',fg=fg,insertbackground=gold,highlightthickness=1,highlightbackground=linecolor,highlightcolor=gold,relief='flat',font=('Segoe UI',11))
    searchbox.pack(side='right',ipady=6,padx=6)
    label(line,'Search',dim,10,side='right',padx=3)
    footer=frame(right,panel,side='bottom',fill='x',padx=10,pady=5)
    check_button=btn(footer,'Review scans',lambda:show_checks())
    check_button.config(fg='#ffb277')
    info=label(footer,'',dim,10,fill='x',padx=6,pady=5)
    columns=[('Item',220),('Qty',62),('Div each',92),('Price Δ',97),('Total div',95),('Match',76)]
    rows=tree(right,columns)
    rows.tag_configure('skip',foreground=gold)
    rows.tag_configure('weak',foreground='#ffb277')
    checks=tk.Frame(right,bg=panel)
    check_head=frame(checks,panel,fill='x',padx=12,pady=10)
    btn(check_head,'Back',checks.place_forget)
    open_check=btn(check_head,'Show stack',lambda:choose_check(False))
    accept_check=btn(check_head,'Mark reviewed',lambda:choose_check(True))
    check_title=label(check_head,'Scan review',gold,12,'Segoe UI Semibold',side='left',padx=4)
    check_note=label(checks,'',dim,10,side='bottom',fill='x',padx=14,pady=10)
    check_table=tree(checks,[('Item',192),('Tab',103),('Before',70),('Now',70),('Reason',158)])
    check_table.tag_configure('risk',foreground='#ffb277')
    check_data={}
    def refresh_checks():
        selected=check_table.selection()
        keep=selected[0] if selected else None
        check_table.delete(*check_table.get_children())
        check_data.clear()
        for key,flags in state['flags'].items():
            for ident,detail in flags.items():
                idx,name,before,after,reason=detail
                uid=key+'|'+ident
                check_data[uid]=(key,ident,detail)
                check_table.insert('','end',iid=uid,text='  '+name,image=item_icon(name),
                    values=(state['tabs'][key]['name'],'—' if before is None else de(before,0),de(after,0),reason),
                    tags=(('alt',) if len(check_data)%2==0 else ())+ (('risk',) if before is not None else ()))
        count=len(check_data)
        check_title.config(text=f'Scan review   ·   {count}')
        if not count:
            checks.place_forget()
            return
        priority=sorted(check_data,key=lambda uid:check_data[uid][2][2] is None)
        check_table.set_children('',*priority)
        chosen=keep if keep in check_data else priority[0]
        check_table.selection_set(chosen)
        check_table.see(chosen)
        explain_check()
    def explain_check(*_):
        ids=check_table.selection()
        if not ids or ids[0] not in check_data:return
        key,ident,(idx,name,before,after,reason)=check_data[ids[0]]
        open_check.config(text='Show tab' if idx is None else 'Show stack')
        accept_check.config(state='disabled' if name=='Unknown' else 'normal')
        if idx is None:note='This item disappeared. Check the in-game search and reopen the tab to rescan.'
        elif before is not None:note='Quantities include every stack of this item in the tab. Review transfers before confirming.'
        elif name=='Unknown':note='Excluded from value. Choose Show stack, then double-click the highlighted row to correct it.'
        else:note='Icon similarity is below 87%. Check the stack before relying on its value.'
        check_note.config(text=note)
    def show_checks():
        refresh_checks()
        if check_data:
            checks.place(x=0,y=0,relwidth=1,relheight=1)
            checks.lift()
            check_table.focus_set()
    def choose_check(confirm):
        ids=check_table.selection()
        if not ids or ids[0] not in check_data:return
        key,ident,detail=check_data[ids[0]]
        tab=state['tabs'].get(key)
        if not tab or confidence.issues(tab).get(ident)!=detail:return
        if confirm:
            if detail[1]=='Unknown':return
            confidence.accept(tab,ident)
            persist()
            render()
            return
        checks.place_forget()
        query.set('')
        nav.selection_set(key)
        nav.see(key)
        select()
        if detail[0] is not None:
            row=str(detail[0])
            rows.selection_set(row)
            rows.see(row)
            rows.focus(row)
            rows.focus_set()
    check_table.bind('<<TreeviewSelect>>',explain_check)
    check_table.bind('<Double-1>',lambda e:choose_check(False))
    check_table.bind('<Return>',lambda e:choose_check(False))
    check_table.bind('<Escape>',lambda e:checks.place_forget())
    empty=tk.Frame(right,bg=panel)
    emptytitle=label(empty,'',gold,19,'Georgia',pady=8)
    emptybody=label(empty,'',dim,11,pady=(4,16))
    emptybody.config(justify='center')
    def item_icon(n):
        if n not in state['items']:return ''
        url=state['items'][n][1]
        images=state['images']
        if url not in images:
            try:
                with Image.open(getpath(url)) as im:
                    images[url]=ImageTk.PhotoImage(im.convert('RGBA').resize((34,34),Image.Resampling.LANCZOS))
            except OSError:return ''
        return images[url]
    def order(n):
        state['reverse']=not state['reverse'] if state['sort']==n else n!='Item'
        state['sort']=n
        select()
    def select(*_):
        if nav.selection():
            k=nav.selection()[0]
            if k not in state['tabs']:return
            state.update(active=k,combined=False)
            tab=state['tabs'][k]
        elif state.get('combined') and state.get('summary'):
            k=None
            tab=state['summary']
        else:return
        combined=k is None
        items=state['items']
        paint_all()
        for button in (rename_button,forget_button):
            button.config(state='disabled' if combined else 'normal')
        if combined and state['sort']=='Match':state['sort']='Total div';state['reverse']=True
        if not combined and state['sort']=='Tabs':state['sort']='Total div';state['reverse']=True
        flagged=state['flag_names'] if combined else {v[0] for v in state['flags'].get(k,{}).values()}
        key=(k,tab['when'],repr(tab['rows']),id(items),query.get(),state['sort'],state['reverse'],tab['name'],k in state['stale'],state['reference'],frozenset(flagged))
        last=state.get('table_key')
        if key==last and rows.get_children():return
        preserve=last and last[0]==k and key[4:7]==last[4:7]
        scroll=rows.yview()[0] if preserve else 0
        selected=rows.selection() if preserve else ()
        state['table_key']=key
        title.config(fg='#ffb277' if k in state['stale'] else fg,text=tab['name'][:23]+'    ·    '+(de(state['divines'],2) if combined else de(value(tab['rows'],items)))+' div')
        if combined:inspect.pack_forget()
        else:
            if not inspect.winfo_manager():inspect.pack(side='right',padx=4,before=searchbox)
            inspect.config(state='normal' if (root/(k+'.png')).exists() else 'disabled')
        rows.delete(*rows.get_children())
        for i,(n,w) in enumerate(columns):
            heading='Tabs' if combined and n=='Match' else n
            if n=='Price Δ' and state.get('reference'):
                age=state['price_time']-state['reference']
                heading='Δ '+(str(round(age/3600))+'h' if age>=3600 else str(max(1,round(age/60)))+'m')
            rows.heading(n if i else '#0',text=heading+(('  ↓' if state['reverse'] else '  ↑') if (n if n=='Price Δ' else heading)==state['sort'] else ''),command=lambda col=n if n=='Price Δ' else heading:order(col))
        def sortkey(pair):
            n,q,x,y,score,s=pair[1];p=items.get(n,[0])[0]
            return {'Item':n.lower(),'Qty':q,'Div each':p,'Total div':p*q,'Price Δ':state['price_changes'].get(n,float('-inf') if state['reverse'] else float('inf')),'Match':score,'Tabs':score}[state['sort']]
        results=[(i,r) for i,r in enumerate(tab['rows']) if query.get().strip().casefold() in r[0].casefold()]
        for j,(i,r) in enumerate(sorted(results,key=sortkey,reverse=state['reverse'])):
            n,q,x,y,score,s=r
            price=items.get(n,[None])[0]
            warn=(n if combined else i) in flagged
            tags=(['weak'] if warn else [])+(['alt'] if j%2 else [])+([] if price else ['skip'])
            rows.insert('','end',iid=str(i),text=('!  ' if warn else '  ')+n,image=item_icon(n),values=(de(q,0),compact(price) if price else '—',wealth.delta_text(state['price_changes'].get(n)),compact(price*q) if price else '—',de(score,0) if combined else 'Edited' if score<0 else f'{score:.0%}'),tags=tuple(tags))
        rows.yview_moveto(scroll)
        if selected and rows.exists(selected[0]):rows.selection_set(selected)
        if combined:
            subtotal=value([r for _,r in results],items)
            skipped=f"    ·    {tab['unknown']} unknown stacks excluded" if tab['unknown'] else ''
            info.config(text=f"{len(results)} items    ·    {de(subtotal,2)} div shown{skipped}    ·    Double-click for locations")
        elif k in state['stale']:info.config(text=f"Stale   ·   Last scan {stamp(tab['when'])}   ·   Open this tab in PoE 2 to refresh.")
        else:info.config(text=f"{len(results)} stacks    •    Scanned {stamp(tab['when'])}    •    Double-click to correct a stack")
        info.config(fg='#ffb277' if k in state['stale'] else dim)
        if results:empty.place_forget()
        else:
            emptytitle.config(text='No matching stacks' if query.get() else 'No stacks detected')
            emptybody.config(text='Try another search.' if query.get() else 'Clear the in-game search and reopen this tab.')
            empty.place(relx=.49,rely=.56,anchor='center')
    def render():
        tabs={k:t for k,t in state['tabs'].items() if usable(t['rows']) or any(r[4]<0 for r in t['rows'])}
        state['flags']={k:confidence.issues(t) for k,t in tabs.items()}
        state['flag_names']={v[1] for flags in state['flags'].values() for v in flags.values()}
        count=sum(map(len,state['flags'].values()))
        if count:
            check_button.config(text=f'Review scans  ·  {count}')
            if not check_button.winfo_manager():check_button.pack(side='right',padx=4,before=info)
        else:check_button.pack_forget()
        if checks.winfo_manager():refresh_checks()
        if state['active'] not in tabs:state['active']=None
        items=state['items']=state['scanner'].items if state['scanner'] else {}
        allrows=[r for t in tabs.values() for r in t['rows']]
        v=value(allrows,items)
        priced=sum(r[0] in items for r in allrows)
        now=time.time()
        state['worth_check']=time.monotonic()+60
        state['stale']=wealth.stale_tabs(tabs,now)
        state['summary_count']=len(tabs)
        quote_key=(state['league'],state.get('price_time'))
        try:
            if state.get('quote_key')!=quote_key:
                state['reference'],state['price_changes']=portfolio.quotes(*quote_key,items)
                state['quote_key']=quote_key
            if items:
                portfolio.record(state['league'],now,v,len(tabs),len(state['stale']),len(allrows)-priced)
        except sqlite3.Error:
            state.update(reference=None,price_changes={},quote_key=None)
            status.config(text='Could not save net worth history.')
        state.update(amount=de(v,2),divines=v,stats=f"{len(tabs)} saved {'tab' if len(tabs)==1 else 'tabs'}     ·     {priced} priced stacks     ·     {len(allrows)-priced} unpriced")
        draw()
        market.config(text='poe.ninja    ·    '+(stamp(state['price_time']) if state.get('price_time') else 'Waiting for prices'))
        for k in nav.get_children():
            if k not in tabs:nav.delete(k)
        if not tabs:rows.delete(*rows.get_children())
        if not hasattr(nav,'images'):nav.images={}
        nav.images={k:v for k,v in nav.images.items() if k in tabs}
        for i,(k,t) in enumerate(tabs.items()):
            if k not in nav.images:
                pic=Image.fromarray(decode(t['badge'])[:,:,::-1])
                pic.thumbnail((61,23),Image.Resampling.LANCZOS)
                nav.images[k]=ImageTk.PhotoImage(pic)
            stale=k in state['stale']
            opts=dict(text=('  !  ' if state['flags'][k] else '  ')+t['name'],image=nav.images[k],values=(de(value(t['rows'],items)),),
                      tags=(('alt',) if i%2 else ())+(('stale',) if stale or state['flags'][k] else ()))
            if nav.exists(k):nav.item(k,**opts)
            else:nav.insert('','end',iid=k,**opts)
        state['summary']=summarize(tabs) if tabs else None
        paint_all()
        clearbtn.configure(state='normal' if tabs else 'disabled')
        if tabs and state.get('combined'):
            show_all()
        elif tabs:
            selected=state['active'] or next(iter(tabs))
            if nav.selection()!=(selected,):nav.selection_set(selected)
            select()
            nav.see(state['active'])
        else:
            state.update(combined=False,table_key=None)
            paint_all()
            for button in (rename_button,forget_button):button.config(state='disabled')
            inspect.config(state='disabled');title.config(text='Stash overview',fg=fg);info.config(fg=dim)
            info.config(text='Vault only values recognized stacks. Equipment is excluded.')
            emptytitle.config(text='Ready for your first scan')
            emptybody.config(text='Open a stash tab in Path of Exile 2 and clear the search.\nMove the cursor off the grid and wait two seconds.')
            empty.place(relx=.49,rely=.56,anchor='center')
    def delayed_search(*_):
        if state.get('search_job'):app.after_cancel(state['search_job'])
        state['search_job']=app.after(90,select)
    query.trace_add('write',delayed_search)
    searchbox.bind('<Escape>',lambda e:query.set(''))

    nav.bind('<<TreeviewSelect>>',select)
    nav.bind('<Button-1>',lambda e:checks.place_forget())
    all_button.bind('<Button-1>',lambda e:checks.place_forget(),add='+')
    def edit(e):
        idx=rows.identify_row(e.y)
        if not idx:return
        if state.get('combined'):
            name=state['summary']['rows'][int(idx)][0]
            locations=state['summary']['sources'][name]
            win=insights.window('Item locations',510,370)
            label(win,name,fg,12,'Segoe UI Semibold',fill='x',padx=20,pady=(0,12))
            label(win,'Double-click a tab to view its stacks.',dim,10,side='bottom',fill='x',padx=18,pady=12)
            table=tree(frame(win,panel,fill='both',expand=True,padx=18),[('Tab',220),('Qty',90),('Total div',115)])
            price=state['items'].get(name,[0])[0]
            for key,qty in sorted(locations.items(),key=lambda x:-x[1]):
                table.insert('','end',iid=key,text='  '+state['tabs'][key]['name'],image=nav.images[key],values=(de(qty,0),compact(qty*price) if price else '—'))
            def jump(event):
                key=table.identify_row(event.y)
                if key and nav.exists(key):
                    win.destroy()
                    nav.selection_set(key)
                    nav.see(key)
                    select()
            table.bind('<Double-1>',jump)
            return
        tab=state['tabs'][state['active']];r=tab['rows'][int(idx)]
        n=simpledialog.askstring('Correct stack','Item name as listed on poe.ninja',initialvalue=r[0])
        if not n:return
        q=simpledialog.askinteger('Correct quantity','Quantity',initialvalue=r[1],minvalue=0)
        if q is None:return
        if state['tabs'].get(state['active']) is not tab or int(idx)>=len(tab['rows']) or tab['rows'][int(idx)]!=r:
            status.config(text='Scan changed during correction. Select the stack again.')
            return
        tab['rows'][int(idx)]=[n,q,r[2],r[3],-1,r[5]]
        tab.get('check_qty',{}).pop(r[0],None)
        persist();render()
    rows.bind('<Double-1>',edit)
    def poll():
        try:
            while not events.empty():
                kind,gen,data=events.get()
                if kind in ('version','progress','install','update_error'):
                    if update_result(kind,data):return
                    continue
                if gen!=state['gen']:continue
                if kind=='shortcut':
                    if not app.grab_current():actions[data]()
                    continue
                if kind=='panels':
                    diagnostic('stash=%d bag=%d hover=%d'%data)
                    stash,visible,hover=data
                    if not visible:state['signal']=('Ready',green) if session.last is not None else ('Open bag',gold)
                    elif hover:state['signal']=('Move cursor',gold)
                    else:state['signal']=('Reading…',gold)
                elif kind=='location' and state['enabled']:
                    diagnostic('capture='+data)
                    if data=='off':
                        session.suspend()
                        state['signal']=('No game',dim)
                        archive()
                        live.config(text='●   Waiting')
                    else:live.config(text='●   '+data)
                elif kind=='away':session.in_stash=False
                elif kind=='pack' and state['enabled'] and not state.get('finished') and data[2]==state.get('run_id',0):
                    removed=Counter()
                    if data[3]:
                        badge,page,latest=data[3]
                        old=next((t for t in state['tabs'].values() if t.get('page','')==page and similar(decode(t['badge']),badge)),None)
                        if old and usable(latest) and all(r[0]!='Unknown' for r in latest):
                            for n,q,*_ in old['rows']:removed[n]+=q
                            for n,q,*_ in latest:removed[n]-=q
                    baseline=session.last is None
                    session.observe(data[0],state['items'],data[1],removed,prefs.get('strict',False),data[4],prefs.get('recover',True))
                    state['signal']=('Partial',gold) if session.unknown else ('Scanned',green)
                    diagnostic('baseline=%d stacks=%d unknown=%d deposits=%d withdrawals=%d gains=%d estimated=%d'%(
                        baseline,len(data[0]),session.unknown,sum(session.deposited.values()),
                        sum(session.withdrawn.values()),sum(session.gained.values()),sum(session.estimated.values())))
                    archive()
                    populate()
                elif kind=='scan' and state['enabled']:
                    b,rr,im,y,page=data
                    k=record(state['tabs'],b,rr,page=page)
                    if k is None:continue
                    if not state.get('combined'):state['active']=k
                    state['tabs'][k]['top']=y
                    cv.imwrite(str(root/(k+'.png')),im)
                    persist();render()
                    status.config(text=f"Updated {state['tabs'][k]['name'][:18]}   ·   {len(rr)} stacks")
                elif kind=='prices':
                    state['scanner']=data
                    state['price_time']=read(cache(state['league'])).get('when')
                    if recover_unknowns(state['tabs'],data):persist()
                    render();status.config(text='Exchange prices updated')
                elif kind=='error':status.config(text=data)
        except Exception as e:status.config(text=str(e))
        app.after(300,poll)
    insights=Insights(app,history,(frame,label,btn,tree,item_icon),(bg,panel,fg,dim,gold,green))
    history_view=HistoryView(pages_ui['History'],history,session,state,(frame,label,btn,tree,item_icon),(bg,panel,fg,dim,gold,green),clear_history,insights.receipt,compare,open_chart)
    st.configure('TNotebook',background=bg,borderwidth=0)
    st.configure('TNotebook.Tab',background=linecolor,foreground=dim,padding=(18,9))
    st.map('TNotebook.Tab',background=[('selected',panel)],foreground=[('selected',gold)])
    def apply_settings(options):
        if 'hotkeys' in options:keys.apply(options['hotkeys'])
        changed=options.get('basic_only',False)!=prefs.get('basic_only',False)
        if 'basic_only' in options and changed:
            session.last=None
            session.pending.clear()
            session.current.clear()
            session.changes=session.changes.__class__()
            session.observed=None
            state['run_id']=state.get('run_id',0)+1
        if 'maps' in options and (options['maps']!=prefs.get('maps',True) or options['logpath']!=(prefs.get('logpath') or detected)):
            session.maps.leave()
            session.maps.last=None
            state.update(reader=maps.Tail(options['logpath'] or detected),zone=None)
            archive()
        prefs.update(options)
        scaling.update(auto_scale=prefs.get('auto_scale',True),_next=0)
        style_overlay()
        state['compact']=None
        responsive(type('Size',(),dict(widget=app,height=app.winfo_height()))())
        remember()
        update_meter()
    actions=dict(overlay=toggle_mini,through=lambda:apply_settings({'through':not prefs.get('through',False)}),
        checkpoint=checkpoint,pause=pause,finish=reset)
    settings_button=btn(bottom,'Settings',lambda:preferences.settings(app,prefs,apply_settings,(bg,panel,fg,dim,gold),detected))
    settings_button.pack_configure(before=version_label)
    style_overlay()
    switch('Stash')
    openleague();poll();tick()
    try:keys.apply(prefs.get('hotkeys',{}))
    except ValueError as exc:status.config(text=str(exc))
    threading.Thread(target=watch,daemon=True).start()
    def periodic():
        if state['enabled']:refresh()
        app.after(1800000,periodic)
    app.after(1800000,periodic)
    if '--test' in sys.argv:app.after(1600,app.destroy)
    app.mainloop()
if __name__=='__main__':
    try:run()
    except Exception:
        (root/'error.log').write_text(traceback.format_exc())
        if '--self-test' not in sys.argv:c.windll.user32.MessageBoxW(0,str(root/'error.log'),'Vault startup error',0)
        raise
