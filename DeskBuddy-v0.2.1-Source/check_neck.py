"""Check moving head attachments and render a real two-animal motion preview."""
import ctypes
import runpy
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from idle import IdleFrame,choreography
from input_state import Frame

ROOT=Path(__file__).resolve().parent

def check():
    ctypes.windll.user32.SetProcessDPIAware()
    settings=ROOT/'settings.json'
    saved=settings.read_bytes() if settings.exists() else None
    module=runpy.run_path(str(ROOT/'pet.pyw'))
    pet=module['Pet'](test_mode=True)
    scale=module['S']
    still=Frame(set(),(185,348),(434,350),(False,False,False),False,False)
    pet.input.poll=lambda now:still
    pet.idle_seconds=lambda now:0
    sequences=[]
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
    try:
        for kind in ('fox','red_panda'):
            pet.select_animal(kind)
            # The independently painted head must contain no shoulder/arm pixels.
            assert pet.rest_head.getpixel((180*scale,255*scale))[3]==0
            assert pet.rest_body.getpixel((249*scale,257*scale))[3]==255
            frames=[]
            states=[IdleFrame('light',1,i/8) for i in range(32)]
            states += [IdleFrame('deep',0,2),IdleFrame('wake',0,.4)]
            for state in states:
                pet.idle_controller.update=lambda seconds,now,state=state:state
                pet.tick()
                pose=choreography(kind,state)
                # Inspect a broad continuous band from the shoulders to the
                # moving head attachment, including both rotation extremes.
                for step in range(21):
                    t=step/20
                    x=249+pose.dx*t
                    y=(257+pose.body_y)*(1-t)+(231+pose.dy)*t
                    for dx in (-18,0,18):
                        assert pet.rendered.getpixel((round((x+dx)*scale),round(y*scale)))[3]>=250,(kind,state)
                if len(frames)<32:
                    frames.append(pet.rendered.resize((306,258),Image.Resampling.LANCZOS))
            sequences.append(frames)
        animation=[]
        for i in range(32):
            board=Image.new('RGB',(640,302),'#eeeae1')
            for col in range(2):
                tile=sequences[col][i]
                board.paste(tile,(col*320+7,0),tile)
            d=ImageDraw.Draw(board)
            d.text((160,278),'Fox',font=font,anchor='mm',fill='#343b39')
            d.text((480,278),'Red Panda',font=font,anchor='mm',fill='#343b39')
            animation.append(board)
        animation[0].save(ROOT/'media/head-turn-preview.gif',save_all=True,
                          append_images=animation[1:],duration=125,loop=0)
        print('PASS: clean head/body separation; neck coverage at 34 poses per animal; motion preview rendered')
    finally:
        pet.root.destroy()
        if saved is None: settings.unlink(missing_ok=True)
        else: settings.write_bytes(saved)

if __name__=='__main__': check()
