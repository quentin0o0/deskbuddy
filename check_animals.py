"""Render and exercise every selectable animal without injecting OS input."""
import ctypes
import runpy
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageTk
from animals import ANIMALS
from input_state import Frame

ROOT=Path(__file__).resolve().parent

def check():
    ctypes.windll.user32.SetProcessDPIAware()
    settings=ROOT/'settings.json'
    original=settings.read_bytes() if settings.exists() else None
    module=runpy.run_path(str(ROOT/'pet.pyw'))
    pet=module['Pet'](test_mode=True)
    pet.idle_seconds=lambda now:0
    current=pet.animal
    gallery=Image.new('RGB',(1020,1020),'#eeeae1')
    d=ImageDraw.Draw(gallery)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',14)
    frames=[]
    try:
        assert len(ANIMALS)==9
        for i,(animal,(name,_,_)) in enumerate(ANIMALS.items()):
            pet.select_animal(animal)
            assert pet.animal_var.get()==animal
            assert pet.root.title()==name
            idle=Frame(set(),(185,348),(434,350),(False,False,False),False,False)
            pet.input.poll=lambda now:idle
            pet.left[:]=[202.,329.]
            pet.right[:]=[326.,329.]
            pet.tick()
            preview=pet.rendered.resize((306,258),Image.Resampling.LANCZOS)
            frames.append(preview.tobytes())
            x=(i%3)*340+17
            y=(i//3)*340+12
            gallery.paste(preview,(x,y),preview)
            d.text((x+153,y+280),name,font=font,anchor='mm',fill='#343b39')
            # Each skin must retain the two independent input channels.
            active=Frame({65},(100,355),(445,357),(True,False,False),True,True)
            pet.input.poll=lambda now:active
            pet.tick()
            assert pet.left[0]<202 and pet.right!=[326.,329.]
            rgb=ImageTk.getimage(pet.photo).convert('RGB')
            assert all((r,g,b)==(237,0,237) or not(r>100 and b>100 and g<60)
                       for r,g,b in rgb.get_flattened_data()),animal
        assert len(set(frames))==9
        gallery.save(ROOT/'media/meet-the-crew.png')
        pet.select_animal(current)
        print('PASS: all 9 unique skins, menu selection, title, simultaneous inputs, clean transparency')
    finally:
        pet.root.destroy()
        if original is None:
            settings.unlink(missing_ok=True)
        else:
            settings.write_bytes(original)

if __name__=='__main__':
    check()
