"""A small, locally rendered black cat with independently animated paws."""
import ctypes
import math
import time
import tkinter as tk
import os
import sys
import shutil
import json
from animals import ANIMALS, draw_animal, eyes, draw_joint_body, draw_joint_head, work_expression
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent / "vendor"))
import queue
from tkinter import messagebox
from preferences import app_dir, load, save
from desktop import Desktop, Instance, startup_enabled, set_startup
from PIL import Image, ImageDraw, ImageFont, ImageTk, ImageChops
from input_state import InputState, IdleClock, key_layout
from idle import IdleController, PoseBlender, choreography, closed_eyes, props

W,H,S = 510,430,1
BG = '#ed00ed'
DEFAULT_SCALE = .60

def keyboard_point(point):
    """Rotate the keyboard toward the cat, then project its tabletop plane."""
    x,y=point
    u=(402-x)/360
    v=(403-y)/103
    return (270+(u-.5)*(248+v*56),306+v*88)

def mouse_point(point):
    """The animal faces the user: rotate input deltas 180 degrees."""
    return (76-(point[0]-434),350-(point[1]-350))

def paw_targets(frame):
    left_rest,right_rest=(202,329),(326,329)
    key=keyboard_point(frame.target)
    mouse=mouse_point(frame.mouse)
    using_mouse=frame.moving or any(frame.buttons)
    if using_mouse:
        return mouse,key if frame.typing else right_rest
    if frame.typing:
        return (key,right_rest) if key[0]<270 else (left_rest,key)
    return left_rest,right_rest

def window_image(image,size):
    # Resample real alpha, never the color key. Binary coverage avoids Tk
    # blending partially transparent edge pixels with its magenta background.
    image=image.resize(size,Image.Resampling.LANCZOS)
    result=Image.new('RGB',size,BG)
    mask=image.getchannel('A').point(lambda a:255 if a>=128 else 0)
    result.paste(image.convert('RGB'),(0,0),mask)
    return result

class Painter:
    def __init__(self, image):
        self.image = image
        self.d = ImageDraw.Draw(image)
    def xy(self, box):
        return tuple(round(n*S) for n in box)
    def ellipse(self, box, fill, outline=None, width=1):
        self.d.ellipse(self.xy(box),fill,outline,width*S)
    def line(self, pts, fill, width=1):
        self.d.line([self.xy(p) for p in pts],fill,width*S,joint='curve')
    def poly(self, pts, fill):
        self.d.polygon([self.xy(p) for p in pts],fill)
    def round(self, box, radius, fill, outline=None, width=1):
        self.d.rounded_rectangle(self.xy(box),radius*S,fill,outline,width*S)

class Pet:
    def __init__(self,test_mode=False):
        self.test_mode=test_mode
        self.tray_ready=False
        self.hidden=False
        self.auto_hidden=False
        self.instance=None
        self.settings_window=None
        self.last_tick=None
        self.tick_job=None
        self.latest_input=None
        self.input_flash=set()
        self.flash_until=0.
        self.render_ms=0.
        self.pose_blender=PoseBlender()
        self.prefs={} if test_mode else load(app_dir()/"settings.json")
        self.scale=self.prefs.get("scale",DEFAULT_SCALE)
        if not isinstance(self.scale,(int,float)) or self.scale not in (.45,.60,.75,.80): self.scale=DEFAULT_SCALE
        self.desktop=None
        try:
            self.root = tk.Tk()
        except tk.TclError:
            # Some Windows Tcl builds fail with a non-ASCII Python install path.
            # Keep the bundled standard library at an ASCII workspace path.
            runtime = Path(__file__).resolve().parent / 'runtime' / 'tcl'
            source = Path(sys.executable).parent / 'tcl'
            shutil.copytree(source, runtime, dirs_exist_ok=True)
            os.environ['TCL_LIBRARY'] = str(runtime / 'tcl8.6')
            os.environ['TK_LIBRARY'] = str(runtime / 'tk8.6')
            self.root = tk.Tk()
        self.root.title('DeskBuddy · Black Cat')
        self.root.overrideredirect(True)
        self.root.configure(bg=BG)
        self.root.attributes('-transparentcolor',BG)
        self.root.attributes('-topmost',True)
        width,height=int(W*self.scale),int(H*self.scale)
        self.root.geometry(f'{width}x{height}+{self.root.winfo_screenwidth()-width-35}+{self.root.winfo_screenheight()-height-65}')
        self.desktop=Desktop(self.root)
        position=self.prefs.get('position')
        if isinstance(position,list) and len(position)==2 and all(isinstance(v,int) for v in position):
            x,y=self.desktop.clamp(*position,width,height)
            self.root.update_idletasks()
            self.desktop.place(x,y)
        self.canvas = tk.Canvas(self.root,width=width,height=height,bg=BG,highlightthickness=0)
        self.canvas.pack()
        self.item = self.canvas.create_image(0,0,anchor='nw')
        self.settings_path=app_dir()/'settings.json'
        self.animal=self.prefs.get('animal','cat')
        if not isinstance(self.animal,str) or self.animal not in ANIMALS: self.animal='cat'
        self.input = InputState()
        self.left = [202.,329.]
        self.right = [326.,329.]
        self.idle_clock=IdleClock()
        self.idle_controller=IdleController()
        self.idle_preview=None
        self.start = time.monotonic()
        self.demo_until = 0
        self.drag = None
        self.canvas.bind('<ButtonPress-1>',self.begin_drag)
        self.canvas.bind('<B1-Motion>',self.drag_to)
        self.canvas.bind('<ButtonRelease-1>',self.end_drag)
        self.canvas.bind('<Button-3>',self.popup)
        self.menu = tk.Menu(self.root,tearoff=False)
        self.menu.add_command(label='DeskBuddy · Drag me to move',state='disabled')
        self.animal_var=tk.StringVar(value=self.animal)
        animal_menu=tk.Menu(self.menu,tearoff=False)
        for animal,(name,_,_) in ANIMALS.items():
            animal_menu.add_radiobutton(label=name,variable=self.animal_var,value=animal,
                                        command=lambda a=animal:self.select_animal(a))
        self.menu.add_cascade(label='Meet the crew (9 buddies)',menu=animal_menu)
        self.menu.add_command(label='Try work mode (8 seconds)',command=self.demo)
        self.menu.add_command(label='Preview breaks and wake-up (32 seconds)',command=self.preview_idle)
        self.menu.add_separator()
        for label,scale in [('Tiny · 45%',.45),('Cozy · 60%',.60),('Roomy · 80%',.80)]:
            self.menu.add_command(label=label,command=lambda s=scale:self.resize(s))
        self.menu.add_separator()
        self.menu.add_command(label='Settings',command=self.open_settings)
        self.menu.add_command(label='Hide (Ctrl+Alt+H to return)',command=self.toggle_hidden)
        self.menu.add_command(label='Quit DeskBuddy',command=self.close)
        font_path = Path('C:/Windows/Fonts/consola.ttf')
        self.font = ImageFont.truetype(str(font_path),6*S) if font_path.exists() else ImageFont.load_default()
        self.root.title(ANIMALS[self.animal][0])
        self.base = self.make_base()
        self.tick()
        self.root.after(150,self.show)
        self.root.protocol('WM_DELETE_WINDOW',self.close)
        if not test_mode:
            try:
                self.desktop.tray(self.character.crop((125*S,25*S,375*S,245*S)))
                self.tray_ready=True
            except (ImportError,OSError) as error:
                # Hotkey recovery remains available even without the tray backend.
                self.root.after(400,lambda error=error:messagebox.showwarning('Tray unavailable',str(error),parent=self.root))
            self.root.after(100,self.heartbeat)
            self.root.after(16,self.sample_input)

    def select_animal(self,animal):
        if animal not in ANIMALS:
            return
        self.idle_preview=None
        self.idle_controller=IdleController()
        self.animal=animal
        self.animal_var.set(animal)
        self.root.title(ANIMALS[animal][0])
        self.base=self.make_base()
        self.save_preferences()

    def save_preferences(self):
        if self.test_mode: return
        self.prefs.update(animal=self.animal,scale=self.scale,
                          position=list(self.desktop.position()))
        save(self.settings_path,self.prefs)

    def end_drag(self,event=None):
        self.drag=None
        self.keep_visible()
        self.save_preferences()

    def keep_visible(self):
        w,h=int(W*self.scale),int(H*self.scale)
        x,y=self.desktop.clamp(*self.desktop.position(),w,h)
        self.root.geometry(f'{w}x{h}')
        self.root.update_idletasks()
        self.desktop.place(x,y)

    def toggle_hidden(self):
        self.hidden=not self.hidden
        self.update_visibility()

    def recover(self):
        self.hidden=False
        self.prefs['passthrough']=False
        self.desktop.styles(False)
        self.keep_visible()
        self.update_visibility()
        self.save_preferences()

    def update_visibility(self):
        self.desktop.u.ShowWindow(self.desktop.hwnd(),0 if self.hidden or self.auto_hidden else 4)

    def heartbeat(self):
        while True:
            try: action=self.desktop.queue.get_nowait()
            except queue.Empty: break
            if action=='quit': self.close(); return
            if action=='visibility': self.toggle_hidden()
            if action=='recover': self.recover()
            if action=='settings': self.open_settings()
        if self.desktop.hotkey(): self.toggle_hidden()
        if self.instance and self.instance.requested(): self.recover()
        auto=self.prefs.get('hide_fullscreen',True) and self.desktop.fullscreen()
        if auto!=self.auto_hidden:
            self.auto_hidden=auto
            self.update_visibility()
        self.root.after(100,self.heartbeat)

    def sample_input(self):
        # Sample independently of idle animation FPS, so a resting pet still
        # responds to the first short key press without waiting 250 ms.
        now=time.monotonic()
        frame=self.input.poll(now)
        if frame.keys:
            self.input_flash=set(frame.keys)
            self.flash_until=now+.075
        elif now<self.flash_until:
            frame.keys=set(self.input_flash)
        else:
            self.input_flash.clear()
        self.latest_input=frame
        if (frame.typing or frame.moving) and not (self.hidden or self.auto_hidden):
            if self.last_tick is None or now-self.last_tick>=1/30:
                if self.tick_job:
                    self.root.after_cancel(self.tick_job)
                self.tick()
        self.root.after(16,self.sample_input)

    def open_settings(self):
        if self.settings_window and self.settings_window.winfo_exists():
            self.settings_window.lift(); return
        win=tk.Toplevel(self.root)
        self.settings_window=win
        win.title('DeskBuddy · Settings')
        win.configure(bg='#f3f0e8')
        win.resizable(False,False)
        win.attributes('-topmost',True)
        tk.Label(win,text='Make yourself at home',font=('Segoe UI',16,'bold'),bg='#f3f0e8',fg='#303b35').pack(anchor='w',padx=24,pady=(20,12))
        tk.Label(win,text='Hide / show: Ctrl + Alt + H, or use the system tray.',bg='#f3f0e8',fg='#59635c').pack(anchor='w',padx=24,pady=(0,12))
        def option(label,key,default=False):
            var=tk.BooleanVar(value=self.prefs.get(key,default))
            def changed():
                self.prefs[key]=var.get()
                self.desktop.styles(self.prefs.get('passthrough',False))
                self.save_preferences()
            tk.Checkbutton(win,text=label,variable=var,command=changed,bg='#f3f0e8',activebackground='#f3f0e8',font=('Segoe UI',10)).pack(anchor='w',padx=20,pady=4)
        option('Lock position','locked')
        option('Let clicks pass through (recover from tray)','passthrough')
        option('Hide for full-screen apps on this monitor','hide_fullscreen',True)
        option('Power saver (lower animation frame rate)','eco')
        startup=tk.BooleanVar(value=startup_enabled())
        def change_startup():
            try: set_startup(startup.get())
            except OSError as error:
                startup.set(not startup.get())
                messagebox.showerror('Could not change startup setting',str(error),parent=win)
        tk.Checkbutton(win,text='Launch at Windows sign-in (off by default)',variable=startup,command=change_startup,bg='#f3f0e8',activebackground='#f3f0e8',font=('Segoe UI',10)).pack(anchor='w',padx=20,pady=4)
        tk.Label(win,text='Input stays local. No typed text is saved. No network access.\nPreferences live in settings.json next to the app.',justify='left',bg='#f3f0e8',fg='#667166').pack(anchor='w',padx=24,pady=16)
        tk.Button(win,text='Done',command=win.destroy,width=12).pack(anchor='e',padx=24,pady=(0,20))

    def close(self):
        self.save_preferences()
        self.desktop.stop()
        self.root.destroy()

    def show(self):
        self.desktop.styles(self.prefs.get('passthrough',False))
        self.update_visibility()

    def begin_drag(self,e):
        if self.prefs.get('locked',False): return
        x,y=self.desktop.position()
        self.drag = (e.x_root-x,e.y_root-y)
    def drag_to(self,e):
        if self.drag:
            self.desktop.place(e.x_root-self.drag[0],e.y_root-self.drag[1])
    def popup(self,e):
        try:
            self.menu.tk_popup(e.x_root,e.y_root)
        finally:
            self.menu.grab_release()
    def resize(self,s):
        self.scale=s
        self.root.geometry(f'{int(W*s)}x{int(H*s)}')
        self.canvas.configure(width=int(W*s),height=int(H*s))
        self.keep_visible()
        self.save_preferences()
    def demo(self):
        self.demo_until=time.monotonic()+8

    def preview_idle(self):
        self.idle_preview=time.monotonic()
        self.idle_controller=IdleController()

    def idle_seconds(self,now):
        if self.test_mode: return 0.
        if self.idle_preview is not None:
            age=now-self.idle_preview
            if age<24:
                return 60+age
            if age<30:
                return 300+age-24
            if age<32:
                return 0
            self.idle_preview=None
        return self.idle_clock.seconds()

    def make_base(self):
        image=Image.new('RGBA',(W*S,H*S),(0,0,0,0))
        p=Painter(image)
        draw_animal(p,self.animal)
        self.character=image.copy()
        self.jointed=True
        self.rest_body=Image.new('RGBA',image.size,(0,0,0,0))
        self.rest_head=Image.new('RGBA',image.size,(0,0,0,0))
        draw_joint_body(Painter(self.rest_body),self.animal)
        self.body_without_tail=Image.new('RGBA',image.size,(0,0,0,0))
        draw_joint_body(Painter(self.body_without_tail),self.animal,include_tail=False)
        draw_joint_head(Painter(self.rest_head),self.animal)
        image=Image.new('RGBA',(W*S,H*S),(0,0,0,0))
        p=Painter(image)
        # Low mechanical keyboard and mouse mat.
        p.poly([(143,309),(397,309),(427,401),(113,401)],'#161923')
        p.poly([(143,300),(397,300),(427,393),(113,393)],'#555a6b')
        p.poly([(149,305),(391,305),(419,387),(121,387)],'#2c303e')
        for label,vk,box in key_layout():
            self.draw_key(p,label,box)
        p.poly([(42,309),(103,309),(113,393),(29,393)],'#343846')
        p.poly([(46,315),(99,315),(107,387),(35,387)],'#3e4352')
        return image

    def draw_key(self,p,label,box,active=False):
        x1,y1,x2,y2=box
        p.poly([keyboard_point(pt) for pt in [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]],
               '#e3bc74' if active else '#a4adbb')
        center=keyboard_point(((x1+x2)/2,(y1+y2)/2))
        stamp=Image.new('RGBA',(80,22),(0,0,0,0))
        ImageDraw.Draw(stamp).text((40,11),label,font=self.font,fill='#303747',anchor='mm')
        stamp=stamp.rotate(180)
        p.image.alpha_composite(stamp,(round(center[0]*S)-40,round(center[1]*S)-11))

    def label(self,p,text,box,color):
        p.d.text(((box[0]+box[2])*S/2,(box[1]+box[3])*S/2-1),text,font=self.font,fill=color,anchor='mm')

    def arm(self,p,start,end,pressed=False):
        mid=((start[0]+end[0])*.5-7,(start[1]+end[1])*.5+9)
        fur,outline=ANIMALS[self.animal][1:]
        p.line([start,mid,end],outline,32)
        p.line([(start[0]-2,start[1]),(mid[0]-2,mid[1]),(end[0]-2,end[1])],fur,25)
        x,y=end
        y+=2 if pressed else 0
        p.ellipse((x-19,y-12,x+19,y+13),outline)
        p.ellipse((x-16,y-12,x+16,y+8),fur)
        for dx in (-7,1,9):
            p.line([(x+dx,y+3),(x+dx,y+8)],outline,1)

    def tick(self):
        now=time.monotonic()
        if (self.hidden or self.auto_hidden) and not self.test_mode:
            self.tick_job=self.root.after(200,self.tick)
            return
        self.last_tick=now
        t=now-self.start
        f=self.latest_input if self.latest_input is not None and not self.test_mode else self.input.poll(now)
        if self.idle_preview is not None and (f.keys or
                (now-self.idle_preview>.6 and (f.moving or any(f.buttons)))):
            self.idle_preview=None
        if now<self.demo_until:
            box=key_layout()[14+int(t*6)%40]
            f.keys={box[1]}
            f.target=((box[2][0]+box[2][2])/2,(box[2][1]+box[2][3])/2)
            f.typing=True
            f.mouse=(434+math.sin(t*3)*16,350+math.cos(t*2)*12)
            f.buttons=(int(t*5)%3==0,False,False)
            f.moving=True
        idle_seconds=0 if now<self.demo_until else self.idle_seconds(now)
        idle_frame=self.idle_controller.update(idle_seconds,now)
        pose=choreography(self.animal,idle_frame)
        if idle_frame.stage=='active':
            tempo=1 if self.animal=='capybara' else 16
            amplitude=.3 if self.animal=='capybara' else 2.5
            pose.dy+=math.sin(t*tempo)*amplitude*f.energy
        if not self.test_mode:
            pose=self.pose_blender.sample(pose,now)
        left_target,right_target=paw_targets(f)
        if idle_frame.stage in ('light','deep'):
            left_target,right_target=pose.left,pose.right
        elif idle_frame.stage=='wake':
            # Input remains live throughout waking; idle hands perform the
            # species-specific return gesture without dropping the first key.
            if not f.typing and not f.moving and not any(f.buttons):
                left_target,right_target=pose.left,pose.right
        for i in range(2):
            self.left[i]+=(left_target[i]-self.left[i])*.58
            self.right[i]+=(right_target[i]-self.right[i])*.58
        character=(self.rest_head if self.jointed else self.character).copy()
        p=Painter(character)
        if pose.closed:
            closed_eyes(p,self.animal)
        elif self.animal=='cat':
            # Eyes track mouse gently and blink periodically.
            blink=t%5.4>5.08
            for x in (205,293):
                if blink:
                    p.line([(x-23,145),(x,149),(x+23,145)],'#c4d58a',3)
                else:
                    p.ellipse((x-26,125,x+26,161),'#bdce83')
                    p.ellipse((x-20,128,x+21,158),'#deE6a6')
                    dx=(f.mouse[0]-434)*.17
                    p.ellipse((x-5+dx,127,x+5+dx,159),'#151b23')
                    p.ellipse((x+5,130,x+10,135),'#ffffff')
        else:
            eyes(p,self.animal,t,f.mouse)
        if idle_frame.stage in ('active','wake'):
            work_expression(p,self.animal,f.energy,t)
        props(p,self.animal,idle_frame,pose,part='head' if self.jointed else 'all')
        # Move only the animal. The keyboard and mouse stay on the desktop.
        image=Image.new('RGBA',character.size,(0,0,0,0))
        # A continuous neck joins the shoulder root to the moving head
        # attachment. Collar, muzzle and ears use this same head transform.
        neck=Painter(image)
        fur=ANIMALS[self.animal][1]
        root=(249,257+pose.body_y)
        tip=(249+pose.dx,231+pose.dy)
        neck.line([root,tip],fur,72)
        for x,y in (root,tip):
            neck.ellipse((x-36,y-30,x+36,y+30),fur)
        # Body fur occludes the lower neck so the connector cannot paint
        # over the lighter belly patch as the head turns.
        wrapped=(self.animal=='red_panda' and (idle_frame.stage in ('deep','wake') or
                  idle_frame.stage=='light' and idle_frame.action==0) or
                 self.animal=='fox' and (idle_frame.stage=='deep' or
                  idle_frame.stage=='light' and idle_frame.action==2))
        body_layer=self.body_without_tail if wrapped else self.rest_body
        image.alpha_composite(body_layer,(0,round(pose.body_y*S)))
        props(Painter(image),self.animal,idle_frame,pose,part='body')
        # Rotate only the head's local region, keeping the neck pivot fixed.
        head=character.crop((90*S,0,420*S,340*S))
        if abs(pose.angle)>.01:
            head=head.rotate(pose.angle,Image.Resampling.BICUBIC,
                             center=(159*S,232*S))
        image.alpha_composite(head,(round((90+pose.dx)*S),round(pose.dy*S)))
        image.alpha_composite(self.base)
        p=Painter(image)
        for label,vk,box in key_layout():
            if vk in f.keys:
                self.draw_key(p,label,box,True)
        mx,my=mouse_point(f.mouse)
        p.ellipse((mx-21,my-30,mx+21,my+29),'#1a1e29')
        p.round((mx-19,my-31,mx+19,my+23),17,'#949eaf')
        p.line([(mx,my+29),(mx,my+7)],'#424a5b',1)
        if f.buttons[0]:
            p.round((mx+2,my+10,mx+16,my+26),4,'#e3bc74')
        if f.buttons[1]:
            p.round((mx-16,my+10,mx-2,my+26),4,'#e3bc74')
        p.round((mx-3,my+12,mx+3,my+22),2,'#454e61')
        using_mouse=f.moving or any(f.buttons)
        self.arm(p,(181,249+pose.body_y),self.left,any(f.buttons) if using_mouse else f.typing and left_target[0]<270)
        self.arm(p,(319,249+pose.body_y),self.right,f.typing and (using_mouse or right_target[0]>=270))
        props(p,self.animal,idle_frame,pose,front=True)
        if f.typing:
            x,y=keyboard_point(f.target)
            for dx in (-12,12):
                p.line([(x+dx,y-18),(x+dx*1.4,y-25)],'#e3bc74',2)
        self.rendered=image
        final=window_image(image,(int(W*self.scale),int(H*self.scale)))
        self.photo=ImageTk.PhotoImage(final)
        self.canvas.itemconfigure(self.item,image=self.photo)
        self.render_ms=(time.monotonic()-now)*1000
        fps=30 if f.typing or f.moving or idle_frame.stage=='wake' else 4
        if idle_frame.stage=='light': fps=12
        if idle_frame.stage=='deep': fps=8
        if self.prefs.get('eco',False): fps=min(fps,12)
        self.tick_job=self.root.after(max(5,round(1000/fps-self.render_ms)),self.tick)

def main():
    ctypes.windll.user32.SetProcessDPIAware()
    if '--desktop-test' in sys.argv:
        pet=Pet()
        def finish():
            result={'tray_visible':bool(pet.desktop.icon and pet.desktop.icon.visible),
                    'window_visible':bool(ctypes.windll.user32.IsWindowVisible(pet.desktop.hwnd())),
                    'settings_available':True}
            (app_dir()/'desktop-test.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
            pet.close()
        pet.root.after(2000,finish)
        pet.root.mainloop()
        return
    if '--self-test' in sys.argv:
        result={'ok':False}
        try:
            pet=Pet(test_mode=True)
            for animal in ANIMALS:
                pet.select_animal(animal)
                pet.tick()
                pet.root.update_idletasks()
            result={'ok':True,'animals':len(ANIMALS),'size':[pet.photo.width(),pet.photo.height()]}
            pet.root.destroy()
        except Exception:
            import traceback
            result['error']=traceback.format_exc()
        (app_dir()/'self-test.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        return
    instance=Instance()
    try:
        if instance.existing: return
        pet=Pet()
        pet.instance=instance
        pet.root.mainloop()
    finally:
        instance.close()

if __name__=='__main__': main()
