"""Session earnings in active time, using the last observed balance at each boundary."""
from bisect import bisect_right
from datetime import datetime
import math
import tkinter as tk
from tkinter import ttk
from history import clock
from session import de
from shortcuts import dark_caption

STEPS={'Hourly':3600,'30 minutes':1800,'15 minutes':900,'5 minutes':300,'Every change':0}

def amount(v):
    text=de(v,9).rstrip('0')
    return text+'0'*max(0,2-len(text.split(',')[1]))

def precise(t):
    cs=round(t*100)
    return clock(cs//100)+(f',{cs%100:02d}' if cs%100 else '')

class Series:
    def __init__(self,curve,seconds):
        self.points=list(curve) or [(0,0)]
        self.times=[p[0] for p in self.points]
        self.end=max(seconds,self.times[-1])
        self.total=self.points[-1][1]

    def at(self,t):
        i=bisect_right(self.times,t)-1
        return self.points[i][1] if i>=0 else 0

    def intervals(self,step):
        # A gain at exactly one hour belongs to the hour ending there.
        start=balance=0
        if not step:
            for t,value in self.points:
                if value!=balance:
                    yield start,t,balance,value
                    start,balance=t,value
            return
        for i in range(max(1,math.ceil(self.end/step))):
            end=min((i+1)*step,self.end)
            value=self.at(end)
            yield start,end,balance,value
            start,balance=end,value

class Timeline:
    def __init__(self,parent,db,session,uid,widgets,colors):
        frame,label,btn,tree=widgets
        self.bg,self.panel,self.fg,self.dim,self.gold,self.green=colors
        self.db,self.session,self.uid=db,session,uid
        self.series=None
        self.mark=self.drag=self.cursor=None
        self.token=None
        w=self.window=tk.Toplevel(parent,bg=self.bg)
        w.title('Vault  ·  Earnings')
        w.geometry(f"960x{min(720,w.winfo_screenheight()-90)}")
        w.minsize(800,540)
        w.bind('<Escape>',lambda e:w.destroy())
        top=frame(w,fill='x',padx=20,pady=(15,5))
        self.title=label(top,'',self.fg,15,'Segoe UI Semibold',side='left')
        self.period=tk.StringVar(value='Hourly')
        self.combo=ttk.Combobox(top,textvariable=self.period,values=list(STEPS),state='readonly',width=15)
        self.combo.pack(side='right')
        self.combo.bind('<<ComboboxSelected>>',self.change_period)
        label(top,'Breakdown',self.dim,10,side='right',padx=12)
        self.summary=label(w,'',self.gold,11,'Segoe UI Semibold',fill='x',padx=20,pady=(0,12))
        panel=frame(w,self.panel,fill='both',expand=True,padx=20)
        self.readout=label(panel,'',self.fg,11,'Segoe UI Semibold',fill='x',padx=15,pady=(10,0))
        c=self.chart=tk.Canvas(panel,bg=self.panel,height=165,highlightthickness=0,cursor='crosshair')
        c.pack(fill='both',expand=True,padx=8,pady=(0,6))
        c.bind('<Configure>',self.plot)
        c.bind('<Motion>',self.hover)
        c.bind('<Leave>',lambda _:self.inspect())
        c.bind('<ButtonPress-1>',self.press)
        c.bind('<B1-Motion>',self.move)
        c.bind('<ButtonRelease-1>',self.release)
        c.bind('<Button-3>',self.clear)
        line=frame(w,fill='x',padx=18,pady=6)
        btn(line,'Reset selection',self.clear)
        label(line,'Drag to measure a range or select a row below. Times exclude pauses.',self.dim,10,side='left',padx=4)
        listing=frame(w,self.panel,fill='both',expand=True,padx=20,pady=(0,16))
        self.table=tree(listing,[('Elapsed time',210),('Start div',125),('Gained div',135),('Total div',135),('Div/h',115)])
        self.table.bind('<<TreeviewSelect>>',self.pick)
        dark_caption(w)
        self.refresh()

    def refresh(self):
        live=self.uid==self.session.uid
        token=(self.db.revision,live)
        changed=token!=self.token
        if changed:
            row=self.db.db.execute('SELECT * FROM runs WHERE id=?',(self.uid,)).fetchone()
            if not row:
                self.window.destroy()
                return
            self.token=token
            self.curve=self.db.detail(self.uid)[1]
            self.seconds=row['seconds']
            stamp=datetime.fromtimestamp(row['started']).strftime('%d %b %Y   %H:%M')
            self.title.config(text=(row['label'] or 'Session earnings')[:28]+'    ·    '+stamp)
            self.league=row['league']
        elif not live or self.session.started is None:
            self.window.after(1000,self.refresh)
            return
        self.series=Series(self.curve,self.session.seconds() if live else self.seconds)
        s=self.series
        self.summary.config(text=f'{amount(s.total)} div     ·     {clock(s.end)} active     ·     {de(s.total*3600/max(s.end,1),2)} div/h     ·     {self.league}')
        if changed or STEPS[self.period.get()]:self.fill()
        self.plot()
        self.window.after(1000,self.refresh)

    def change_period(self,*_):
        self.clear()
        self.fill()
        self.plot()

    def fill(self):
        step=STEPS[self.period.get()]
        self.data=list(self.series.intervals(step))
        t=self.table
        t.heading('#0',text='Change at' if not step else 'Elapsed time')
        t.heading('Div/h',text='Avg div/h' if not step else 'Div/h')
        for i,(a,b,v0,v1) in enumerate(self.data):
            name=precise(b) if not step else clock(a)+'  –  '+clock(b)
            if step and b-a<step:name+='  • partial'
            speed=(v1/b if b else 0) if not step else (v1-v0)/(b-a) if b>a else 0
            values=(amount(v0),amount(v1-v0),amount(v1),de(speed*3600,2))
            if t.exists(str(i)):t.item(str(i),text='  '+name,values=values)
            else:t.insert('','end',iid=str(i),text='  '+name,values=values,tags=('alt',) if i%2 else ())
        for iid in t.get_children()[len(self.data):]:t.delete(iid)
        if t.selection():self.pick()


    def pick(self,*_):
        selected=self.table.selection()
        if selected and int(selected[0])<len(self.data):
            self.mark=self.data[int(selected[0])]
            self.inspect()

    def clear(self,*_):
        self.table.selection_remove(*self.table.selection())
        self.mark=self.drag=self.cursor=None
        self.inspect()

    def plot(self,*_):
        c=self.chart
        if not self.series or c.winfo_width()<100:return
        c.delete('all')
        self.right=c.winfo_width()-36
        self.base=c.winfo_height()-30
        s=self.series
        top=s.total or 1
        self.x=lambda t:80+(self.right-80)*t/max(.01,s.end)
        self.y=lambda value:self.base-(self.base-16)*value/top
        def text(x,y,value,anchor='center'):
            c.create_text(x,y,text=value,fill=self.dim,anchor=anchor,font=('Segoe UI',9))
        for i in range(5):
            v=top*i/4
            y=self.y(v)
            c.create_line(80,y,self.right,y,fill='#293b40',dash=(3,4))
            text(70,y,de(v,3 if top<1 else 2),'e')
        step=next((x for x in (1,5,10,15,30,60,120,300,600,900,1800,3600,7200,14400,28800,43200) if s.end<=x*8),max(1,math.ceil(s.end/6)))
        for t in range(0,math.ceil(s.end),step):
            if self.right-self.x(t)<71:continue
            x=self.x(t)
            c.create_line(x,16,x,self.base,fill='#233138')
            text(x,self.base+15,clock(t))
        text(self.right,self.base+15,clock(s.end))
        points=[80,self.base]
        for t,v in s.points:
            x=self.x(t)
            points.extend([x,points[-1],x,self.y(v)])
        points.extend([self.right,points[-1]])
        c.create_polygon(*points,self.right,self.base,fill='#183732',outline='')
        self.path=points
        c.create_line(*points,fill=self.green,width=2)
        c.create_oval(self.right-4,points[-1]-4,self.right+4,points[-1]+4,fill=self.green,outline='')
        self.inspect(self.cursor)

    def time(self,event):
        return max(0,min(1,(event.x-80)/(self.right-80)))*self.series.end

    def press(self,event):
        self.clear()
        self.drag=self.time(event)
        self.move(event)

    def move(self,event):
        if self.drag is None:return
        a,b=sorted((self.drag,self.time(event)))
        self.mark=(a,b,self.series.at(a) if a else 0,self.series.at(b))
        self.inspect()

    def release(self,event):
        if self.drag is None:return
        self.move(event)
        self.drag=None
        a,b,_,_=self.mark
        if self.x(b)-self.x(a)<4:
            t=self.time(event)
            self.mark=(t,t,self.series.at(t),self.series.at(t))
            self.inspect()

    def hover(self,event):
        if self.drag is None and not self.mark:self.inspect(self.time(event))

    def inspect(self,t=None):
        self.cursor=t
        if not self.series or not hasattr(self,'right'):return
        c=self.chart
        c.delete('pointer')
        if self.mark:
            a,b,v0,v1=self.mark
        elif t is not None:
            a=b=t
            v0=v1=self.series.at(t)
        else:
            self.readout.config(text='Cumulative loot   /   Divine Orbs' if self.data else 'No recorded gains yet',fg=self.dim)
            return
        x=self.x(b)
        y=self.y(v1)
        if a!=b or v0!=v1:
            left=self.x(a)
            band=c.create_rectangle(left,16,x,self.base,fill='#273138',outline='',tags='pointer')
            c.tag_lower(band)
            section=[left,self.y(v0)]
            for xx,yy in zip(self.path[::2],self.path[1::2]):
                if left<xx<x:section.extend((xx,yy))
            section.extend((x,section[-1],x,y))
            c.create_polygon(*section,x,self.base,left,self.base,fill='#255047',outline='',tags='pointer')
            c.create_line(*section,fill=self.green,width=2,tags='pointer')
            c.create_line(left,16,left,self.base,fill=self.gold,tags='pointer')
            msg=f'{precise(a)} – {precise(b)}     ·     +{amount(v1-v0)} div     ·     Total {amount(v1)} div'
            if b>a:msg+=f'     ·     {de((v1-v0)*3600/(b-a),2)} div/h'
        else:
            msg=f'{precise(b)}     ·     {amount(v1)} div total'
        c.create_line(x,12,x,self.base,fill=self.gold,tags='pointer')
        c.create_oval(x-4,y-4,x+4,y+4,fill=self.gold,outline=self.bg,tags='pointer')
        self.readout.config(text=msg,fg=self.gold)
