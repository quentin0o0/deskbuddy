"""Time-based animal choreography. No timers or operating-system input here."""
from dataclasses import dataclass, fields
import math
from animals import red_tail, soft_shape

# Three light-idle actions, one deep-idle posture, one wake-up sequence.
ACTIONS = {'cat': ('Serial yawns', 'Paw polish', 'Big stretch', 'Paws tucked. Lights out.', 'Startle, stretch, back to keys'), 'panda': ('Bamboo snack', 'Leaf inspection', 'Belly scratch', 'Hug bamboo. Doze off.', 'Catch falling bamboo'), 'red_panda': ('Tail grooming', 'Lookout duty', 'Peekaboo', 'Fluff ball mode', 'Peek out. Shake the fluff.'), 'rabbit': ('Nose wiggles', 'Ear grooming', 'Foot taps', 'Loaf mode', 'Lift ears. Shake. Ready.'), 'corgi': ('Happy panting', 'Tiny tail wags', 'Neck scratch', 'Chin down. Legs out.', 'Ears up. Head tilt. Ready.'), 'capybara': ('Slow grass snack', 'Little ear flicks', 'Unhurried head turns', 'Zen break', 'Nose twitch. Slow return.'), 'otter': ('Cheek scrub', 'Pebble flips', 'Belly grooming', 'Cuddle the pebble', 'Protect pebble. Sit up.'), 'fox': ('Listening ears', 'Curious head tilt', 'Tail tickles nose', 'Tail over nose', 'Ears forward. Back on duty.'), 'frog': ('Throat pulses', 'Blink and swallow', 'Leg stretches', 'Low and quiet', 'Eyes open. Legs tucked.')}

@dataclass(frozen=True)
class IdleFrame:
    stage: str = 'active'
    action: int = 0
    phase: float = 0.

class IdleController:
    def __init__(self):
        self.previous = 'active'
        self.wake_start = None

    def update(self,idle_seconds,now):
        if idle_seconds>=300:
            self.previous='deep'
            self.wake_start=None
            return IdleFrame('deep',0,idle_seconds-300)
        if self.previous=='deep':
            self.wake_start=now
        if self.wake_start is not None and now-self.wake_start<1.8:
            self.previous='wake'
            return IdleFrame('wake',0,(now-self.wake_start)/1.8)
        self.wake_start=None
        if idle_seconds>=60:
            self.previous='light'
            age=idle_seconds-60
            return IdleFrame('light',int(age//8)%3,age%8)
        self.previous='active'
        return IdleFrame()

@dataclass
class Pose:
    left: tuple = (202,329)
    right: tuple = (326,329)
    angle: float = 0.
    dx: float = 0.
    dy: float = 0.
    body_y: float = 0.
    closed: bool = False

class PoseBlender:
    """Ease transitions between action clips instead of snapping the neck."""
    def __init__(self):
        self.pose=None
        self.time=None

    def sample(self,target,now):
        if self.pose is None:
            self.pose=target
        else:
            amount=1-math.exp(-max(0,min(.1,now-self.time))/.13)
            values={}
            for field in fields(Pose):
                old,new=getattr(self.pose,field.name),getattr(target,field.name)
                if isinstance(new,bool): values[field.name]=new
                elif isinstance(new,tuple): values[field.name]=tuple(a+(b-a)*amount for a,b in zip(old,new))
                else: values[field.name]=old+(new-old)*amount
            self.pose=Pose(**values)
        self.time=now
        return self.pose

def choreography(kind,f):
    p=Pose()
    if f.stage=='active':
        return p
    w=math.sin(f.phase*math.pi/2)
    a=(1-math.cos(f.phase*math.pi))/2
    if f.stage=='light':
        i=f.action
        if kind=='cat':
            if i==0: p.closed=a>.25
            elif i==1: p.left=(228,204+5*w); p.angle=-5
            else: p.left=(178,366); p.right=(338,366); p.body_y=-9*a; p.dy=-8*a
        elif kind=='panda':
            if i==0: p.left=(229,211); p.right=(273,211); p.dy=2*w
            elif i==1: p.left=(222,225); p.right=(282,193+8*w); p.angle=4*w
            else: p.right=(269+8*w,276); p.dy=2*w
        elif kind=='red_panda':
            if i==0: p.right=(363,265+13*w); p.angle=8
            elif i==1: p.body_y=-9*a; p.angle=10*w; p.dx=4*w
            else: p.left=(203,145-12*a); p.right=(293,145-12*a)
        elif kind=='rabbit':
            if i==0: p.dy=w*.8
            elif i==1: p.left=(154,190+14*w); p.angle=-5
            else: p.body_y=2*a
        elif kind=='corgi':
            if i==0: p.dy=1.5*w
            elif i==1: p.body_y=2*w
            else: p.angle=-7; p.dy=2*w
        elif kind=='capybara':
            if i==0: p.dy=1.5*w
            elif i==1: p.angle=w
            else: p.angle=5*w; p.dx=5*w
        elif kind=='otter':
            if i==0: p.left=(193,170+12*w); p.right=(304,170-12*w)
            elif i==1: p.left=(232,253); p.right=(266,253); p.angle=4*w
            else: p.left=(229+12*w,273); p.right=(279-8*w,294); p.dy=6
        elif kind=='fox':
            if i==0: p.angle=2*w
            elif i==1: p.angle=13*w; p.dx=6*w
            else: p.dy=-3*a; p.closed=a>.6
        elif kind=='frog':
            if i==1: p.closed=a>.3; p.dy=3*a
            elif i==2: p.body_y=-4*a
    elif f.stage=='deep':
        p.closed=True
        breath=math.sin(f.phase*1.7)
        p.dy=10+breath
        if kind=='cat': p.left=(229,300); p.right=(271,300); p.angle=-13; p.dy=61+breath; p.body_y=8
        elif kind=='panda': p.left=(225,269); p.right=(278,266); p.angle=11; p.dy=12+breath; p.body_y=3
        elif kind=='red_panda': p.left=(231,294); p.right=(281,294); p.dy=54+breath; p.body_y=9
        elif kind=='rabbit': p.left=(227,313); p.right=(278,313); p.dy=25+breath; p.body_y=7
        elif kind=='corgi': p.left=(168,350); p.right=(341,350); p.dy=98+breath; p.body_y=15
        elif kind=='capybara': p.dy=19+breath*.5
        elif kind=='otter': p.left=(235,284); p.right=(270,284); p.angle=-19; p.dx=-13; p.dy=64+breath; p.body_y=9
        elif kind=='fox': p.left=(216,312); p.right=(295,312); p.angle=12; p.dy=40+breath
        elif kind=='frog': p.left=(190,339); p.right=(317,339); p.dy=43+breath*.4; p.body_y=12
    else:
        q=max(0,1-f.phase)
        pulse=math.sin(f.phase*math.pi)
        if kind=='cat': p.dy=45*q; p.angle=-13*q; p.left=(202-25*pulse,329-35*pulse); p.right=(326+20*pulse,329-35*pulse)
        elif kind=='panda': p.right=(294,329-88*pulse); p.left=(219,329-65*pulse); p.angle=7*q
        elif kind=='red_panda': p.dy=45*q; p.dx=math.sin(f.phase*35)*5*q
        elif kind=='rabbit': p.angle=math.sin(f.phase*25)*8*q; p.dy=20*q
        elif kind=='corgi': p.dy=95*q; p.angle=12*math.sin(f.phase*math.pi*2)*q
        elif kind=='capybara': p.dy=19*q*q; p.angle=2*pulse
        elif kind=='otter': p.dy=60*q; p.angle=-19*q; p.left=(231,329-43*pulse); p.right=(274,329-43*pulse)
        elif kind=='fox': p.dy=35*q; p.dx=8*pulse; p.angle=-4*pulse
        elif kind=='frog': p.dy=40*q; p.body_y=-7*pulse
    return p

def closed_eyes(p,kind):
    centers=[(201,100),(300,100)] if kind=='frog' else [(205,145),(293,145)]
    for x,y in centers:
        p.line([(x-12,y),(x,y+3),(x+12,y)],'#60564e' if kind!='cat' else '#aebf85',3)

def props(p,kind,f,pose,front=False,part='all'):
    """Draw recognizable moving anatomy and props in animal coordinates."""
    if f.stage=='active': return
    a=(1-math.cos(f.phase*math.pi))/2
    w=math.sin(f.phase*math.pi/2)
    light=f.stage=='light'
    deep=f.stage=='deep'
    wake=f.stage=='wake'
    i=f.action
    # Front props sit above paws. Face changes move together with the head.
    if front:
        if kind=='panda' and (deep or wake or (light and i in (0,1))):
            lean=12*w if light and i==1 else 0
            drop=38*math.sin(f.phase*math.pi) if wake else 0
            p.line([(223,287+drop),(277+lean,191+drop)],'#66884f',9)
            for y in (209,237,267): p.line([(235+(267-y)*.5,y),(245+(267-y)*.5,y+4)],'#abc47e',3)
            p.poly([(268+lean,210+drop),(293+lean,194+drop),(282+lean,220+drop)],'#89a560')
        if kind=='otter' and (deep or wake or (light and i==1)):
            y=284 if deep else 329-43*math.sin(f.phase*math.pi) if wake else 251
            x=250
            p.ellipse((x-15,y-12,x+15,y+10),'#7e9296')
            p.line([(x-8,y-3),(x+5+(4*w if light else 0),y-7)],'#b6c2bd',3)
        return
    body_prop=(kind=='red_panda' or
               kind=='rabbit' and light and i==2 or
               kind=='corgi' and (deep or light and i in (1,2)) or
               kind=='frog' and (deep or wake or light and i==2) or
               kind=='fox' and (deep or light and i==2))
    if (part=='head' and body_prop) or (part=='body' and not body_prop): return
    if kind=='cat' and light:
        if i==0:
            p.ellipse((233,191-8*a,263,198+37*a),'#10131c')
            p.ellipse((240,201+12*a,256,207+24*a),'#c88196')
            p.poly([(237,193),(241,201),(245,193)],'#eee5d6')
        elif i==1:
            p.ellipse((238,190,254,202+10*a),'#c88196')
    elif kind=='red_panda':
        if part!='head' and (deep or wake or (light and i==0)):
            red_tail(p,wrapped=True)
    elif kind=='rabbit':
        if light and i==0:
            p.ellipse((238-2*a,176-2*a,258+2*a,187+2*a),'#d1979c')
        elif light and i==2:
            p.ellipse((153,305-7*a,211,334-7*a),'#eee2d8')
        elif deep or wake:
            q=1 if deep else 1-f.phase
            for x in (137,323):
                p.ellipse((x,136+20*q,x+42,261+22*q),'#e0cec4')
                p.ellipse((x+11,151+20*q,x+31,244+22*q),'#dba8ad')
    elif kind=='corgi':
        if light and i==0:
            p.ellipse((245,201,270,218+12*a),'#d6838b')
        elif light and i==1:
            p.line([(344,298),(365+15*w,270+4*w)],'#cf9252',18)
        elif light and i==2:
            p.ellipse((325,224+15*w,354,258+15*w),'#cf9252')
        elif deep:
            for x in (131,317): p.ellipse((x,314,x+60,347),'#fff0d6')
    elif kind=='capybara':
        if light and i==0:
            p.line([(249,204),(282,194+3*w)],'#819662',3)
            p.line([(248,209),(265,210+3*w)],'#7a5c43',2)
        elif light and i==1:
            for x,sign in [(164,1),(301,-1)]:
                p.ellipse((x,74,x+32+3*w*sign,109),'#997353')
                p.ellipse((x+9,82,x+23+3*w*sign,101),'#c4a180')
        elif wake:
            p.ellipse((228,182,240+3*a,190+2*a),'#665040')
    elif kind=='otter' and light and i==0:
        for x in (181,303): p.line([(x,177),(x+4,187)],'#b9d3cf',3)
    elif kind=='fox':
        if (light and i==0) or wake:
            if part=='body': return
            k=w if light else math.sin(f.phase*math.pi)
            # Subtle inner-ear movement retains the new rounded silhouette.
            for x,sign in [(171,1),(313,-1)]:
                p.ellipse((x+sign*3*k,75,x+14+sign*3*k,94),'#bb8064')
        elif deep or (light and i==2):
            if part=='head': return
            y=214 if deep else 205+9*w
            soft_shape(p,(336,296),[
                ((375,285),(381,248),(348,y+10)),
                ((323,y-7),(281,y-14),(251,y-4)),
                ((232,y+7),(253,y+29),(284,y+30)),
                ((325,y+34),(333,275),(336,296))], '#db8b52')
            soft_shape(p,(251,y-4),[
                ((261,y-9),(281,y-10),(296,y-6)),
                ((287,y+5),(289,y+19),(278,y+27)),
                ((252,y+26),(234,y+8),(251,y-4))], '#fff0d7')
    elif kind=='frog':
        if light and i==0:
            p.ellipse((213-8*a,197,286+8*a,220+23*a),'#dce4a2')
        elif light and i==1:
            p.line([(229,205+4*a),(272,205+4*a)],'#a6bf7c',3)
        elif light and i==2 or deep or wake:
            kick=20*a if light else 0
            for x,sign in [(151,-1),(314,1)]:
                p.ellipse((x+sign*kick,286,x+44+sign*kick,326),'#739a56')
                p.line([(x+20+sign*kick,318),(x+sign*(kick+14),339)],'#86aa65',10)
