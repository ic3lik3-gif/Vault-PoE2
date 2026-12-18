"""Local league snapshots. Never include the inventory or reconstruct past prices."""
import json
import time
from datetime import datetime
import tkinter as tk
from tkinter import ttk
from session import de, compact

DAY=86400
LIQUID=('Divine Orb','Exalted Orb','Chaos Orb')

def stale_tabs(tabs,now):
    return {k for k,t in tabs.items() if now-t['when']>=DAY}

def balances(rows,items):
    units=dict.fromkeys(LIQUID,0)
    for n,q,*_ in rows:
        if n in units:units[n]+=q
    return units,sum(q*items.get(n,[0])[0] for n,q in units.items())

def delta_text(change):
    if change is None:return '—'
    if abs(change)<1e-10:return '0,00%'
    sign='↑ ' if change>0 else '↓ '
    return sign+('<0,01' if abs(change)<.01 else de(abs(change),2))+'%'

def stamp(t):
    return datetime.fromtimestamp(t).strftime('%d %b %Y  %H:%M:%S')

class Wealth:
    def __init__(self,db):
        self.db=db
        with db:
            db.execute('''CREATE TABLE IF NOT EXISTS wealth (
                league TEXT, at REAL, total REAL, liquid REAL, tabs INTEGER,
                stale INTEGER, unpriced INTEGER, PRIMARY KEY(league,at))''')
            db.execute('''CREATE TABLE IF NOT EXISTS quotes (
                league TEXT, at REAL, prices TEXT, PRIMARY KEY(league,at))''')

    def quotes(self,league,at,items):
        if not at or not items:return None,{}
        prices={k:v[0] for k,v in items.items() if v[0]>0}
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO quotes VALUES (?,?,?)',(league,at,json.dumps(prices)))
            # Keep one sample just before the day boundary and all newer samples.
            self.db.execute('''DELETE FROM quotes WHERE league=? AND at<(
                SELECT MAX(at) FROM quotes WHERE league=? AND at<=?)''',(league,league,at-DAY))
        row=self.db.execute('''SELECT at,prices FROM quotes WHERE league=? AND at<?
            ORDER BY ABS(at-?) LIMIT 1''',(league,at,at-DAY)).fetchone()
        if not row:return None,{}
        old=json.loads(row[1])
        return row[0],{n:(v/old[n]-1)*100 for n,v in prices.items() if old.get(n,0)>0}

    def record(self,league,at,total,liquid,tabs,stale,unpriced):
        prev=self.db.execute('SELECT at,total,liquid,tabs,stale,unpriced FROM wealth WHERE league=? ORDER BY at DESC LIMIT 1',(league,)).fetchone()
        if not prev and not tabs:return
        data=(round(total,10),round(liquid,10),tabs,stale,unpriced)
        if prev and tuple(prev[1:])==data and at-prev[0]<3600:return
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO wealth VALUES (?,?,?,?,?,?,?)',(league,at,*data))

    def samples(self,league,since=0):
        return self.db.execute('SELECT * FROM wealth WHERE league=? AND at>=? ORDER BY at',(league,since)).fetchall()

def stale_count(n):
    return f"{n} stale tab" if n==1 else f"{n} stale tabs"

def open_wealth(ui,store,state):
    league=state['league']
    w=ui.window('Net worth history',920,610)
    head=ui.frame(w,fill='x',padx=20,pady=(0,8))
    period=tk.StringVar(value='7 days')
    ranges={'24 hours':1,'7 days':7,'30 days':30,'All time':0}
    combo=ttk.Combobox(head,values=list(ranges),textvariable=period,state='readonly',width=13)
    combo.pack(side='right')
    summary=ui.label(head,'',ui.fg,11,'Segoe UI Semibold',side='left')
    graph=tk.Canvas(w,bg=ui.panel,height=190,highlightthickness=0,cursor='crosshair')
    graph.pack(fill='both',expand=True,padx=20)
    detail=ui.label(w,'',ui.dim,10,fill='x',padx=20,pady=8)
    foot=ui.frame(w,side='bottom',fill='x',padx=20,pady=(8,12))
    liquid=ui.label(foot,'',ui.green,10,fill='x')
    note=ui.label(foot,'',ui.dim,10,fill='x',pady=(4,0))
    table=ui.tree(ui.frame(w,ui.panel,fill='both',expand=True,padx=20),
        [('Recorded',195),('Worth (div)',120),('Change',115),('Liquid div',112),('Tabs',80),('Stale',84),('Unpriced',102)])
    data=[]
    coords=[]
    def focus(i):
        graph.delete('marker')
        if not coords or i>=len(coords):return
        r=data[i]
        x,y=coords[i]
        graph.create_line(x,25,x,graph.winfo_height()-28,fill=ui.gold,dash=(3,3),tags='marker')
        graph.create_oval(x-4,y-4,x+4,y+4,fill=ui.gold,outline='',tags='marker')
        detail.configure(text=f"{stamp(r['at'])}     ·     Worth  {compact(r['total'])} div     ·     Liquid  {compact(r['liquid'])} div     ·     {stale_count(r['stale'])}")
    def selected(*_):
        ids=table.selection()
        if data:focus(int(ids[0]) if ids else len(data)-1)
    def nearest(e):
        return min(range(len(coords)),key=lambda i:abs(coords[i][0]-e.x))
    def click(e):
        if coords:
            key=str(nearest(e))
            table.selection_set(key)
            table.see(key)
    def draw(*_):
        graph.delete('all')
        coords.clear()
        width,height=graph.winfo_width(),graph.winfo_height()
        if width<100:return
        if not data:
            graph.create_text(width/2,height/2,text='Scan a stash tab to begin recording net worth.',fill=ui.dim)
            return
        left,right,base=82,width-35,height-28
        peak=max(.01,max(r['total'] for r in data))
        start,end=data[0]['at'],data[-1]['at']
        def x(t):return left+(right-left)*(t-start)/(end-start) if end>start else (left+right)/2
        def y(v):return base-(base-31)*v/peak
        for i in range(5):
            n=peak*i/4
            graph.create_line(left,y(n),right,y(n),fill='#2c3c42',dash=(3,4))
            graph.create_text(left-9,y(n),text=de(n,2),fill=ui.dim,anchor='e')
        for key,color in [('total',ui.gold),('liquid',ui.green)]:
            points=[]
            for r in data:
                a,b=x(r['at']),y(r[key])
                if points:points.extend((a,points[-1]))
                points.extend((a,b))
                if key=='total':coords.append((a,b))
            if len(points)>2:graph.create_line(*points,fill=color,width=2)
            graph.create_oval(a-3,b-3,a+3,b+3,fill=color,outline='')
        for pos,color,text in [(84,ui.gold,'Net worth'),(197,ui.green,'Liquid')]:
            graph.create_line(pos,10,pos+18,10,fill=color,width=2)
            graph.create_text(pos+24,10,text=text,fill=color,anchor='w',font=('Segoe UI Semibold',9))
        if len(data)==1:
            graph.create_text(width/2,base+14,text='First snapshot saved. The graph grows as your stash or prices change.',fill=ui.dim)
        else:
            for i in range(5):
                t=start+(end-start)*i/4
                fmt='%H:%M:%S' if end-start<300 else '%d %b %H:%M' if end-start<DAY*3 else '%d %b'
                graph.create_text(x(t),base+14,text=datetime.fromtimestamp(t).strftime(fmt),fill=ui.dim,anchor='e' if i==4 else 'w' if not i else 'center',font=('Segoe UI',9))
        selected()
    def load(*_):
        days=ranges[period.get()]
        data[:]=store.samples(league,time.time()-days*DAY if days else 0)
        table.delete(*table.get_children())
        detail.config(text='')
        if data:
            r=data[-1]
            change=r['total']-data[0]['total']
            delta=('+' if change>0 else '')+de(change,2)+' div' if len(data)>1 else 'First snapshot'
            summary.config(text=f"{league}    ·    {de(r['total'],2)} div    ·    {delta}    ·    {stale_count(r['stale'])}")
        else:summary.config(text=league+'    ·    No snapshots in this range')
        for i in reversed(range(len(data))):
            r=data[i]
            diff=r['total']-data[i-1]['total'] if i else 0
            values=(de(r['total'],2),('+' if diff>0 else '')+de(diff,3) if i else '—',de(r['liquid'],2),r['tabs'],r['stale'],r['unpriced'])
            table.insert('','end',iid=str(i),text='  '+stamp(r['at']),values=values,tags=('alt',) if i%2 else ())
        liquid.config(text='Liquid now   ·   '+'    +    '.join(de(q,0)+' × '+n for n,q in state['units'].items())+'    =    '+de(state['liquid'],2)+' div')
        ref=state.get('reference')
        note.config(text='Stash only. Stale snapshots stay included.   '+('Unit prices compared with '+stamp(ref)+'.' if ref else 'Price changes appear after the next refresh.'))
        draw()
    graph.bind('<Configure>',draw)
    graph.bind('<Motion>',lambda e:focus(nearest(e)) if coords else None)
    graph.bind('<Button-1>',click)
    graph.bind('<Leave>',selected)
    table.bind('<<TreeviewSelect>>',selected)
    combo.bind('<<ComboboxSelected>>',load)
    last=[(state['divines'],state['liquid'],state.get('price_time'),len(state['stale']),state['summary_count'])]
    def refresh():
        token=(state['divines'],state['liquid'],state.get('price_time'),len(state['stale']),state['summary_count'])
        if token!=last[0]:
            last[0]=token
            load()
        w.after(2000,refresh)
    load()
    w.after(2000,refresh)
    return w
