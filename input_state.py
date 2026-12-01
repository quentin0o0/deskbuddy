"""Windows input state for animation only; no hooks, text capture or storage."""
import ctypes
import os
import time
import math
from dataclasses import dataclass

class IdleClock:
    """Windows session inactivity, including wheel and keys outside our layout."""
    def __init__(self):
        from ctypes import wintypes
        class LASTINPUTINFO(ctypes.Structure):
            _fields_=[('cbSize',wintypes.UINT),('dwTime',wintypes.DWORD)]
        self.info_type=LASTINPUTINFO
        self.user=ctypes.WinDLL('user32',use_last_error=True)
        self.kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        self.user.GetLastInputInfo.argtypes=[ctypes.POINTER(LASTINPUTINFO)]
        self.user.GetLastInputInfo.restype=wintypes.BOOL
        self.kernel.GetTickCount.restype=wintypes.DWORD

    def seconds(self):
        info=self.info_type()
        info.cbSize=ctypes.sizeof(info)
        if not self.user.GetLastInputInfo(ctypes.byref(info)):
            return 0.
        return ((self.kernel.GetTickCount()-info.dwTime)&0xffffffff)/1000.

ROWS = [
    [("Esc",27),("F1",112),("F2",113),("F3",114),("F4",115),("F5",116),("F6",117),("F7",118),("F8",119),("F9",120),("F10",121),("F11",122),("F12",123)],
    [("`",192)]+[(str(i),ord(str(i))) for i in [1,2,3,4,5,6,7,8,9,0]]+[("-",189),("=",187),("Back",8)],
    [("Tab",9)]+[(c,ord(c)) for c in "QWERTYUIOP"]+[("[",219),("]",221),("\\",220)],
    [("Caps",20)]+[(c,ord(c)) for c in "ASDFGHJKL"]+[(";",186),("'",222),("Enter",13)],
    [("Shift",160)]+[(c,ord(c)) for c in "ZXCVBNM"]+[(",",188),(".",190),("/",191),("Shift",161)],
    [("Ctrl",162),("Win",91),("Alt",164),("Space",32),("Alt",165),("Ctrl",163),("←",37),("↑",38),("↓",40),("→",39)],
]

def key_layout():
    keys = []
    for row, entries in enumerate(ROWS):
        weights = [4.9 if name == "Space" else 1.65 if name in ("Back","Tab","Caps","Enter","Shift") else 1 for name,_ in entries]
        unit = (336 - 3 * (len(entries)-1)) / sum(weights)
        x = 56
        for (label,vk), weight in zip(entries,weights):
            width = unit * weight
            keys.append((label,vk,(x,310+row*15,x+width,322+row*15)))
            x += width+3
    return keys

@dataclass
class Frame:
    keys: set
    target: tuple
    mouse: tuple
    buttons: tuple
    typing: bool
    moving: bool
    energy: float = 0.

class InputState:
    def __init__(self):
        if os.name != "nt":
            raise RuntimeError("This desktop pet requires Windows.")
        from ctypes import wintypes
        self.api = ctypes.WinDLL("user32", use_last_error=True)
        self.api.GetAsyncKeyState.argtypes = [ctypes.c_int]
        self.api.GetAsyncKeyState.restype = ctypes.c_short
        self.api.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
        self.point_type = wintypes.POINT
        self.previous = None
        self.previous_keys = set()
        self.key_times = {}
        self.last_key = (185,348)
        self.last_typing = -100
        self.last_motion = -100
        self.offset = [0.,0.]
        self.layout = key_layout()
        self.energy=0.
        self.poll_time=None

    def poll(self, now=None):
        now = time.monotonic() if now is None else now
        down = {vk for _,vk,_ in self.layout if self.api.GetAsyncKeyState(vk) & 0x8000}
        new = down - self.previous_keys
        dt=0 if self.poll_time is None else max(0,now-self.poll_time)
        self.energy=min(1.,self.energy*math.exp(-dt/.65)+len(new)*.22)
        self.poll_time=now
        for vk in new:
            self.key_times[vk] = now
        if down:
            latest = max(down, key=lambda vk: self.key_times.get(vk,0))
            _,_,box = next(k for k in self.layout if k[1] == latest)
            self.last_key = ((box[0]+box[2])/2,(box[1]+box[3])/2)
            self.last_typing = now
        self.previous_keys = down
        p = self.point_type()
        if self.api.GetCursorPos(ctypes.byref(p)):
            if self.previous:
                dx,dy = p.x-self.previous[0],p.y-self.previous[1]
                if dx or dy:
                    self.last_motion = now
                    self.offset[0] = max(-18,min(18,self.offset[0]+dx*.17))
                    self.offset[1] = max(-13,min(13,self.offset[1]+dy*.17))
            self.previous = (p.x,p.y)
        buttons = tuple(bool(self.api.GetAsyncKeyState(vk)&0x8000) for vk in (1,2,4))
        if any(buttons):
            self.last_motion = now
        if now-self.last_motion > .18:
            self.offset = [v*.88 for v in self.offset]
        # Retain only currently held keys: no input history is kept.
        self.key_times = {vk:self.key_times.get(vk,now) for vk in down}
        return Frame(down,self.last_key,(434+self.offset[0],350+self.offset[1]),buttons,now-self.last_typing<.16,now-self.last_motion<.25,self.energy)
