import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from shortcuts import dark_caption
from history import clock
from session import de, compact

class Insights:
    def __init__(self,parent,db,widgets,colors):
        self.parent,self.db=parent,db
        self.frame,self.label,self.btn,self.tree,self.icon=widgets
        self.bg,self.panel,self.fg,self.dim,self.gold,self.green=colors

    def window(self,title,width,height):
        w=tk.Toplevel(self.parent,bg=self.bg)
        w.transient(self.parent)
        w.title(title)
        x=max(0,self.parent.winfo_rootx()+(self.parent.winfo_width()-width)//2)
        y=max(0,self.parent.winfo_rooty()+(self.parent.winfo_height()-height)//2)
        w.geometry(f'{width}x{height}+{x}+{y}')
        w.minsize(width,height)
        w.bind('<Escape>',lambda e:w.destroy())
        self.label(w,title,self.gold,15,'Segoe UI Semibold',fill='x',padx=20,pady=(15,5))
        w.grab_set()
        w.after_idle(lambda:dark_caption(w) if w.winfo_exists() else None)
        return w

    def report(self,title,summary,note,columns):
        w=self.window(title,900,450)
        self.label(w,summary,self.fg,11,fill='x',padx=20,pady=(0,12))
        self.label(w,note,self.dim,10,side='bottom',fill='x',padx=20,pady=13)
        table=self.tree(self.frame(w,self.panel,fill='both',expand=True,padx=18),columns)
        return table

    def receipt(self,uid):
        data=self.db.receipt(uid)
        if not data:
            messagebox.showinfo('Last deposit','No confirmed deposits saved for this session.',parent=self.parent)
            return
        rows=data['items']
        stamp=datetime.fromtimestamp(data['time']).strftime('%d %b   %H:%M:%S')
        summary=f"{stamp}     •     {len(rows)} item types     •     {de(sum(v[4] for v in rows.values()),2)} div deposited"
        if data['partial']:summary+='     •     Partial scan'
        t=self.report('Last deposit',summary,
            'Counted includes earlier gains. Estimates cover the first map. Other includes starting items or unmatched transfers.',
            [('Item',230),('Qty',62),('Counted',85),('Estimated',95),('Withdrawn',100),('Other',70),('Value (div)',106)])
        for i,(name,(q,counted,estimated,drawn,v)) in enumerate(sorted(rows.items(),key=lambda x:-x[1][4])):
            values=[de(n,0) if n else '—' for n in (q,counted,estimated,drawn,q-counted-estimated-drawn)]
            t.insert('','end',text='  '+name,image=self.icon(name),values=(*values,compact(v)),tags=('alt',) if i%2 else ())

    def compare(self,league):
        rows=self.db.strategies(league)
        if not rows:
            messagebox.showinfo('Compare strategies','Track a map first. Select a map and click Set strategy to group runs.',parent=self.parent)
            return
        t=self.report('Compare strategies',f"{league}     •     {sum(r['maps'] for r in rows)} maps     •     Ranked by div/h",
            'Unlabelled runs are grouped by map name. Div/h uses total loot divided by total map time.',
            [('Strategy',225),('Maps',75),('Time',115),('Avg time',110),('Loot (div)',100),('Div/map',100),('Div/h',100)])
        for i,g in enumerate(rows):
            vals=(g['maps'],clock(g['seconds']),clock(g['seconds']/g['maps']),de(g['gross'],2),de(g['gross']/g['maps'],2),de(g['rate'],2))
            t.insert('','end',text='  '+g['name'],values=vals,tags=('alt',) if i%2 else ())

    def edit(self,row,league,refresh):
        w=self.window('Set strategy',480,280)
        self.label(w,row['name']+'    ·    '+datetime.fromtimestamp(row['started']).strftime('%d %b   %H:%M'),self.dim,11,fill='x',padx=20)
        self.label(w,'Strategy',self.fg,11,fill='x',padx=20,pady=(14,4))
        names=sorted({r['strategy'] for r in self.db.maps(league) if r['strategy']})
        strategy=ttk.Combobox(w,values=names)
        strategy.set(row['strategy'])
        strategy.pack(fill='x',padx=20)
        self.label(w,'Choose an existing name, type a new one or leave blank to reset.',self.dim,10,fill='x',padx=20,pady=9)
        def submit(*_):
            try:
                self.db.note(row['id'],row['mapkey'],strategy.get())
            except (ValueError,sqlite3.Error) as exc:
                messagebox.showerror('Could not save',str(exc),parent=w)
                return
            w.destroy()
            refresh()
        bar=self.frame(w,side='bottom',fill='x',padx=16,pady=12)
        self.btn(bar,'Save strategy',submit,True)
        self.btn(bar,'Cancel',w.destroy)
        w.bind('<Return>',submit)
        strategy.focus_set()
