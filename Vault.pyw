from session import Session, de, compact
import updater, subprocess, webbrowser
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

    app.title('Vault   /   Path of Exile 2')
    app.geometry(f"{min(1200,app.winfo_screenwidth()-40)}x{min(855,app.winfo_screenheight()-90)}")
    app.minsize(975,640)
    app.tk.call('tk','scaling',1.33)
    bg='#0b1014';panel='#121b21';gold='#ebc488';fg='#f0eee7';dim='#a2b3bc';green='#69dabe'
    linecolor='#28353b'
    app.configure(bg=bg)
    app.option_add('*Font','{Segoe UI} 11')
    here=pathlib.Path(__file__).parent
    app.iconbitmap(str(here/'Vault.ico'))
    def frame(parent,color=bg,**kw):
        w=tk.Frame(parent,bg=color);w.pack(**kw);return w
    def label(parent,text,color=fg,size=11,face='Segoe UI',**kw):
        w=tk.Label(parent,bg=parent['bg'],fg=color,text=text,font=(face,size),anchor='w',bd=0)
        w.pack(**kw);return w
    def btn(parent,text,cmd,primary=False):
        idle='#ebc488' if primary else '#223038'
        hover='#ffe0a6' if primary else '#334650'
        w=tk.Button(parent,bg=idle,fg='#191712' if primary else fg,activebackground=hover,activeforeground='#161514' if primary else fg,text=text,command=cmd,relief='flat',bd=0,padx=15,pady=8,cursor='hand2',font=('Segoe UI Semibold',10),disabledforeground='#77878d')
        w.bind('<Enter>',lambda e:w.config(bg=hover))
        w.bind('<Leave>',lambda e:w.config(bg=idle))
        w.pack(side='right',padx=4);return w
    events=queue.Queue()
    state=dict(enabled=True,scanner=None,active=None,gen=0,busy=False)
    league=tk.StringVar(value=(root/'league.txt').read_text() if (root/'league.txt').exists() else default)
    session=Session()
    def watch():
        invprev=invlast=None
        location=None
        prev=done=None
        with mss.MSS() as cam:
            while True:
                time.sleep(.55)
                try:
                    gen=state['gen']
                    run_id=state.get('run_id',0)
                    sc=state['scanner']
                    framepair=capture(cam) if state['enabled'] and sc else None
                    if framepair is None:
                        if location!='off':events.put(('location',gen,'off'))
                        location='off';invprev=invlast=prev=done=None
                        continue
                    im,inv,stash,front=framepair
                    mode='Game' if front else 'Background'
                    if location!=mode:events.put(('location',gen,mode))
                    location=mode
                    pack=inventory_grid(inv)
                    if pack is None:
                        invprev=invlast=None
                        if not stash:events.put(('away',gen,None))
                    else:
                        # Require two agreeing reads. Animation outside item stacks is irrelevant.
                        rr=read_inventory(sc,pack)
                        mark=(gen,run_id,id(sc),stash,tuple(row[:4] for row in rr))
                        if mark==invprev and mark!=invlast:
                            events.put(('pack',gen,(rr,stash,run_id)))
                            invlast=mark
                        invprev=mark
                    h=header(im) if im is not None else None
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
                    rows=sc.scan(im,y,page)
                    events.put(('scan',gen,(b,rows,part.copy(),y,page)))
                    done=sig
                except Exception as e:
                    events.put(('error',state['gen'],str(e)));time.sleep(3)

    st=ttk.Style();st.theme_use('clam')
    st.configure('TCombobox',fieldbackground=panel,background=panel,arrowcolor=gold,foreground=fg,bordercolor=linecolor,lightcolor=panel,darkcolor=panel,padding=7,insertcolor=fg)
    st.map('TCombobox',fieldbackground=[('readonly',panel)],bordercolor=[('focus',gold)])
    app.option_add('*TCombobox*Listbox.background',panel)
    app.option_add('*TCombobox*Listbox.foreground',fg)
    head=frame(app,fill='x',padx=23,pady=15)
    logo=tk.Canvas(head,width=40,height=40,bg=bg,highlightthickness=0)
    logo.pack(side='left')
    for radius in (18,13):
        logo.create_polygon(20,20-radius,20+radius,20,20,20+radius,20-radius,20,outline=gold,width=1,fill='')
    logo.create_polygon(20,10,26,20,20,30,14,20,fill=gold)
    label(head,'V A U L T',gold,19,'Georgia',side='left',padx=(10,18))
    label(head,'PATH OF EXILE  2',dim,9,'Segoe UI Semibold',side='left')
    def pause():
        state['enabled']=not state['enabled']
        state['run_id']=state.get('run_id',0)+1
        if not state['enabled']:session.suspend()
        toggle.config(text='Ⅱ   Pause' if state['enabled'] else '▶   Resume')
        live.config(text='●   Watching' if state['enabled'] else '●   Paused',fg=green if state['enabled'] else gold)
        status.config(text='Watching PoE 2' if state['enabled'] else 'Capture paused')
    toggle=btn(head,'Ⅱ   Pause',pause,True)
    live=label(head,'●   Watching',green,10,'Segoe UI Semibold',side='right',padx=(16,18))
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
        if not name or state['busy']:return
        session.__init__()
        state.update(gen=state['gen']+1,scanner=None,league=name,active=None,tabs=read(cache(name).with_suffix('.stash')))
        if upgrade(state['tabs']):persist()
        (root/'league.txt').write_text(name)
        data=read(cache(name))
        if data:state['scanner']=Scanner(data['items'])
        if recover_idols(state['tabs'],state['scanner']):persist()
        render()
        status.config(text='Watching PoE 2  •  '+name)
        if time.time()-data.get('when',0)>1800 or not any(v[2]=='Idols' for v in data.get('items',{}).values()):refresh()

    btn(head,'Open',openleague)
    combo=ttk.Combobox(head,textvariable=league,values=[default,'Standard'],width=24,font=('Segoe UI',10))
    combo.pack(side='right',padx=4)
    combo.bind('<Return>',lambda e:openleague())
    hero=tk.Canvas(app,bg=bg,height=195,highlightthickness=0)
    hero.pack(fill='x',padx=25)
    art=Image.open(here/'vault-art.png').convert('RGB')
    state.update(amount='0,000',exchange='Waiting for prices',stats='',images={},sort='Total div',reverse=True)
    def draw(*_):
        w,h=hero.winfo_width(),hero.winfo_height()
        if w<10:return
        if getattr(hero,'last',None)!=(w,h):
            hero.photo=ImageTk.PhotoImage(ImageOps.fit(art,(w,h),method=Image.Resampling.BILINEAR,centering=(.5,.47)))
            hero.last=(w,h)
        hero.delete('all')
        hero.create_image(0,0,image=hero.photo,anchor='nw')
        hero.create_rectangle(0,0,w-1,h-1,outline='#685338')
        for x,s in [(1,1),(w-2,-1)]:
            for y,t in [(1,1),(h-2,-1)]:
                hero.create_line(x+22*s,y,x,y,x,y+22*t,fill=gold,width=2)
        def txt(x,y,text,font,color):
            return hero.create_text(x,y,text=text,font=font,fill=color,anchor='w')
        txt(30,31,'E S T I M A T E D   S T A S H   V A L U E',('Segoe UI Semibold',9),gold)
        n=txt(27,79,state['amount'],('Georgia',35),fg)
        txt(hero.bbox(n)[2]+9,87,'Divine Orbs',('Georgia',15),gold)
        txt(30,123,state['exchange'],('Segoe UI',12),fg)
        hero.create_line(31,145,332,145,fill='#665236')
        txt(30,168,state['stats'],('Segoe UI Semibold',10),'#c4d2d1')
    hero.bind('<Configure>',draw)
    bottom=frame(app,side='bottom',fill='x',padx=21,pady=12)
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
            updatebtn.config(text=f'Downloading  {data}%');return
        updatebtn.config(state='normal',text='Check for updates')
        if kind=='version':
            if not data:
                messagebox.showinfo('Vault updates','You have the latest version of Vault ('+updater.VERSION+').')
            elif messagebox.askyesno('Update Vault',f'Version {data[0]} is available on GitHub. Download and install it now?\n\nVault will restart. Your saved tabs will stay on this PC.'):
                update_task(data[1])
        elif kind=='install':
            subprocess.Popen([str(data),'/SILENT','/NORESTART','/VAULTUPDATE=1'])
            app.destroy()
        elif messagebox.askyesno('Vault updates',data+'\n\nOpen the private GitHub release page?'):
            webbrowser.open(updater.RELEASES)
    updatebtn=btn(bottom,'Check for updates',update_task)
    label(bottom,'v'+updater.VERSION,dim,10,side='right',padx=12)
    status=label(bottom,'',dim,10,side='left',padx=4)
    meter=frame(app,panel,fill='x',padx=25,pady=(8,0))
    pref=root/'overlay.json'
    prefs=read(pref)
    overlay=tk.Toplevel(app)
    overlay.withdraw()
    overlay.overrideredirect(True)
    overlay.attributes('-topmost',True)
    overlay.attributes('-alpha',.94)
    overlay.geometry('200x93+%d+%d'%(max(0,min(prefs.get('x',22),app.winfo_screenwidth()-200)),max(0,min(prefs.get('y',140),app.winfo_screenheight()-93))))
    tile=tk.Canvas(overlay,bg=bg,highlightthickness=1,highlightbackground='#9c7d4e',cursor='fleur')
    tile.pack(fill='both',expand=True)
    tile.create_rectangle(0,0,4,94,fill=gold,outline='')
    tile.create_text(15,15,text='VAULT',font=('Segoe UI Semibold',9),anchor='w',fill=gold)
    mini_clock=tile.create_text(185,15,anchor='e',font=('Segoe UI',9),fill=dim)
    mini_rate=tile.create_text(14,43,anchor='w',font=('Segoe UI Semibold',16),fill=green)
    tile.create_line(15,62,185,62,fill=linecolor)
    tile.create_text(15,77,text='Loot',font=('Segoe UI Semibold',10),anchor='w',fill=dim)
    mini_total=tile.create_text(185,77,anchor='e',font=('Segoe UI Semibold',11),fill=gold)
    def drag_start(e):state['drag']=(e.x,e.y)
    def drag(e):
        x,y=state['drag']
        overlay.geometry(f'+{max(0,e.x_root-x)}+{max(0,e.y_root-y)}')
    def remember(*_):
        if overlay.winfo_ismapped():prefs.update(x=overlay.winfo_x(),y=overlay.winfo_y())
        save(pref,prefs)
    def toggle_mini(*_):
        prefs['visible']=not prefs.get('visible',False)
        if prefs['visible']:overlay.deiconify()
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
    def reset():
        if session.observed and not messagebox.askyesno('Reset session','Clear session loot, inventory changes and the checkpoint? Tracking starts again on your next scan.'):return
        session.__init__()
        state['run_id']=state.get('run_id',0)+1
        populate(True)
        status.config(text='Session reset. Open inventory to set the baseline.')
    btn(meter,'Reset session',reset)

    rate=label(meter,'',green,13,'Segoe UI Semibold',side='left',padx=14,pady=8)
    metrics=label(meter,'',fg,10,side='left',padx=5)
    def tick():
        seconds=int(session.seconds())
        clock=f'{seconds//3600:02d}:{seconds//60%60:02d}:{seconds%60:02d}'
        text=de(session.rate(),2)+' div/h' if session.observed and seconds else '— div/h'
        rate.config(text=text)
        tile.itemconfig(mini_rate,text=text,font=('Segoe UI Semibold',16 if len(text)<13 else 12))
        tile.itemconfig(mini_total,text=de(session.total())+' div')
        tile.itemconfig(mini_clock,text=clock if session.started is not None else ('Paused' if session.observed else 'Waiting'))
        amount=sum(q*state['items'].get(n,[0])[0] for n,q in session.current.items())
        metrics.config(text=(f'{clock}     •     Loot  {de(session.total())} div     •     Bag  {de(amount)} div' if session.observed else 'Open inventory for two seconds to start tracking'))
        populate()
        app.after(1000,tick)
    bar=frame(app,fill='x',padx=21,pady=9)

    btn(bar,'↻   Refresh prices',refresh)
    market=label(bar,'',dim,10,side='right',padx=12)
    body=frame(app,fill='both',expand=True,padx=25)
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
    pages_ui={'Stash':stash,'Inventory':tk.Frame(body,bg=panel),'Changes':tk.Frame(body,bg=panel)}
    tabbuttons={}
    state['page']='Stash'
    def switch(name):
        for key,widget in pages_ui.items():
            widget.pack_forget()
            tabbuttons[key].configure(bg='#31403f' if key==name else bg,fg=gold if key==name else dim)
        state['page']=name
        pages_ui[name].pack(fill='both',expand=True)
        populate(True)
    for name in pages_ui:
        b=tk.Button(bar,text=name,font=('Segoe UI Semibold',11),bd=0,relief='flat',cursor='hand2',padx=17,pady=7,activebackground='#334650',activeforeground=gold,command=lambda n=name:switch(n))
        b.pack(side='left',padx=4)
        tabbuttons[name]=b
    bag=pages_ui['Inventory']
    changes=pages_ui['Changes']
    bagbar=frame(bag,panel,fill='x',padx=14,pady=11)
    bagtitle=label(bagbar,'Inventory',gold,14,'Georgia',side='left')
    bagsearch=tk.StringVar()
    tk.Entry(bagbar,textvariable=bagsearch,width=20,bg=bg,fg=fg,insertbackground=gold,relief='flat').pack(side='right',ipady=6,padx=6)
    label(bagbar,'Search',dim,10,side='right',padx=6)
    baginfo=label(bag,'',dim,10,side='bottom',fill='x',padx=16,pady=9)
    bagtable=tree(bag,[('Item',285),('In bag',100),('Div each',117),('Bag div',110),('Gained',100),('Loot div',115)])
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
    def signed(n,quantity=False):
        return ('+' if n>0 else '')+(de(n,0) if quantity else compact(n))
    def populate(force=False):
        page=state['page']
        if page=='Stash':return
        items=state['items']
        key=(page,session.observed,session.changes.revision,id(items),period.get(),bagsearch.get())
        if not force and key==state.get('detail_key'):return
        state['detail_key']=key
        def price(n):return items.get(n,[0])[0]
        if page=='Inventory':
            bagtable.delete(*bagtable.get_children())
            current=session.current
            v=sum(price(n)*q for n,q in current.items())
            bagtitle.config(text='Inventory    ·    '+de(v)+' div')
            names=current.keys() | session.gained.keys()
            names=[n for n in names if bagsearch.get().casefold().strip() in n.casefold()]
            for j,n in enumerate(sorted(names,key=lambda n:(-current[n]*price(n),-session.earned[n],n))):
                q=current[n]
                bagtable.insert('','end',text='  '+n,image=item_icon(n),values=(de(q,0),compact(price(n)) if price(n) else '—',compact(q*price(n)),de(session.gained[n],0),compact(session.earned[n])),tags=('alt',) if j%2 else ())
            placeholder(bagtable,'Open your inventory for two seconds to start.' if not session.observed else 'No matching items' if bagsearch.get() else 'No recognized stacks in your inventory')
            baginfo.config(text=(f'Last scan  {stamp(session.observed)}    •    {session.unknown} unpriced stacks    •    Gained and loot cover the full session.' if session.observed else 'Move your cursor off the inventory grid while scanning.'))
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
        if not session.observed:msg='Open your inventory for two seconds to start.'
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

    clearbar=frame(sidebar,panel,side='bottom',pady=(0,12))
    clearbtn=btn(clearbar,'Forget all',forget_all)
    clearbtn.configure(fg='#f2a799')
    controls=frame(sidebar,panel,side='bottom',pady=10)
    btn(controls,'Forget',forget);btn(controls,'Rename',rename)
    nav=tree(sidebar,[('Tab',166),('Div',82)])
    line=frame(right,panel,fill='x',padx=12,pady=12)
    title=label(line,'',fg,13,'Segoe UI Semibold',side='left',padx=5)
    def review():
        k=state['active']
        if not k:return
        p=root/(k+'.png')
        if not p.exists():return
        im=cv.imread(str(p))
        tab=state['tabs'][k]
        for n,q,x,y,score,s in tab['rows']:
            x-=29;y-=tab.get('top',165)+9
            cv.rectangle(im,(x,y),(x+s,y+s),(170,223,125) if n in state['items'] else (60,120,255),2)
        win=tk.Toplevel(app);win.title('Scan review  •  Green priced  /  Orange unpriced')
        pic=Image.fromarray(im[:,:,::-1]);pic.thumbnail((780,app.winfo_screenheight()-110))
        win.pic=ImageTk.PhotoImage(pic);tk.Label(win,image=win.pic).pack()
    inspect=btn(line,'View scan',review)

    query=tk.StringVar()
    searchbox=tk.Entry(line,textvariable=query,width=19,bg='#0c1317',fg=fg,insertbackground=gold,highlightthickness=1,highlightbackground=linecolor,highlightcolor=gold,relief='flat',font=('Segoe UI',11))
    searchbox.pack(side='right',ipady=6,padx=6)
    label(line,'Search',dim,10,side='right',padx=3)
    info=label(right,'',dim,10,side='bottom',fill='x',padx=16,pady=10)
    columns=[('Item',260),('Qty',70),('Div each',105),('Total div',110),('Match',80)]
    rows=tree(right,columns)
    rows.tag_configure('skip',foreground=gold)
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
        if not nav.selection():return
        k=nav.selection()[0]
        if k not in state['tabs']:return
        state['active']=k;tab=state['tabs'][k];items=state['items']
        title.config(text=tab['name'][:23]+'    ·    '+de(value(tab['rows'],items))+' div')
        inspect.config(state='normal' if (root/(k+'.png')).exists() else 'disabled')
        rows.delete(*rows.get_children())
        for i,(n,w) in enumerate(columns):
            rows.heading(n if i else '#0',text=n+(('  ↓' if state['reverse'] else '  ↑') if n==state['sort'] else ''),command=lambda col=n:order(col))
        def sortkey(pair):
            n,q,x,y,score,s=pair[1];p=items.get(n,[0])[0]
            return {'Item':n.lower(),'Qty':q,'Div each':p,'Total div':p*q,'Match':score}[state['sort']]
        results=[(i,r) for i,r in enumerate(tab['rows']) if query.get().strip().casefold() in r[0].casefold()]
        for j,(i,r) in enumerate(sorted(results,key=sortkey,reverse=state['reverse'])):
            n,q,x,y,score,s=r
            price=items.get(n,[None])[0]
            tags=(['alt'] if j%2 else [])+([] if price else ['skip'])
            rows.insert('','end',iid=str(i),text='  '+n,image=item_icon(n),values=(de(q,0),compact(price) if price else '—',compact(price*q) if price else '—','Edited' if score<0 else f'{score:.0%}'),tags=tuple(tags))
        info.config(text=f"{len(results)} stacks    •    Scanned {stamp(tab['when'])}    •    Double-click to correct a stack")
        if results:empty.place_forget()
        else:
            emptytitle.config(text='No matching stacks' if query.get() else 'No stacks detected')
            emptybody.config(text='Try another search.' if query.get() else 'Clear the in-game search and reopen this tab.')
            empty.place(relx=.49,rely=.56,anchor='center')
    def render():
        tabs={k:t for k,t in state['tabs'].items() if usable(t['rows']) or any(r[4]<0 for r in t['rows'])}
        if state['active'] not in tabs:state['active']=None
        items=state['items']=state['scanner'].items if state['scanner'] else {}
        allrows=[r for t in tabs.values() for r in t['rows']]
        v=value(allrows,items);ex=items.get('Exalted Orb',[0])[0]
        priced=sum(r[0] in items for r in allrows)
        state.update(amount=de(v),exchange=f'≈  {de(v/ex,2)} Exalted Orbs' if ex else 'Exchange rate unavailable',stats=f"{len(tabs)} saved {'tab' if len(tabs)==1 else 'tabs'}     ·     {priced} priced stacks     ·     {len(allrows)-priced} unpriced")
        draw()
        market.config(text='poe.ninja    ·    '+(stamp(read(cache(state['league']))['when']) if items else 'Waiting for prices'))
        nav.delete(*nav.get_children());rows.delete(*rows.get_children())
        nav.images=[]
        for i,(k,t) in enumerate(tabs.items()):
            pic=Image.fromarray(decode(t['badge'])[:,:,::-1])
            pic.thumbnail((76,24),Image.Resampling.LANCZOS)
            nav.images.append(ImageTk.PhotoImage(pic))
            nav.insert('','end',iid=k,text='  '+t['name'],image=nav.images[-1],values=(de(value(t['rows'],items)),),tags=('alt',) if i%2 else ())
        clearbtn.configure(state='normal' if tabs else 'disabled')
        if tabs:
            nav.selection_set(state['active'] or next(iter(tabs)));select()
            nav.see(state['active'])
        else:
            inspect.config(state='disabled');title.config(text='Stash overview')
            info.config(text='Vault only values recognized stacks. Equipment is excluded.')
            emptytitle.config(text='Ready for your first scan')
            emptybody.config(text='Open a stash tab in Path of Exile 2 and clear the search.\nMove the cursor off the grid and wait two seconds.')
            empty.place(relx=.49,rely=.56,anchor='center')
    query.trace_add('write',lambda *_:select())
    nav.bind('<<TreeviewSelect>>',select)
    def edit(e):
        idx=rows.identify_row(e.y)
        if not idx:return
        tab=state['tabs'][state['active']];r=tab['rows'][int(idx)]
        n=simpledialog.askstring('Correct stack','Item name as listed on poe.ninja',initialvalue=r[0])
        if not n:return
        q=simpledialog.askinteger('Correct quantity','Quantity',initialvalue=r[1],minvalue=0)
        if q is None:return
        tab['rows'][int(idx)]=[n,q,r[2],r[3],-1,r[5]];persist();render()
    rows.bind('<Double-1>',edit)
    def poll():
        try:
            while not events.empty():
                kind,gen,data=events.get()
                if kind in ('version','progress','install','update_error'):
                    update_result(kind,data)
                    if kind=='install':return
                    continue
                if gen!=state['gen']:continue
                if kind=='location' and state['enabled']:
                    if data=='off':
                        session.suspend()
                        live.config(text='●   Waiting')
                    else:live.config(text='●   '+data)
                elif kind=='away':session.in_stash=False
                elif kind=='pack' and state['enabled'] and data[2]==state.get('run_id',0):
                    session.observe(data[0],state['items'],data[1])
                    populate()
                elif kind=='scan' and state['enabled']:
                    b,rr,im,y,page=data
                    k=record(state['tabs'],b,rr,page=page)
                    if k is None:continue
                    state['active']=k
                    state['tabs'][k]['top']=y
                    cv.imwrite(str(root/(k+'.png')),im)
                    persist();render()
                    status.config(text=f"Watching PoE 2   •   Updated {state['tabs'][k]['name']}   •   {len(rr)} detected stacks")
                elif kind=='prices':
                    state['scanner']=data
                    if recover_idols(state['tabs'],data):persist()
                    render();status.config(text='Exchange prices updated')
                elif kind=='error':status.config(text=data)
        except Exception as e:status.config(text=str(e))
        app.after(300,poll)
    switch('Stash')
    openleague();poll();tick()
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
