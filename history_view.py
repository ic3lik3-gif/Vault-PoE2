"""History view with league summaries and a cumulative loot graph."""
import tkinter as tk
from tkinter import messagebox, simpledialog, filedialog
from datetime import datetime
import sqlite3
from history import clock, rate
from session import de, compact

class HistoryView:
    def __init__(self,parent,db,session,state,widgets,palette,clear_all,receipt,compare,open_chart):
        self.db,self.session,self.state=db,session,state
        frame,label,btn,tree,self.icon=widgets
        bg,panel,fg,dim,gold,green=palette
        self.dim,self.gold,self.green=dim,gold,green
        self.key=None
        self.league=None
        self.rows={}
        self.curve=[]
        self.loaded=None
        self.revision=None
        self.ids=()
        self.page=parent
        top=frame(parent,bg,fill='x',pady=(0,10))
        self.overview=label(top,'',fg,11,'Segoe UI Semibold',side='left',padx=4)
        self.clear_button=btn(top,'Clear all history',clear_all)
        self.clear_button.configure(fg='#ffae9d')
        self.export_button=btn(top,'Export CSV',self.export)
        self.compare=btn(top,'Compare',compare)
        left=frame(parent,panel,side='left',fill='y')
        right=frame(parent,panel,side='right',fill='both',expand=True,padx=(12,0))
        action=frame(left,panel,side='bottom',pady=8)
        self.receipt=btn(action,'Last deposit',lambda:receipt(self.key))
        self.delete=btn(action,'Delete',self.remove)
        self.label=btn(action,'Rename',self.rename)
        for control in (self.receipt,self.label,self.delete):control.config(padx=8)
        self.list=tree(left,[('Session',164),('Time',85),('Div/h',82)])
        self.list.tag_configure('live',foreground=green)
        self.list.bind('<<TreeviewSelect>>',self.select)
        self.list.bind('<Double-1>',lambda e:self.rename() if self.list.identify_row(e.y) else None)
        top=frame(right,panel,fill='x',padx=16,pady=(10,3))
        self.value=label(top,'',green,12,'Segoe UI Semibold',side='right')
        self.name=label(top,'',gold,14,'Georgia',side='left')
        self.date=label(right,'',dim,10,fill='x',padx=16,pady=(0,5))
        self.chart=tk.Canvas(right,bg=panel,height=128,highlightthickness=0)
        self.chart.pack(fill='x',padx=14,pady=(0,6))
        self.chart.configure(cursor='hand2')
        self.chart.bind('<Button-1>',lambda e:open_chart(self.key) if self.key else None)
        self.chart.bind('<Configure>',self.plot)
        self.chart.bind('<Motion>',self.hover)
        self.chart.bind('<Leave>',lambda _:self.chart.delete('hover'))
        self.table=tree(right,[('Loot breakdown',210),('Qty',70),('Div',92),('Share',78)])
        self.blank=tk.Label(parent,bg=panel,fg=gold,font=('Georgia',15),justify='center',pady=20)
        self.table_empty=tk.Label(self.table,bg=panel,fg=dim,font=('Segoe UI',11),text='No priced gains in this run')
        parent.bind('<Configure>',self.resize)

    def resize(self,event):
        if event.widget!=self.page:return
        h=max(78,min(180,int(event.height*.29)))
        if int(self.chart['height'])!=h:self.chart.config(height=h)

    def refresh(self,force=False):
        league=self.state['league']
        token=(league,self.db.revision,self.session.uid,self.state['enabled'],self.state.get('finished'))
        if self.league!=league:
            self.league=league
            self.key=None
            self.loaded=None
        if not force and token==self.revision:return
        self.revision=token
        data=self.db.list(league)
        self.rows={r['id']:r for r in data}
        seconds=sum(r['seconds'] for r in data)
        gross=sum(r['total'] for r in data)
        self.overview.config(text=f"{len(data)} {'session' if len(data)==1 else 'sessions'}     /     {clock(seconds)} played     /     {de(gross,2)} div     /     {de(rate(gross,seconds),2)} div/h overall")
        self.clear_button.config(state='normal' if self.db.count() or self.session.first_seen else 'disabled')
        self.export_button.config(state='normal' if data else 'disabled')
        if self.key not in self.rows:self.key=next(iter(self.rows),None)
        ids=tuple(self.rows)
        if ids!=self.ids:
            for i in self.ids:
                if i not in self.rows:self.list.delete(i)
            self.ids=ids
        for idx,r in enumerate(data):
            k=r['id']
            active=k==self.session.uid
            label=r['label'] or datetime.fromtimestamp(r['started']).strftime('%d %b   %H:%M')
            opts=dict(text=('  ●  ' if active else '  ')+label[:19],values=(clock(r['seconds']),de(rate(r['total'],r['seconds']),2)),tags=('live',) if active else ('alt',) if idx%2 else ())
            if self.list.exists(k):self.list.item(k,**opts)
            else:self.list.insert('',idx,iid=k,**opts)
        if data:
            self.blank.place_forget()
            if self.list.selection()!=(self.key,):
                self.list.selection_set(self.key)
                self.list.see(self.key)
            self.select()
        else:
            self.blank.config(text='No sessions saved. Click Start session when ready.' if self.state.get('finished')
                else 'No sessions yet. Open your bag or enter a map to begin.')
            self.loaded=None
            self.blank.place(x=0,y=48,relwidth=1,relheight=1,height=-48)
            self.blank.lift()
            self.name.config(text='Session history')
            self.value.config(text='')
            self.date.config(text='')
            self.curve=[]
            self.chart.delete('all')
            self.table.delete(*self.table.get_children())
            self.receipt.config(state='disabled')
            self.delete.config(state='disabled')
            self.label.config(state='disabled')

    def select(self,*_):
        selection=self.list.selection()
        if not selection or selection[0] not in self.rows:return
        self.key=selection[0]
        r=self.rows[self.key]
        active=self.key==self.session.uid
        self.receipt.config(state='normal' if self.db.receipt(self.key) else 'disabled')
        self.delete.config(state='disabled' if active else 'normal')
        self.label.config(state='normal')
        title=r['label'] or (('Current session' if self.state['enabled'] else 'Paused session') if active else 'Session loot')
        self.name.config(text=title[:24]+('…' if len(title)>24 else ''))
        self.value.config(text=de(r['total'],2)+' div    ·    '+de(rate(r['total'],r['seconds']),2)+' div/h')
        self.date.config(text=datetime.fromtimestamp(r['started']).strftime('%d %b %Y   %H:%M')+'    ·    '+clock(r['seconds'])+' active    ·    '+self.state['league'])
        marker=(self.key,r['seconds'],r['total'])
        if marker==self.loaded:return
        details,self.curve=self.db.detail(self.key)
        self.plot()
        if self.loaded is None or self.loaded[::2]!=marker[::2]:
            self.table.delete(*self.table.get_children())
            for j,(name,(qty,v)) in enumerate(sorted(details.items(),key=lambda i:-i[1][1])):
                share=de(100*v/r['total'],1)+'%' if r['total'] else '—'
                self.table.insert('','end',text='  '+name,image=self.icon(name),values=(de(qty,0),compact(v),share),tags=('alt',) if j%2 else ())
            if details:self.table_empty.place_forget()
            else:self.table_empty.place(relx=.5,rely=.63,anchor='center')
        self.loaded=marker

    def plot(self,*_):
        c=self.chart
        c.delete('all')
        if not self.curve or self.key not in self.rows or c.winfo_width()<100:return
        r=self.rows[self.key]
        end=max(1,r['seconds'])
        peak=max(.000001,r['total'])
        w=c.winfo_width()-8
        bottom=c.winfo_height()-22
        for y in (16,(16+bottom)/2,bottom):
            c.create_line(6,y,w,y,fill='#293b40',dash=(3,4))
        points=[6,bottom]
        for sec,amount in self.curve[1:]:
            x=6+(w-6)*min(1,sec/end)
            points.extend([x,points[-1],x,bottom-(bottom-16)*amount/peak])
        points.extend([w,points[-1]])
        c.create_polygon(*points,w,bottom,6,bottom,fill='#183732',outline='')
        c.create_line(*points,fill=self.green,width=2)
        y=points[-1]
        c.create_oval(w-4,y-4,w+4,y+4,fill=self.green,outline='')
        c.create_text(7,5,text='CUMULATIVE LOOT    /    DIV',fill=self.dim,font=('Segoe UI Semibold',8),anchor='w')
        c.create_text(w,5,text='View in Charts ›',fill=self.gold,font=('Segoe UI Semibold',9),anchor='e')
        for f in (0,.5,1):
            c.create_text(6+(w-6)*f,bottom+12,anchor={0:'w',.5:'center',1:'e'}[f],text=clock(r['seconds']*f),fill=self.dim,font=('Segoe UI',9))

    def hover(self,e):
        if not self.curve or self.key not in self.rows:return
        c=self.chart
        w=c.winfo_width()
        x=max(6,min(w-8,e.x))
        elapsed=(x-6)/max(1,w-14)*self.rows[self.key]['seconds']
        value=next((v for sec,v in reversed(self.curve) if sec<=elapsed),0)
        c.delete('hover')
        c.create_line(x,10,x,c.winfo_height()-22,fill=self.gold,tags='hover')
        tx=min(w-86,max(86,x))
        c.create_rectangle(tx-85,0,tx+85,23,fill='#0b1014',outline='',tags='hover')
        c.create_text(tx,11,text=clock(elapsed)+'   ·   '+compact(value)+' div',fill=self.gold,font=('Segoe UI Semibold',10),tags='hover')

    def rename(self):
        k=self.key
        if not k:return
        text=simpledialog.askstring('Session name','Name this run',initialvalue=self.rows[k]['label'])
        if text is not None:
            try:self.db.rename(k,text)
            except sqlite3.Error as e:messagebox.showerror('Rename failed',str(e));return
            self.refresh()

    def remove(self):
        k=self.key
        if not k or k==self.session.uid:return
        if messagebox.askyesno('Delete session','Remove this saved session and its loot breakdown?',default='no'):
            try:self.db.remove(k)
            except sqlite3.Error as e:messagebox.showerror('Delete failed',str(e));return
            self.refresh()

    def export(self):
        path=filedialog.asksaveasfilename(title='Export league sessions',initialfile='Vault-sessions.csv',defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if path:
            try:self.db.export(self.state['league'],path)
            except (OSError,sqlite3.Error) as e:messagebox.showerror('Export failed',str(e))
