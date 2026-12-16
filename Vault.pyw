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
    if '--self-test' in sys.argv:
        window=tk.Tk()
        window.withdraw()
        assert len(glyphs)==10 and len(selectors)==3 and len(fixed)==3
        assert match(layout['title'],layout['title'])>.99
        with mss.MSS() as cam: assert cam.monitors
        window.destroy()
        return
    mutex=c.windll.kernel32.CreateMutexW(None,False,'Local\\VaultPoE2Scanner')
    if c.windll.kernel32.GetLastError()==183:
        c.windll.user32.MessageBoxW(0,'Vault is already running. Check the taskbar.','Vault',0)
        return
    app=tk.Tk()
    app.title('Vault   •   Path of Exile 2   •   Sub-tabs')
    app.geometry('1080x745')
    app.minsize(975,650)
    bg='#10161d';panel='#1b2633';gold='#efc58a';fg='#edf4f6';dim='#a1b6c8';green='#87dfc6'
    app.configure(bg=bg)
    app.option_add('*Font','{Segoe UI} 11')
    def frame(parent,color=bg,**kw):
        w=tk.Frame(parent,bg=color);w.pack(**kw);return w
    def label(parent,text,color=fg,size=11,**kw):
        w=tk.Label(parent,bg=parent['bg'],fg=color,text=text,font=('Segoe UI',size),anchor='w')
        w.pack(**kw);return w
    def btn(parent,text,cmd):
        w=tk.Button(parent,bg='#304258',fg=fg,activebackground='#405975',activeforeground='white',text=text,command=cmd,relief='flat',bd=0,padx=12,pady=6,cursor='hand2')
        w.pack(side='right',padx=4);return w
    events=queue.Queue()
    state=dict(enabled=True,scanner=None,active=None,gen=0,busy=False)
    league=tk.StringVar(value=(root/'league.txt').read_text() if (root/'league.txt').exists() else default)
    def watch():
        prev=done=None
        with mss.MSS() as cam:
            while True:
                time.sleep(.55)
                try:
                    gen=state['gen']
                    sc=state['scanner']
                    im=capture(cam) if state['enabled'] and sc else None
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
                    if done==sig:continue
                    rows=sc.scan(im,y)
                    events.put(('scan',gen,(b,rows,part.copy(),y,page)))
                    done=sig
                except Exception as e:
                    events.put(('error',state['gen'],str(e)));time.sleep(3)
    head=frame(app,fill='x',padx=22,pady=16)
    label(head,'VAULT',gold,21,side='left')
    label(head,'   /   PoE 2',dim,13,side='left')
    def pause():
        state['enabled']=not state['enabled']
        toggle.config(text='Pause' if state['enabled'] else 'Resume')
        status.config(text='Watching PoE 2' if state['enabled'] else 'Capture paused')
    toggle=btn(head,'Pause',pause)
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
    btn(head,'Refresh prices',refresh)
    def openleague():
        name=league.get().strip()
        if not name or state['busy']:return
        state.update(gen=state['gen']+1,scanner=None,league=name,active=None,tabs=read(cache(name).with_suffix('.stash')))
        if upgrade(state['tabs']):persist()
        (root/'league.txt').write_text(name)
        data=read(cache(name))
        if data:state['scanner']=Scanner(data['items'])
        render()
        status.config(text='Watching PoE 2  •  '+name)
        if time.time()-data.get('when',0)>1800:refresh()
    btn(head,'Open',openleague)
    ttk.Combobox(head,textvariable=league,values=[default,'Standard'],width=26).pack(side='right',padx=6)
    stats=frame(app,panel,fill='x',padx=22)
    total=label(stats,'',gold,21,side='left',padx=16,pady=14)
    summary=label(stats,'',fg,11,side='left',padx=15)
    market=label(stats,'',dim,10,side='right',padx=18)
    status=label(app,'Watching PoE 2',green,11,fill='x',padx=22,pady=9)
    footer=frame(app,fill='x',side='bottom',padx=22,pady=14)
    label(footer,'Hold a tab open for 2 seconds. Keep the cursor outside the grid and search clear. Only recognized stacks count.',dim,10,fill='x')
    label(footer,'Estimates exclude gear and unsupported items. Double-click a stack to correct it until the next scan.',dim,10,fill='x')
    body=frame(app,fill='both',expand=True,padx=22)
    sidebar=frame(body,panel,side='left',fill='y')
    right=frame(body,side='right',fill='both',expand=True,padx=(14,0))
    st=ttk.Style();st.theme_use('clam')
    st.configure('Treeview',background=panel,fieldbackground=panel,foreground=fg,rowheight=35,borderwidth=0,font=('Segoe UI',11))
    st.configure('Treeview.Heading',background='#29394b',foreground=dim,padding=6,relief='flat')
    st.map('Treeview',background=[('selected','#265555')])
    st.map('Treeview.Heading',background=[('active','#334459')])
    def tree(parent,cols):
        t=ttk.Treeview(parent,columns=[n for n,w in cols],show='headings',selectmode='browse')
        for n,w in cols:t.heading(n,text=n,anchor='w');t.column(n,width=w,anchor='w')
        bar=ttk.Scrollbar(parent,orient='vertical',command=t.yview)
        t.configure(yscrollcommand=bar.set);bar.pack(side='right',fill='y');t.pack(fill='both',expand=True)
        return t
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
    clearbar=frame(sidebar,panel,side='bottom',pady=(0,8))
    clearbtn=btn(clearbar,'Forget all',forget_all)
    clearbtn.configure(fg='#ffb7a4')
    controls=frame(sidebar,panel,side='bottom',pady=8)
    btn(controls,'Forget',forget);btn(controls,'Rename',rename)
    nav=tree(sidebar,[('Tabs',135),('Div',85)])
    line=frame(right,fill='x',pady=(0,8))
    badge=label(line,'',side='left')
    title=label(line,'',fg,11,side='left',padx=8)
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
    rows=tree(right,[('Item',270),('Qty',75),('Div each',105),('Total div',105),('Match',85)])
    rows.tag_configure('skip',foreground=gold)
    def select(*_):
        if not nav.selection():return
        k=nav.selection()[0]
        if k not in state['tabs']:return
        state['active']=k;tab=state['tabs'][k];items=state['items']
        badge.image=ImageTk.PhotoImage(Image.fromarray(decode(tab['badge'])[:,:,::-1]));badge.config(image=badge.image)
        title.config(text=tab['name']+'   •   '+stamp(tab['when'])+'   •   '+str(len(tab['rows']))+' stacks')
        inspect.config(state='normal' if (root/(k+'.png')).exists() else 'disabled')
        rows.delete(*rows.get_children())
        for i,r in sorted(enumerate(tab['rows']),key=lambda z:-value([z[1]],items)):
            n,q,x,y,score,s=r
            price=items.get(n,[None])[0]
            rows.insert('','end',iid=str(i),values=(n,q,f'{price:.6g}' if price else '—',f'{price*q:.5g}' if price else '—','Edited' if score<0 else f'{score:.0%}'),tags=() if price else ('skip',))
    def render():
        tabs=state['tabs'];items=state['items']=state['scanner'].items if state['scanner'] else {}
        allrows=[r for t in tabs.values() for r in t['rows']]
        v=value(allrows,items);ex=items.get('Exalted Orb',[0])[0]
        total.config(text=f'{v:,.3f} div')
        summary.config(text=(f'≈ {v/ex:,.1f} ex    •    ' if ex else '')+f'{len(tabs)} tabs    •    {sum(r[0] in items for r in allrows)} priced stacks')
        market.config(text=state['league']+'\npoe.ninja   '+(stamp(read(cache(state['league']))['when']) if items else 'offline'))
        nav.delete(*nav.get_children());rows.delete(*rows.get_children());badge.config(image='');title.config(text='Waiting for a tab')
        for k,t in tabs.items():nav.insert('','end',iid=k,values=(t['name'],f"{value(t['rows'],items):.3f}"))
        clearbtn.configure(state='normal' if tabs else 'disabled')
        if not tabs:inspect.config(state='disabled')
        if tabs:nav.selection_set(state['active'] or next(iter(tabs)));select()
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
                if gen!=state['gen']:continue
                if kind=='scan' and state['enabled']:
                    b,rr,im,y,page=data
                    k=record(state['tabs'],b,rr,page=page)
                    if k is None:continue
                    state['active']=k
                    state['tabs'][k]['top']=y
                    cv.imwrite(str(root/(k+'.png')),im)
                    persist();render()
                    status.config(text=f"Watching PoE 2   •   Updated {state['tabs'][k]['name']}   •   {len(rr)} detected stacks")
                elif kind=='prices':
                    state['scanner']=data;render();status.config(text='Exchange prices updated')
                elif kind=='error':status.config(text=data)
        except Exception as e:status.config(text=str(e))
        app.after(300,poll)
    openleague();poll()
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
