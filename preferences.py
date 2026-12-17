import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from shortcuts import ACTIONS, dark_caption

def settings(parent,prefs,apply,colors,detected):
    bg,panel,fg,dim,gold=colors
    win=tk.Toplevel(parent,bg=bg)
    win.title('Vault settings')
    win.transient(parent)
    win.resizable(False,False)
    win.grab_set()
    win.geometry(f'+{max(0,min(parent.winfo_rootx()+70,parent.winfo_screenwidth()-625))}+{max(0,min(parent.winfo_rooty()+35,parent.winfo_screenheight()-620))}')
    def text(box,t,color=fg,font=('Segoe UI',11)):
        return tk.Label(box,text=t,bg=box['bg'],fg=color,font=font,anchor='w',justify='left')
    def button(box,t,command):
        return tk.Button(box,text=t,command=command,bg='#283940',fg=fg,activebackground='#45605b',activeforeground=fg,cursor='hand2',bd=0,padx=12,pady=7)
    def entry(box,v,width):
        return tk.Entry(box,textvariable=v,bg=bg,fg=fg,insertbackground=gold,width=width,relief='flat',highlightthickness=1,highlightbackground='#34444b',highlightcolor=gold)
    text(win,'Settings',gold,('Georgia',18)).pack(anchor='w',padx=20,pady=(15,10))
    notebook=ttk.Notebook(win,width=552,height=367)
    notebook.pack(padx=18,fill='both',expand=True)
    def page(name):
        box=tk.Frame(notebook,bg=panel,padx=16,pady=12)
        notebook.add(box,text=name)
        return box
    visual=page('Display')
    scan=page('Tracking')
    keys=page('Hotkeys')
    fields={}
    def slider(row,key,t,low,high,default,step):
        v=fields[key]=tk.IntVar(value=prefs.get(key,default))
        text(visual,t).grid(row=row,column=0,sticky='w',padx=5)
        tk.Scale(visual,variable=v,from_=low,to=high,resolution=step,orient='horizontal',length=280,highlightthickness=0,bg=panel,fg=gold,troughcolor=bg,activebackground=gold).grid(row=row,column=1,padx=10,pady=4)
    def check(box,row,key,t,default):
        v=fields[key]=tk.BooleanVar(value=prefs.get(key,default))
        tk.Checkbutton(box,text=t,variable=v,fg=fg,bg=panel,activeforeground=gold,activebackground=panel,selectcolor=bg).grid(row=row,column=0,columnspan=3,sticky='w',pady=4)
    slider(0,'zoom','Overlay size (%)',70,175,100,5)
    slider(1,'opacity','Opacity (%)',35,100,97,1)
    slider(2,'rowheight','Table row height',36,60,46,2)
    check(visual,3,'through','Click-through overlay',False)
    check(visual,4,'showmap','Show the active map on the overlay',True)
    check(visual,5,'compact','Use a compact banner',False)
    reset=tk.BooleanVar(value=False)
    button(visual,'Reset overlay position',lambda:(reset.set(True),note.config(text='Position will reset when you save.'))).grid(row=6,column=0,columnspan=2,sticky='w',pady=5)
    note=text(visual,'Turn off click-through here to move the overlay.',dim,('Segoe UI',10))
    note.grid(row=7,columnspan=2,sticky='w')
    check(scan,0,'maps','Automatically track maps from Client.txt',True)
    path=fields['logpath']=tk.StringVar(value=prefs.get('logpath','') or detected)
    def browse():
        p=filedialog.askopenfilename(parent=win,title='Choose the PoE 2 client log',filetypes=[('Client log','*.txt')])
        if p:path.set(p)
    entry(scan,path,44).grid(row=1,column=0,ipady=6,padx=4,pady=6)
    button(scan,'Browse',browse).grid(row=1,column=1)
    text(scan,'Open your inventory before mapping to establish a loot baseline.\nReturn portals into the same map are grouped.',dim,('Segoe UI',10)).grid(row=2,columnspan=2,sticky='w',pady=9)
    check(scan,3,'auto_scale','Detect game resolution and interface scale automatically',True)
    check(scan,4,'strict','Exclude all gains while the stash is open',False)
    text(scan,'Strict mode helps avoid withdrawals. Scan your bag before\nopening the stash or the last pickups can be missed.',dim,('Segoe UI',10)).grid(row=5,columnspan=2,sticky='w',pady=5)
    check(scan,6,'basic_only','Limit inventory to basic currency and omens',False)
    check(scan,7,'recover','Estimate first-map loot from deposits if no earlier bag scan',True)
    text(keys,'Optional global shortcuts',gold,('Segoe UI Semibold',12)).grid(row=0,columnspan=2,sticky='w')
    text(keys,'Leave blank to disable. Use Ctrl, Shift or Alt with a letter, digit\nor F-key. Function keys also work alone.',dim,('Segoe UI',10)).grid(row=1,columnspan=2,sticky='w',pady=8)
    bindings={}
    for idx,(key,name) in enumerate(ACTIONS.items(),2):
        text(keys,name).grid(row=idx,column=0,sticky='w',padx=(0,22))
        v=bindings[key]=tk.StringVar(value=prefs.get('hotkeys',{}).get(key,''))
        entry(keys,v,22).grid(row=idx,column=1,ipady=5,pady=5)
    button(keys,'Clear shortcuts',lambda:[v.set('') for v in bindings.values()]).grid(row=8,column=0,sticky='w',pady=6)
    bar=tk.Frame(win,bg=bg)
    bar.pack(fill='x',padx=18,pady=14)
    def submit():
        options={k:v.get() for k,v in fields.items()}
        options['hotkeys']={k:v.get().strip() for k,v in bindings.items() if v.get().strip()}
        if reset.get():options.update(x=22,y=140)
        try:apply(options)
        except (ValueError,OSError) as exc:
            messagebox.showerror('Settings not saved',str(exc),parent=win)
            return
        win.destroy()
    button(bar,'Save settings',submit).pack(side='right')
    button(bar,'Cancel',win.destroy).pack(side='right',padx=10)
    win.bind('<Escape>',lambda e:win.destroy())
    dark_caption(win)
    return win
