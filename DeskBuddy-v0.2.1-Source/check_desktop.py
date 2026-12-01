"""Desktop preferences, recovery, monitor clamping and instance coordination."""
import ctypes
import json
import runpy
import tempfile
from pathlib import Path
from preferences import load,save
from desktop import Instance
from idle import Pose,PoseBlender
from input_state import Frame

ROOT=Path(__file__).resolve().parent

def check():
    ctypes.windll.user32.SetProcessDPIAware()
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        p=Path(folder)/'settings.json'
        p.write_text('[]',encoding='utf-8'); assert load(p)=={}
        p.write_text('broken',encoding='utf-8'); assert load(p)=={}
        settings={'animal':'cat','scale':.45,'position':[-1920,0],'locked':True}
        assert save(p,settings) and load(p)==settings
    first=Instance(); second=Instance()
    try:
        assert second.existing and first.requested()
    finally: second.close(); first.close()
    blend=PoseBlender()
    blend.sample(Pose(angle=-10),0)
    middle=blend.sample(Pose(angle=10),.05)
    assert -10<middle.angle<10
    module=runpy.run_path(str(ROOT/'pet.pyw'))
    pet=module['Pet'](test_mode=True)
    try:
        pet.root.update_idletasks()
        pet.show()
        pet.desktop.styles(True)
        assert pet.desktop.u.GetWindowLongW(pet.desktop.hwnd(),-20)&0x20
        pet.hidden=True
        pet.prefs['passthrough']=True
        pet.recover()
        assert not pet.hidden and not pet.prefs['passthrough']
        assert not pet.desktop.u.GetWindowLongW(pet.desktop.hwnd(),-20)&0x20
        x,y=pet.desktop.clamp(999999,-999999,306,258)
        l,t,r,b=pet.desktop.work_area(x,y,306,258)
        assert l<=x<=r-306 and t<=y<=b-258
        pet.open_settings(); pet.root.update_idletasks()
        assert pet.settings_window.winfo_exists()
        pet.settings_window.destroy()
        pet.input.poll=lambda now:Frame({65},(185,348),(434,350),(False,False,False),True,False)
        pet.sample_input()
        pet.input.poll=lambda now:Frame(set(),(185,348),(434,350),(False,False,False),True,False)
        pet.sample_input()
        assert pet.latest_input.keys=={65},'A short press must remain visible between low-FPS frames'
        print('PASS: preferences, transition easing, instance recovery, click-through recovery, monitor clamping, settings UI')
    finally: pet.root.destroy()

if __name__=='__main__': check()
