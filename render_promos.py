"""Short vertical previews from the actual renderer, using simulated input."""
import runpy
import sys
import subprocess
import time
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from input_state import Frame,key_layout
from idle import IdleFrame

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'media-tools'))
import imageio_ffmpeg

def render():
    output=ROOT/'release-materials'
    output.mkdir(exist_ok=True)
    m=runpy.run_path(str(ROOT/'pet.pyw'))
    # Offline export uses a denser canvas than the small desktop window.
    m['Pet'].__init__.__globals__['S']=2
    pet=m['Pet'](test_mode=True)
    pet.idle_seconds=lambda now:0
    title_font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',44)
    body_font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',26)
    small_font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
    plans=[('01-cat-working','cat','我赶稿，猫也加班','typing'),
           ('02-capybara-rest','capybara','我离开，它提前退休','idle'),
           ('03-redpanda-return','red_panda','回来时，抓到一只摸鱼搭子','return')]
    try:
        for filename,animal,title,mode in plans:
            pet.select_animal(animal)
            pet.left[:]=[202.,329.];pet.right[:]=[326.,329.]
            args=[imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-f','rawvideo',
                  '-pixel_format','rgb24','-video_size','720x1280','-framerate','12',
                  '-i','pipe:0','-an','-c:v','libx264','-preset','fast','-crf','20',
                  '-pix_fmt','yuv420p','-movflags','+faststart',str(output/(filename+'.mp4'))]
            encoder=subprocess.Popen(args,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
            try:
                for i in range(144):
                    t=i/12
                    state=IdleFrame()
                    f=Frame(set(),(185,348),(434,350),(False,False,False),False,False)
                    if mode=='typing' or mode=='return' and t>=8:
                        key=key_layout()[28+int(t*7)%24]
                        box=key[2]
                        f=Frame({key[1]},((box[0]+box[2])/2,(box[1]+box[3])/2),
                                (434+(i%20-10),350+(i%12-6)),(i%9==0,False,False),True,True,.9)
                    if mode=='typing': label='你打字，它敲键盘；你动鼠标，它也跟着忙。'
                    elif mode=='idle':
                        if t<6:
                            state=IdleFrame('light',int(t//2)%3,(t%2)*2)
                            label='闲置 1 分钟：嚼草、动耳朵、慢慢转头。'
                        else:
                            state=IdleFrame('deep',0,t-6)
                            label='闲置 5 分钟：闭目养神，继续保持淡定。'
                    else:
                        if t<4: state=IdleFrame('light',2,t); label='你不在时，先偷偷放松一下。'
                        elif t<8: state=IdleFrame('deep',0,t-4); label='等了很久，抱着大尾巴睡着了。'
                        elif t<9.8: state=IdleFrame('wake',0,(t-8)/1.8); label='你回来，它抖抖毛，马上接着工作。'
                        else: label='第一下按键就响应，不用等它醒完。'
                    pet.input.poll=lambda now,f=f:f
                    pet.idle_controller.update=lambda seconds,now,state=state:state
                    pet.start=time.monotonic()-t
                    pet.tick()
                    board=Image.new('RGB',(720,1280),'#eeeae1')
                    d=ImageDraw.Draw(board)
                    d.text((56,92),'桌宠搭子 / WINDOWS',font=small_font,fill='#687567')
                    d.text((56,154),title,font=title_font,fill='#283b30')
                    tile=pet.rendered.resize((700,590),Image.Resampling.LANCZOS)
                    board.paste(tile,(10,300),tile)
                    # Wrap the single caption into comfortably readable lines.
                    for line,text in enumerate([label[j:j+20] for j in range(0,len(label),20)]):
                        d.text((56,950+line*43),text,font=body_font,fill='#35483b')
                    d.text((56,1114),'9 位动物伙伴 · 离线运行 · 键鼠联动',font=small_font,fill='#687567')
                    d.text((56,1160),'输入为演示回放；待机过程已加速展示。',font=small_font,fill='#687567')
                    encoder.stdin.write(board.tobytes())
                    if i==48: board.save(output/(filename+'-cover.png'))
                encoder.stdin.close()
                error=encoder.stderr.read().decode(errors='replace')
                if encoder.wait()!=0: raise RuntimeError(error)
            finally:
                if encoder.poll() is None: encoder.terminate();encoder.wait()
            print('Rendered',filename,flush=True)
    finally: pet.root.destroy()

if __name__=='__main__': render()
