"""Windows desktop integration; all UI changes remain on Tk's main thread."""
import ctypes
from ctypes import wintypes as wt
import sys
import threading
import queue
from pathlib import Path

class MonitorInfo(ctypes.Structure):
    _fields_=[('cbSize',wt.DWORD),('rcMonitor',wt.RECT),('rcWork',wt.RECT),('flags',wt.DWORD)]

class Desktop:
    def __init__(self,root):
        self.root=root
        self.u=ctypes.WinDLL('user32',use_last_error=True)
        self.u.GetAncestor.argtypes=[wt.HWND,wt.UINT]
        self.u.GetAncestor.restype=wt.HWND
        self.u.MonitorFromRect.argtypes=[ctypes.POINTER(wt.RECT),wt.DWORD]
        self.u.MonitorFromRect.restype=wt.HANDLE
        self.u.MonitorFromWindow.argtypes=[wt.HWND,wt.DWORD]
        self.u.MonitorFromWindow.restype=wt.HANDLE
        self.u.GetForegroundWindow.restype=wt.HWND
        self.u.GetMonitorInfoW.argtypes=[wt.HANDLE,ctypes.POINTER(MonitorInfo)]
        self.u.GetWindowRect.argtypes=[wt.HWND,ctypes.POINTER(wt.RECT)]
        self.u.GetClassNameW.argtypes=[wt.HWND,wt.LPWSTR,ctypes.c_int]
        self.u.GetWindowLongW.argtypes=[wt.HWND,ctypes.c_int]
        self.u.SetWindowLongW.argtypes=[wt.HWND,ctypes.c_int,ctypes.c_long]
        self.u.ShowWindow.argtypes=[wt.HWND,ctypes.c_int]
        self.u.SetWindowPos.argtypes=[wt.HWND,wt.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,wt.UINT]
        self.queue=queue.SimpleQueue()
        self.icon=None
        self.shortcut=False

    def hwnd(self):
        return self.u.GetAncestor(self.root.winfo_id(),2)

    def work_area(self,x,y,w,h):
        rect=wt.RECT(x,y,x+w,y+h)
        monitor=self.u.MonitorFromRect(ctypes.byref(rect),2)
        info=MonitorInfo(); info.cbSize=ctypes.sizeof(info)
        if self.u.GetMonitorInfoW(monitor,ctypes.byref(info)):
            r=info.rcWork
            return r.left,r.top,r.right,r.bottom
        return 0,0,self.root.winfo_screenwidth(),self.root.winfo_screenheight()

    def clamp(self,x,y,w,h):
        l,t,r,b=self.work_area(x,y,w,h)
        return max(l,min(x,r-w)),max(t,min(y,b-h))

    def position(self):
        rect=wt.RECT()
        self.u.GetWindowRect(self.hwnd(),ctypes.byref(rect))
        return rect.left,rect.top

    def place(self,x,y):
        # Tk interprets a negative geometry offset relative to a screen edge;
        # native coordinates correctly address monitors left of the primary.
        self.u.SetWindowPos(self.hwnd(),None,x,y,0,0,0x1|0x4|0x10)

    def styles(self,passthrough):
        hwnd=self.hwnd()
        style=self.u.GetWindowLongW(hwnd,-20)
        style=(style|0x80|0x08000000)&~0x40000
        style=(style|0x20) if passthrough else (style&~0x20)
        self.u.SetWindowLongW(hwnd,-20,style)

    def fullscreen(self):
        h=self.u.GetForegroundWindow()
        if not h or h==self.hwnd(): return False
        name=ctypes.create_unicode_buffer(256)
        self.u.GetClassNameW(h,name,256)
        if name.value in ('Progman','WorkerW','Shell_TrayWnd'): return False
        rect=wt.RECT()
        if not self.u.GetWindowRect(h,ctypes.byref(rect)): return False
        m=self.u.MonitorFromWindow(h,2)
        # Only hide when a full-screen app occupies the pet's current monitor.
        if m!=self.u.MonitorFromWindow(self.hwnd(),2): return False
        info=MonitorInfo(); info.cbSize=ctypes.sizeof(info)
        if not self.u.GetMonitorInfoW(m,ctypes.byref(info)): return False
        r=info.rcMonitor
        return rect.left<=r.left+2 and rect.top<=r.top+2 and rect.right>=r.right-2 and rect.bottom>=r.bottom-2

    def hotkey(self):
        down=all(self.u.GetAsyncKeyState(v)&0x8000 for v in (17,18,72))
        edge=down and not self.shortcut
        self.shortcut=down
        return edge

    def tray(self,image):
        import pystray
        def action(command):
            return lambda icon,item:self.queue.put(command)
        self.icon=pystray.Icon('DeskBuddy',image.resize((64,64)),'DeskBuddy',pystray.Menu(
            pystray.MenuItem('Show / hide (Ctrl+Alt+H)',action('visibility'),default=True),
            pystray.MenuItem('Bring back buddy and restore mouse interaction',action('recover')),
            pystray.MenuItem('Settings',action('settings')),
            pystray.MenuItem('Quit DeskBuddy',action('quit'))))
        threading.Thread(target=self.icon.run,daemon=True,name='desktop-tray').start()

    def stop(self):
        if self.icon: self.icon.stop()

def startup_enabled():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Run') as key:
            return bool(winreg.QueryValueEx(key,'DeskBuddy')[0])
    except OSError: return False

def set_startup(enabled):
    import winreg
    path=r'Software\Microsoft\Windows\CurrentVersion\Run'
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,path) as key:
        if enabled:
            command=f'"{sys.executable}"'
            if not getattr(sys,'frozen',False):
                pythonw=Path(sys.executable).with_name('pythonw.exe')
                command=f'"{pythonw}" "{Path(__file__).with_name("pet.pyw")}"'
            winreg.SetValueEx(key,'DeskBuddy',0,winreg.REG_SZ,command)
        else:
            try: winreg.DeleteValue(key,'DeskBuddy')
            except FileNotFoundError: pass

class Instance:
    def __init__(self):
        self.k=ctypes.WinDLL('kernel32',use_last_error=True)
        self.k.CreateMutexW.argtypes=[ctypes.c_void_p,wt.BOOL,wt.LPCWSTR]
        self.k.CreateMutexW.restype=wt.HANDLE
        self.k.CreateEventW.argtypes=[ctypes.c_void_p,wt.BOOL,wt.BOOL,wt.LPCWSTR]
        self.k.CreateEventW.restype=wt.HANDLE
        self.k.WaitForSingleObject.argtypes=[wt.HANDLE,wt.DWORD]
        self.k.SetEvent.argtypes=[wt.HANDLE]
        self.k.CloseHandle.argtypes=[wt.HANDLE]
        self.mutex=self.k.CreateMutexW(None,False,'Local\\DeskBuddyPet-v1')
        if not self.mutex: raise ctypes.WinError(ctypes.get_last_error())
        self.existing=ctypes.get_last_error()==183
        self.event=self.k.CreateEventW(None,False,False,'Local\\DeskBuddyPet-show')
        if self.existing: self.k.SetEvent(self.event)

    def requested(self): return self.k.WaitForSingleObject(self.event,0)==0
    def close(self):
        self.k.CloseHandle(self.event)
        self.k.CloseHandle(self.mutex)
