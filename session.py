"""Inventory observations and session valuation. All timing uses a monotonic clock."""
from collections import Counter
import time

def de(number,places=3):
    return format(number,f',.{places}f').translate(str.maketrans(',.','.,'))

def compact(number):
    places=next((i for i in range(3,10) if round(number,i)!=0),9)
    return de(number,places).rstrip('0').rstrip(',')

class Session:
    def __init__(self):
        self.started=None
        self.elapsed=0
        self.last=None
        self.current=Counter()
        self.gained=Counter()
        self.earned=Counter()
        self.in_stash=False
        self.observed=None
        self.unknown=0

    def suspend(self):
        if self.started is not None:
            self.elapsed+=time.monotonic()-self.started
        self.started=None
        self.last=None

    def seconds(self):
        return self.elapsed+(time.monotonic()-self.started if self.started is not None else 0)

    def observe(self,rows,items,stash):
        now=Counter()
        self.unknown=0
        for n,q,*_ in rows:
            if n in items:now[n]+=q
            else:self.unknown+=1
        self.observed=time.time()
        self.current=now
        if self.started is None:self.started=time.monotonic()
        if self.last is not None and not (stash and self.in_stash):
            for n,q in (now-self.last).items():
                self.gained[n]+=q
                self.earned[n]+=q*items[n][0]
        # Outside the stash, remember previously seen quantities across missed
        # reads. Deposits establish a lower baseline for the next run.
        if self.last is None or (stash and not self.unknown):
            self.last=now.copy()
        else:self.last |= now
        self.in_stash=stash

    def total(self):return sum(self.earned.values())
    def rate(self):return self.total()*3600/max(1,self.seconds())
