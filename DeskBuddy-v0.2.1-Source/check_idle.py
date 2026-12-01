"""Boundary/state regression checks and a gallery rendered by the real UI."""
import ctypes
import runpy
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from animals import ANIMALS
from idle import ACTIONS, IdleController, IdleFrame
from input_state import Frame, IdleClock

ROOT=Path(__file__).resolve().parent

def check():
    c=IdleController()
    assert c.update(59.999,0).stage=='active'
    assert c.update(60,1)==IdleFrame('light',0,0)
    assert c.update(68,2)==IdleFrame('light',1,0)
    assert c.update(76,3)==IdleFrame('light',2,0)
    assert c.update(84,4)==IdleFrame('light',0,0)
    assert c.update(299.999,5).stage=='light'
    assert c.update(300,6).stage=='deep'
    assert c.update(900,7).stage=='deep'
    assert c.update(0,8)==IdleFrame('wake',0,0)
    assert c.update(0,8.9).stage=='wake'
    assert c.update(0,9.81).stage=='active'
    assert c.update(300,10).stage=='deep'
    assert c.update(0,11).stage=='wake'
    assert set(ACTIONS)==set(ANIMALS)
    assert len({a for sequence in ACTIONS.values() for a in sequence})==45
    assert IdleClock().seconds()>=0
    print('PASS: 60/300 second boundaries, 3-action loop, deep idle, wake duration, repeat wake, 45 distinct actions')
    ctypes.windll.user32.SetProcessDPIAware()
    settings=ROOT/'settings.json'
    saved=settings.read_bytes() if settings.exists() else None
    module=runpy.run_path(str(ROOT/'pet.pyw'))
    pet=module['Pet'](test_mode=True)
    still=Frame(set(),(185,348),(434,350),(False,False,False),False,False)
    pet.input.poll=lambda now:still
    pet.idle_seconds=lambda now:0
    stages=[IdleFrame('light',i,1) for i in range(3)]+[IdleFrame('deep',0,2),IdleFrame('wake',0,.4)]
    gallery=Image.new('RGB',(1250,9*240+65),'#eeeae1')
    d=ImageDraw.Draw(gallery)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',11)
    title=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
    for j,label in enumerate(('1 min · Little break','1 min · Side quest','1 min · One more thing','5 min · Off duty','Back to work')):
        d.text((j*250+125,28),label,font=title,fill='#343b39',anchor='mm')
    try:
        for row,(kind,(name,_,_)) in enumerate(ANIMALS.items()):
            pet.select_animal(kind)
            for col,state in enumerate(stages):
                pet.idle_controller.update=lambda seconds,now,state=state:state
                for _ in range(4): pet.tick()
                tile=pet.rendered.resize((245,207),Image.Resampling.LANCZOS)
                x,y=col*250+2,row*240+50
                gallery.paste(tile,(x,y),tile)
                d.text((x+122,y+207),ACTIONS[kind][col],font=font,fill='#343b39',anchor='mm')
                if col==0:
                    d.text((x+8,y+14),name.split(' · ')[0],font=font,fill='#343b39')
            # A wake animation must not take control away from a real first key.
            active=Frame({65},(100,355),(445,357),(True,False,False),True,True)
            pet.input.poll=lambda now:active
            pet.left[:]=[202.,329.]
            pet.right[:]=[326.,329.]
            pet.tick()
            assert pet.left[0]<202 and pet.right!=[326.,329.]
            pet.input.poll=lambda now:still
        gallery.save(ROOT/'media/idle-playbook.png')
        print('PASS: 45 animation poses render, all 9 animals immediately follow input while waking')
    finally:
        pet.root.destroy()
        if saved is None: settings.unlink(missing_ok=True)
        else: settings.write_bytes(saved)

if __name__=='__main__': check()
