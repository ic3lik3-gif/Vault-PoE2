"""Local session archive. One stable primary key per run, including live saves."""
import csv, math
import json
import sqlite3
from datetime import datetime
from session import de

def clock(seconds):
    n=int(seconds)
    return f'{n//3600:02d}:{n//60%60:02d}:{n%60:02d}'

def rate(total,seconds):
    return total*3600/max(1,seconds)

class History:
    def __init__(self,path):
        self.db=sqlite3.connect(path,timeout=1)
        self.db.row_factory=sqlite3.Row
        with self.db:
            self.db.execute('''CREATE TABLE IF NOT EXISTS runs (
                id TEXT PRIMARY KEY, league TEXT NOT NULL, started REAL NOT NULL,
                seconds REAL NOT NULL, total REAL NOT NULL, label TEXT NOT NULL DEFAULT '',
                details TEXT NOT NULL, curve TEXT NOT NULL)''')
            self.db.execute('''CREATE TABLE IF NOT EXISTS map_runs (
                id TEXT, mapkey TEXT, name TEXT, level INTEGER, started REAL, seconds REAL,
                visits INTEGER, total REAL, items TEXT, PRIMARY KEY (id,mapkey))''')
            self.db.execute('''CREATE TABLE IF NOT EXISTS map_notes (
                id TEXT, mapkey TEXT, strategy TEXT, PRIMARY KEY(id,mapkey))''')
            self.db.execute('CREATE TABLE IF NOT EXISTS receipts (id TEXT PRIMARY KEY, payload TEXT)')
            self.db.execute('''CREATE TABLE IF NOT EXISTS corrections (
                entry INTEGER PRIMARY KEY, id TEXT, mapkey TEXT, item TEXT,
                qty INTEGER, value REAL, elapsed REAL, receipt_time REAL)''')
            self.db.execute('CREATE INDEX IF NOT EXISTS fixes ON corrections(id,mapkey)')
            self.db.execute('CREATE INDEX IF NOT EXISTS by_league ON runs(league,started DESC)')
        self.revision=0

    def save(self,league,session):
        if session.first_seen is None:return
        details={n:[q,session.earned[n]] for n,q in session.gained.items()}
        with self.db:
            self.db.execute('''INSERT INTO runs(id,league,started,seconds,total,details,curve)
                VALUES (?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
                seconds=excluded.seconds,total=excluded.total,details=excluded.details,curve=excluded.curve''',
                (session.uid,league,session.first_seen,session.seconds(),session.total(),
                 json.dumps(details),json.dumps(session.curve)))
            if session.receipt:
                self.db.execute('INSERT OR REPLACE INTO receipts VALUES (?,?)',(session.uid,json.dumps(session.receipt)))
            self.db.executemany('INSERT OR REPLACE INTO map_runs VALUES (?,?,?,?,?,?,?,?,?)',
                ((session.uid,k,r['name'],r['level'],r['started'],session.maps.duration(k),
                  r['visits'],r['total'],json.dumps(r['items'])) for k,r in session.maps.runs.items()))
        self.revision+=1

    def adjustments(self,uid,key=None):
        return self.db.execute('SELECT * FROM corrections WHERE id=? AND (? IS NULL OR mapkey=?) ORDER BY entry',
            (uid,key,key)).fetchall()

    def correct(self,uid,key,name,qty,value,elapsed=None,receipt_time=None):
        if not name or not isinstance(qty,int) or qty<1 or qty>999999 or not math.isfinite(value) or value<=0:
            raise ValueError('Enter an item, quantity and positive value.')
        row=self.db.execute('''SELECT r.seconds,m.started,m.seconds FROM runs r JOIN map_runs m
            ON m.id=r.id WHERE r.id=? AND m.mapkey=?''',(uid,key)).fetchone()
        if not row:raise ValueError('Map no longer available.')
        if elapsed is None:
            later=self.db.execute('SELECT SUM(seconds) FROM map_runs WHERE id=? AND started>?',(uid,row[1])).fetchone()[0] or 0
            elapsed=max(0,row[0]-later)
            if receipt_time:
                curve=json.loads(self.db.execute('SELECT curve FROM runs WHERE id=?',(uid,)).fetchone()[0])
                nearby=[t for t,v in curve if 0<=elapsed-t<=120]
                if nearby:elapsed=max(nearby)
        with self.db:
            self.db.execute('INSERT INTO corrections(id,mapkey,item,qty,value,elapsed,receipt_time) VALUES(?,?,?,?,?,?,?)',
                (uid,key,name,qty,value,elapsed,receipt_time))
        self.revision+=1

    def undo(self,entry):
        with self.db:self.db.execute('DELETE FROM corrections WHERE entry=?',(entry,))
        self.revision+=1

    @staticmethod
    def merge(items,entry):
        item=items.setdefault(entry['item'],[0,0])
        item[0]+=entry['qty']
        item[1]+=entry['value']

    def maps(self,league):
        rows=self.db.execute('''SELECT m.*,COALESCE(n.strategy,'') AS strategy
            FROM map_runs m JOIN runs r ON r.id=m.id LEFT JOIN map_notes n ON n.id=m.id AND n.mapkey=m.mapkey
            WHERE r.league=? ORDER BY m.started DESC''',(league,)).fetchall()

        lookup={(r['id'],r['mapkey']):dict(r) for r in rows}
        for entry in self.db.execute('SELECT c.* FROM corrections c JOIN runs r ON r.id=c.id WHERE r.league=?',(league,)):
            row=lookup.get((entry['id'],entry['mapkey']))
            if not row:continue
            items=json.loads(row['items'])
            self.merge(items,entry)
            row['items']=json.dumps(items)
            row['total']+=entry['value']
        return list(lookup.values())

    def note(self,uid,key,strategy):
        with self.db:
            result=self.db.execute('''INSERT OR REPLACE INTO map_notes
                SELECT id,mapkey,? FROM map_runs WHERE id=? AND mapkey=?''',(strategy.strip()[:36],uid,key))
            if not result.rowcount:raise ValueError('This map is no longer available.')
        self.revision+=1

    def receipt(self,uid):
        row=self.db.execute('SELECT payload FROM receipts WHERE id=?',(uid,)).fetchone()
        if not row:return None
        payload=json.loads(row[0])
        for entry in self.adjustments(uid):
            if entry['receipt_time']!=payload['time']:continue
            item=payload['items'].get(entry['item'])
            if item:
                moved=min(entry['qty'],item[3])
                item[3]-=moved
                item[1]+=moved
        return payload

    def strategies(self,league):
        groups={}
        for m in self.maps(league):
            label=m['strategy'] or m['name']
            g=groups.setdefault(label.casefold(),dict(name=label,maps=0,seconds=0,gross=0))
            g['maps']+=1
            g['seconds']+=m['seconds']
            g['gross']+=m['total']
        for g in groups.values():
            g['rate']=rate(g['gross'],g['seconds'])
        return sorted(groups.values(),key=lambda g:-g['rate'])

    def list(self,league):
        return self.db.execute('''SELECT id,started,seconds,total+COALESCE((SELECT SUM(value) FROM corrections c WHERE c.id=runs.id),0) AS total,label FROM runs
            WHERE league=? ORDER BY started DESC,rowid DESC''',(league,)).fetchall()

    def detail(self,key):
        row=self.db.execute('SELECT details,curve FROM runs WHERE id=?',(key,)).fetchone()
        items,curve=json.loads(row[0]),json.loads(row[1])
        for entry in self.adjustments(key):
            self.merge(items,entry)
            when=entry['elapsed']
            if not any(t==when for t,v in curve):
                curve.append([when,max((v for t,v in curve if t<when),default=0)])
                curve.sort()
            for point in curve:
                if point[0]>=when:point[1]+=entry['value']
        return items,curve

    def rename(self,key,name):
        with self.db:self.db.execute('UPDATE runs SET label=? WHERE id=?',(name.strip()[:48],key))
        self.revision+=1

    def remove(self,key):
        with self.db:
            self.db.execute('DELETE FROM corrections WHERE id=?',(key,))
            self.db.execute('DELETE FROM receipts WHERE id=?',(key,))
            self.db.execute('DELETE FROM map_notes WHERE id=?',(key,))
            self.db.execute('DELETE FROM map_runs WHERE id=?',(key,))
            self.db.execute('DELETE FROM runs WHERE id=?',(key,))
        self.revision+=1

    def count(self):
        return self.db.execute('SELECT COUNT(*) FROM runs').fetchone()[0]

    def clear_all(self):
        with self.db:
            self.db.execute('DELETE FROM corrections')
            self.db.execute('DELETE FROM receipts')
            self.db.execute('DELETE FROM map_notes')
            self.db.execute('DELETE FROM map_runs')
            self.db.execute('DELETE FROM runs')
        self.revision+=1

    def export(self,league,path):
        with open(path,'w',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f,delimiter=';')
            writer.writerow(['League','Session','Local start','Active duration','Loot (div)','Div/h'])
            def safe(s):
                return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s
            for r in self.list(league):
                writer.writerow([safe(league),safe(r['label']),datetime.fromtimestamp(r['started']).isoformat(timespec='seconds'),
                    clock(r['seconds']),de(r['total'],6),de(rate(r['total'],r['seconds']),4)])
