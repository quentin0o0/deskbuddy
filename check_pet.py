"""Focused local checks; uses fake input, never injects system keystrokes."""
import ctypes
import runpy
from pathlib import Path
from PIL import ImageTk
from input_state import InputState, key_layout

class FakeAPI:
    down = set()
    position = (100,100)
    def GetAsyncKeyState(self,vk):
        return 0x8000 if vk in self.down else 0
    def GetCursorPos(self,p):
        p._obj.x,p._obj.y = self.position
        return 1

def check():
    state=InputState()
    api=FakeAPI()
    state.api=api
    state.poll(0)
    api.down={65,1}
    api.position=(130,120)
    frame=state.poll(.1)
    assert frame.typing and frame.moving and frame.buttons[0]
    box=next(box for _,vk,box in key_layout() if vk==65)
    assert frame.target==((box[0]+box[2])/2,(box[1]+box[3])/2)
    assert frame.mouse[0]>434 and frame.mouse[1]>350
    api.down={65,66,1}
    api.position=(80,70)
    frame=state.poll(.2)
    box=next(box for _,vk,box in key_layout() if vk==66)
    assert frame.keys=={65,66}
    assert frame.target==((box[0]+box[2])/2,(box[1]+box[3])/2)
    assert frame.mouse[0]<434 and frame.mouse[1]<350
    api.down=set()
    frame=state.poll(1)
    assert not frame.typing and not frame.moving and not any(frame.buttons)
    assert not state.key_times
    module=runpy.run_path(str(Path(__file__).with_name('pet.pyw')))
    targets=module['paw_targets']
    point=module['keyboard_point']
    mouse_point=module['mouse_point']
    from input_state import Frame
    idle=Frame(set(),(185,348),(434,350),(False,False,False),False,False)
    assert targets(idle)==((202,329),(326,329))
    idle.typing=True
    assert point(idle.target) in targets(idle)
    idle.moving=True
    assert targets(idle)==((76,350),point(idle.target))
    idle.moving=False
    idle.buttons=(True,False,False)
    assert targets(idle)[0]==(76,350)
    # Real up/down/left/right become the facing animal's forward/back/left/right.
    for raw,expected in [((434,340),(76,360)),((434,360),(76,340)),
                         ((424,350),(86,350)),((444,350),(66,350))]:
        idle.mouse=raw
        assert mouse_point(raw)==expected
        assert targets(idle)[0]==expected
    # Space is nearest the cat; function row is nearest the viewer.
    assert point((200,390))[1]<point((200,315))[1]
    pet=module['Pet'](test_mode=True)
    pet.idle_seconds=lambda now:0
    pet.tick()
    pet.root.update_idletasks()
    assert pet.photo.width()==306
    # The colorkey may only appear as exact background, never as a fringe.
    rgb=ImageTk.getimage(pet.photo).convert('RGB')
    assert all((r,g,b)==(237,0,237) or not(r>100 and b>100 and g<60)
               for r,g,b in rgb.get_flattened_data())
    pet.rendered.resize((306,258)).save(Path(__file__).with_name('preview.png'))
    pet.resize(.75)
    pet.tick()
    pet.root.update_idletasks()
    assert pet.photo.width()==382
    pet.root.destroy()
    print('PASS: simultaneous inputs, latest key, mouse directions, release, no history, UI render, resize')

if __name__=='__main__':
    ctypes.windll.user32.SetProcessDPIAware()
    check()
