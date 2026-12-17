"""Optional Windows shortcuts. No keyboard hooks, default bindings or input recording."""
import ctypes as c
from ctypes import wintypes as w
from threading import Thread,Event

ACTIONS={'overlay':'Show / hide overlay','through':'Toggle click-through','pause':'Pause / resume','checkpoint':'Set checkpoint','finish':'Finish / start session'}
KEYS={**{f'F{i}':111+i for i in range(1,25)},**{k:ord(k) for k in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'}}
MOD={'ALT':1,'CTRL':2,'SHIFT':4}
u=c.windll.user32

def bindings(values):
    out={}
    for name in ACTIONS:
        combo=values.get(name,'').strip()
        if not combo:continue
        parts=[s.strip().upper() for s in combo.split('+')]
        key=parts.pop()
        if key not in KEYS or any(m not in MOD for m in parts) or len(set(parts))!=len(parts) or (not parts and len(key)==1):
            raise ValueError(f'Invalid shortcut for {ACTIONS[name]}. Use F1–F24 or a modifier with a letter or digit.')
        pair=(sum(MOD[m] for m in parts),KEYS[key])
        if pair in out.values():raise ValueError('Two actions use the same shortcut.')
        out[name]=pair
    return out

class Hotkeys:
    def __init__(self,emit):
        self.emit=emit
        self.thread=None
        self.values={}

    def stop(self):
        if self.thread:
            self.quit.set()
            self.thread.join()
            self.thread=None

    def apply(self,values):
        combos=bindings(values)
        previous=self.values
        self.stop()
        if not combos:
            self.values={}
            return
        ready=Event()
        self.quit=Event()
        failures=[]
        def loop():
            msg=w.MSG()
            registered={}
            try:
                for idx,(key,(mod,vk)) in enumerate(combos.items(),1):
                    if u.RegisterHotKey(None,idx,mod|0x4000,vk):registered[idx]=key
                    else:failures.append(ACTIONS[key])
                ready.set()
                while not failures and not self.quit.wait(.045):
                    while u.PeekMessageW(c.byref(msg),None,0x312,0x312,1):
                        if msg.wParam in registered:self.emit(registered[msg.wParam])
            finally:
                for idx in registered:u.UnregisterHotKey(None,idx)
                ready.set()
        self.thread=Thread(target=loop,daemon=True)
        self.thread.start()
        ready.wait()
        if failures:
            self.stop()
            self.values={}
            if previous and previous!=values:self.apply(previous)
            raise ValueError('Shortcut unavailable for '+', '.join(failures)+'. Choose a different combination.')
        self.values=values.copy()

def clickthrough(win,enabled):
    win.update_idletasks()
    u.GetAncestor.restype=c.c_void_p
    h=c.c_void_p(u.GetAncestor(c.c_void_p(win.winfo_id()),2))
    flags=u.GetWindowLongW(h,-20)
    # Layered + transparent permits pointer events to reach the game underneath.
    flags=(flags|0x80000|0x20|0x08000000) if enabled else (flags & ~(0x20|0x08000000))
    u.SetWindowLongW(h,-20,flags)
    return bool(u.GetWindowLongW(h,-20)&0x20)==enabled


def dark_caption(window):
    # Keep the native non-client area for Windows snapping, DPI and accessibility.
    import sys
    build=sys.getwindowsversion().build
    if build<17763:return
    window.update_idletasks()
    u.GetAncestor.restype=c.c_void_p
    hwnd=c.c_void_p(u.GetAncestor(c.c_void_p(window.winfo_id()),2))
    def set_attr(index,value):
        n=c.c_int(value)
        return c.windll.dwmapi.DwmSetWindowAttribute(hwnd,index,c.byref(n),c.sizeof(n))
    if set_attr(20,1)!=0:set_attr(19,1)
    if build>=22000:
        set_attr(35,0x14100b)
        set_attr(36,0xe7eef0)
        set_attr(34,0x352e26)
    u.SetWindowPos(hwnd,None,0,0,0,0,0x37)
