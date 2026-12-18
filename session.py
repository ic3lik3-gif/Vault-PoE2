import confidence
from maps import MapRuns
"""Inventory observations and session valuation. All timing uses a monotonic clock."""
from collections import Counter
import time, uuid

def de(number,places=3):
    return format(number,f',.{places}f').translate(str.maketrans(',.','.,'))

def compact(number):
    places=next((i for i in range(3,10) if round(number,i)!=0),9)
    return de(number,places).rstrip('0').rstrip(',')

class Changes:
    """Track recognized bag movements separately from the loot estimate."""
    def __init__(self):
        self.base=None
        self.added=Counter()
        self.removed=Counter()
        self.points={}
        self.last_removal=None
        self.revision=0

    def mark(self,mode,when):
        if self.base is None:return
        self.points[mode]=(when,self.base.copy(),self.added.copy(),self.removed.copy())
        self.revision+=1

    def observe(self,now,when):
        self.revision+=1
        if self.base is None:
            self.base=now.copy()
            for mode in ('session','auto','manual'):self.mark(mode,when)
            return
        plus=now-self.base
        minus=self.base-now
        self.added.update(plus)
        self.removed.update(minus)
        before=self.base
        self.base=now.copy()
        if minus:
            self.last_removal=(when,before,now.copy(),plus,minus)
            self.mark('auto',when)

    def report(self,mode):
        if mode=='last':
            if self.last_removal is None:return None,{}
            stamp,before,after,plus,minus=self.last_removal
        else:
            if mode not in self.points:return None,{}
            stamp,before,adds,removes=self.points[mode]
            after=self.base
            plus=self.added-adds
            minus=self.removed-removes
        return stamp,{n:(before[n],plus[n],minus[n],after[n]) for n in plus.keys() | minus.keys()}

class Session:
    def __init__(self):
        self.maps=MapRuns()
        self.pending=Counter()
        self.covered=set()
        self.reveal_until=0
        self.opening_partial=False
        self.pending_map=None
        self.estimated=Counter()
        self.receipt=None
        self.unbanked=Counter()
        self.pulled=Counter()
        self.deposit_open=False
        self.slots={}
        self.deposited=Counter()
        self.withdrawn=Counter()
        self.uid=uuid.uuid4().hex
        self.first_seen=None
        self.curve=[[0,0]]
        self.started=None
        self.elapsed=0
        self.last=None
        self.current=Counter()
        self.gained=Counter()
        self.earned=Counter()
        self.in_stash=False
        self.observed=None
        self.uncertain={}
        self.unknown=0
        self.changes=Changes()

    def area(self,event):
        self.maps.area(*event)
        if self.maps.active and self.maps.active!=self.pending_map:
            self.pending.clear()
            self.in_stash=False
        if self.maps.active:
            if self.first_seen is None:self.first_seen=time.time()
            if self.started is None:self.started=time.monotonic()

    def suspend(self):
        self.pending.clear()
        self.maps.leave()
        self.maps.last=None
        self.in_stash=False
        if self.started is not None:
            self.elapsed+=time.monotonic()-self.started
        self.started=None
        self.last=None

    def seconds(self):
        return self.elapsed+(time.monotonic()-self.started if self.started is not None else 0)

    def record_deposit(self,losses,credit,items):
        if not losses:return
        if not self.deposit_open or not self.receipt or self.observed-self.receipt['time']>30:
            self.receipt={'time':self.observed,'items':{},'partial':False}
        self.deposit_open=True
        self.receipt['time']=self.observed
        self.receipt['partial'] |= bool(self.unknown) or self.opening_partial
        for n,q in losses.items():
            estimated=credit[n]
            drawn=min(q-estimated,self.pulled[n])
            counted=min(q-estimated-drawn,self.unbanked[n])
            self.pulled[n]-=drawn
            self.unbanked[n]-=counted
            row=self.receipt['items'].setdefault(n,[0,0,0,0,0])
            for i,v in enumerate((q,counted,estimated,drawn,q*items.get(n,[0])[0])):
                row[i]+=v

    def observe(self,rows,items,stash,removed=None,strict=False,empty=None,recover=True):
        if not stash or not self.in_stash:self.deposit_open=False
        now=Counter()
        self.uncertain={}
        self.unknown=0
        for n,q,*extra in rows:
            if n in items and len(extra)>=3 and 0<=extra[2]<confidence.LIMIT:
                self.uncertain[n]=min(extra[2],self.uncertain.get(n,1))
            if n in items:now[n]+=q
            else:self.unknown+=1
        # A tooltip can hide a stack on the first frame of a stash visit.
        # Only consider slots which were already occupied or unreadable.
        cells={(round((r[2]-12)/70.34),round((r[3]-17)/70.34)):r[:2]
               for r in rows if len(r)>=4}
        known={slot:v for slot,v in cells.items() if v[0] in items}
        revealed=Counter()
        if not stash or not self.in_stash:
            self.covered.clear()
            self.opening_partial=bool(stash and self.unknown)
            if stash and self.last is not None and not strict and recover:
                self.covered=set(cells)-set(known)
                if empty is not None:
                    self.covered.update({(x,y) for x in range(12) for y in range(5)}-empty-set(known))
                self.reveal_until=time.monotonic()+3
        elif time.monotonic()<=self.reveal_until and recover and not strict:
            self.covered.difference_update(empty or ())
            for slot in self.covered.intersection(known):
                name,q=known[slot]
                revealed[name]+=q
                self.covered.remove(slot)
        else:self.covered.clear()
        first=self.observed is None and not self.changes.base
        self.observed=time.time()
        if self.first_seen is None:self.first_seen=self.observed
        self.current=now
        if not self.unknown:self.changes.observe(now,self.observed)
        if self.started is None:self.started=time.monotonic()
        # With no pre-map baseline, only credit starting quantities once they
        # actually leave the bag at the stash during this map's return window.
        key=self.maps.recent()
        if strict or not recover or self.pending_map!=key:
            self.pending.clear()
        if self.last is None and first and key and recover and not strict:
            self.pending_map=key
            self.pending=now-(+(removed or Counter()))
        if self.last is not None:
            gains=now-self.last
            if stash:
                matched=gains & (removed or Counter())
                moved=gains if self.in_stash or strict else matched
                # A late match is provisional until that quantity is deposited.
                # Never recover a withdrawal supported by the stash snapshot.
                late=(gains-matched) & revealed
                if late:
                    moved=moved-late
                    gains=gains-late
                    self.pending_map=key
                    self.pending.update(late)
                self.withdrawn.update(moved)
                self.pulled.update(moved)
                losses=self.last-now
                if self.unknown:
                    confirmed=Counter()
                    for slot,(name,qty) in self.slots.items():
                        if empty and slot in empty:confirmed[name]+=qty
                    losses=losses & confirmed
                    self.last-=losses
                self.deposited.update(losses)
                gains=gains-moved
                # Consume confirmed withdrawals first. Never credit them on redeposit.
                self.pending-=moved
                credit=self.pending & losses
                self.pending-=credit
                self.estimated.update(credit)
                self.record_deposit(losses,credit,items)
                self.unbanked.update(gains)
                gains.update(credit)
            else:
                self.pending &= now
                self.unbanked.update(gains)
                self.unbanked &= now
                self.pulled &= now
            for n,q in gains.items():
                self.gained[n]+=q
                value=q*items[n][0]
                self.earned[n]+=value
                self.maps.gain(n,q,value)
        if not self.maps.active and not self.unknown and not self.pending and not self.covered:self.maps.last=None
        # Outside the stash, remember previously seen quantities across missed
        # reads. Deposits establish a lower baseline for the next run.
        if self.last is None or (stash and not self.unknown):
            self.last=now.copy()
        else:self.last |= now
        self.slots=known
        self.in_stash=stash
        total=self.total()
        if total!=self.curve[-1][1]:
            self.curve.append([round(self.seconds(),2),total])

    def total(self):return sum(self.earned.values())
    def rate(self):return self.total()*3600/max(1,self.seconds())
