"""Local session archive. One stable primary key per run, including live saves."""
import csv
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
            self.db.executemany('INSERT OR REPLACE INTO map_runs VALUES (?,?,?,?,?,?,?,?,?)',
                ((session.uid,k,r['name'],r['level'],r['started'],session.maps.duration(k),
                  r['visits'],r['total'],json.dumps(r['items'])) for k,r in session.maps.runs.items()))
        self.revision+=1

    def maps(self,league):
        return self.db.execute('''SELECT m.* FROM map_runs m JOIN runs r ON r.id=m.id
            WHERE r.league=? ORDER BY m.started DESC''',(league,)).fetchall()

    def list(self,league):
        return self.db.execute('''SELECT id,started,seconds,total,label FROM runs
            WHERE league=? ORDER BY started DESC,rowid DESC''',(league,)).fetchall()

    def detail(self,key):
        row=self.db.execute('SELECT details,curve FROM runs WHERE id=?',(key,)).fetchone()
        return json.loads(row[0]),json.loads(row[1])

    def rename(self,key,name):
        with self.db:self.db.execute('UPDATE runs SET label=? WHERE id=?',(name.strip()[:48],key))
        self.revision+=1

    def remove(self,key):
        with self.db:
            self.db.execute('DELETE FROM map_runs WHERE id=?',(key,))
            self.db.execute('DELETE FROM runs WHERE id=?',(key,))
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
