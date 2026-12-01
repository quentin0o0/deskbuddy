"""Code-native animal artwork sharing the pet's keyboard and arm rig."""
from PIL import Image, ImageChops

ANIMALS = {
    'cat': ('Black Cat · Night Shift', '#292e3a', '#141821'),
    'panda': ('Panda · Bamboo Boss', '#30333b', '#20232b'),
    'red_panda': ('Red Panda · Break Specialist', '#86543e', '#764936'),
    'rabbit': ('Bunny · Strawberry Cloud', '#eee2d8', '#b8a6a2'),
    'corgi': ('Corgi · Loaf Manager', '#cf9252', '#936239'),
    'capybara': ('Capybara · Chief Chill Officer', '#af8969', '#796048'),
    'otter': ('Otter · Pebble Collector', '#92755e', '#594a41'),
    'fox': ('Fox · Idea Scout', '#c8834c', '#b77644'),
    'frog': ('Frog · Lily Pad Developer', '#86aa65', '#456947'),
}

def body(p,fur,belly):
    p.ellipse((143,225,221,333),fur)
    p.ellipse((287,225,362,333),fur)
    p.ellipse((164,182,336,336),fur)
    p.ellipse((203,231,299,328),belly)
    p.ellipse((151,303,218,335),fur)
    p.ellipse((290,303,357,335),fur)

def muzzle(p,box,color):
    p.ellipse(box,color)

def smile(p,y=193):
    p.line([(248,y-7),(248,y),(241,y+4),(234,y+1)],'#4b3b36',2)
    p.line([(248,y),(255,y+4),(262,y+1)],'#4b3b36',2)

def soft_shape(p,start,curves,color):
    """Closed cubic silhouette; rounded artwork stays readable at 60%."""
    points=[start]
    x0,y0=start
    for (x1,y1),(x2,y2),(x3,y3) in curves:
        for step in range(1,21):
            t=step/20
            u=1-t
            points.append((u*u*u*x0+3*u*u*t*x1+3*u*t*t*x2+t*t*t*x3,
                           u*u*u*y0+3*u*u*t*y1+3*u*t*t*y2+t*t*t*y3))
        x0,y0=x3,y3
    p.poly(points,color)

def red_tail(p,wrapped=False):
    layer=Image.new('RGBA',p.image.size,(0,0,0,0))
    q=type(p)(layer)
    if wrapped:
        soft_shape(q,(330,270),[
            ((377,265),(398,310),(361,332)),
            ((327,350),(243,349),(206,332)),
            ((185,322),(199,300),(225,307)),
            ((274,322),(349,316),(345,295)),
            ((342,286),(330,283),(330,270))], '#ce8657')
        bands=[[(x,298),(x-8,354)] for x in (226,261,296,331,366)]
    else:
        soft_shape(q,(326,311),[
            ((360,304),(381,284),(374,256)),
            ((366,231),(371,211),(387,215)),
            ((413,219),(418,263),(400,295)),
            ((387,320),(357,335),(330,333)),
            ((315,331),(312,316),(326,311))], '#ce8657')
        bands=[[(368,231),(415,239)],[(371,260),(417,269)],
               [(356,287),(399,308)],[(332,305),(352,339)]]
    stripes=Image.new('RGBA',layer.size,(0,0,0,0))
    r=type(p)(stripes)
    for line in bands: r.line(line,'#97573f',12)
    stripes.putalpha(ImageChops.multiply(stripes.getchannel('A'),layer.getchannel('A')))
    layer.alpha_composite(stripes)
    p.image.alpha_composite(layer)

def fox_tail(p):
    soft_shape(p,(323,310),[
        ((352,305),(366,285),(361,264)),
        ((354,239),(371,225),(378,202)),
        ((407,222),(420,262),(402,294)),
        ((386,323),(355,337),(330,332)),
        ((317,330),(313,317),(323,310))], '#db8b52')
    soft_shape(p,(378,202),[
        ((392,213),(403,230),(407,246)),
        ((397,241),(389,245),(383,239)),
        ((379,250),(372,249),(366,253)),
        ((357,233),(373,219),(378,202))], '#fff0d7')

def fox_ears(p):
    for mirror in (False,True):
        def pt(x,y): return (498-x,y) if mirror else (x,y)
        soft_shape(p,pt(160,117),[
            (pt(154,95),pt(150,67),pt(158,43)),
            (pt(161,34),pt(174,45),pt(187,60)),
            (pt(203,77),pt(212,94),pt(211,110)),
            (pt(196,119),pt(177,121),pt(160,117))], '#cf824b')
        soft_shape(p,pt(167,100),[
            (pt(163,82),pt(162,65),pt(164,57)),
            (pt(176,66),pt(189,82),pt(196,102)),
            (pt(186,99),pt(177,100),pt(167,100))], '#9a6250')

def draw_joint_body(p,kind,include_tail=True):
    if kind=='red_panda':
        if include_tail: red_tail(p)
        body(p,ANIMALS[kind][1],'#654536')
    elif kind=='fox':
        if include_tail: fox_tail(p)
        body(p,ANIMALS[kind][1],'#f8e9cd')
    elif kind=='panda':
        body(p,'#30333b','#eee9dc')
    elif kind=='rabbit':
        body(p,'#eee2d8','#fff6e9')
    elif kind=='corgi':
        body(p,'#cf9252','#fff0d6')
    elif kind=='capybara':
        body(p,'#af8969','#c4a180')
    elif kind=='otter':
        p.line([(326,302),(366,306),(388,290)],'#725944',25)
        body(p,'#92755e','#d8c0a1')
    elif kind=='frog':
        body(p,'#86aa65','#c9d897')
    elif kind=='cat':
        # Tail, haunches and rounded seated body.
        p.line([(322,295),(368,280),(390,245),(389,214),(375,204)],'#20232e',29)
        p.ellipse((360,190,390,219),'#20232e')
        p.line([(348,287),(370,266),(378,242)],'#303441',4)
        p.ellipse((132,212,235,340),'#191c25')
        p.ellipse((273,212,363,340),'#191c25')
        p.ellipse((164,174,335,339),'#252934')
        p.ellipse((207,231,302,332),'#2d313e')
        p.ellipse((153,300,216,332),'#181b24')
        p.ellipse((295,300,355,332),'#181b24')


def draw_joint_head(p,kind):
    if kind=='red_panda':
        # Small rounded ears, pale rims and cocoa inner fur.
        for x in (151,291):
            p.ellipse((x,66,x+57,123),'#f3dfc1')
            p.ellipse((x+9,75,x+48,113),'#7e5140')
            p.ellipse((x+15,81,x+42,108),'#ad7457')
        p.ellipse((143,88,355,239),'#bc714b')
        p.ellipse((151,94,347,230),'#ca8053')
        # Broad cream cheeks and soft eyebrow patches; no angular brow.
        p.ellipse((156,149,227,218),'#f5e3c5')
        p.ellipse((271,149,342,218),'#f5e3c5')
        p.ellipse((181,117,224,133),'#f5e3c5')
        p.ellipse((274,117,317,133),'#f5e3c5')
        p.ellipse((189,134,222,169),'#8f513b')
        p.ellipse((276,134,309,169),'#8f513b')
        p.ellipse((214,172,284,219),'#f8e9cf')
        p.ellipse((236,178,261,192),'#50382f')
        p.ellipse((241,180,249,183),'#a17b62')
        smile(p,199)
        p.line([(203,226),(248,237),(295,226)],'#876f58',4)
        p.ellipse((242,231,255,244),'#bfa772')
    elif kind=='fox':
        fox_ears(p)
        # A rounded pear-shaped head and curved cheek markings.
        soft_shape(p,(147,148),[
            ((147,104),(181,85),(221,91)),
            ((238,94),(260,94),(277,91)),
            ((318,85),(351,105),(351,148)),
            ((355,188),(317,222),(274,232)),
            ((258,240),(241,240),(224,232)),
            ((181,222),(143,188),(147,148))], '#e29a5b')
        soft_shape(p,(153,161),[
            ((178,160),(199,167),(220,184)),
            ((234,193),(243,196),(249,196)),
            ((240,220),(220,225),(201,212)),
            ((178,200),(160,182),(153,161))], '#fff0d7')
        soft_shape(p,(345,161),[
            ((320,160),(299,167),(278,184)),
            ((264,193),(255,196),(249,196)),
            ((258,220),(278,225),(297,212)),
            ((320,200),(338,182),(345,161))], '#fff0d7')
        p.ellipse((220,179,278,222),'#fff0d7')
        p.ellipse((237,182,260,196),'#594033')
        p.ellipse((241,184,249,187),'#b28d70')
        smile(p,204)
        p.ellipse((176,167,194,176),'#d88460')
        p.ellipse((304,167,322,176),'#d88460')
        p.round((211,230,287,241),5,'#6b9690')
        p.round((269,235,284,265),6,'#6b9690')
        p.line([(272,256),(281,256)],'#9eb8a3',2)
    elif kind=='panda':
        for x in (155,298):
            p.ellipse((x,48,x+48,100),'#30333b')
            p.ellipse((x+12,60,x+36,86),'#57555b')
        p.ellipse((139,70,359,239),'#eee9dc')
        p.ellipse((171,113,233,175),'#343740')
        p.ellipse((267,113,329,175),'#343740')
        p.ellipse((232,175,264,192),'#30333b')
        smile(p,199)
        # Bamboo sprig tucked behind one ear.
        p.line([(330,103),(354,43)],'#6e9354',5)
        p.poly([(343,67),(320,47),(324,68)],'#93ad64')
        p.poly([(348,58),(377,44),(368,66)],'#6e9354')
    elif kind=='rabbit':
        p.ellipse((125,90,187,251),'#e0cec4')
        p.ellipse((312,88,374,252),'#e0cec4')
        p.ellipse((140,108,172,232),'#dba8ad')
        p.ellipse((327,108,359,232),'#dba8ad')
        p.ellipse((154,65,344,237),'#f3e9df')
        for x in (179,292):
            p.ellipse((x,167,x+27,186),'#e7b2b0')
        p.poly([(239,178),(257,178),(248,186)],'#c1848a')
        smile(p,193)
        p.round((239,198,257,213),3,'#ffffff')
        p.line([(248,199),(248,212)],'#cbbab3',1)
        p.poly([(199,80),(185,61),(208,62),(221,79),(207,92)],'#c96a7d')
        p.poly([(216,79),(235,60),(240,81),(223,94)],'#c96a7d')
        p.ellipse((207,74,222,89),'#f5a6b2')
    elif kind=='corgi':
        p.poly([(154,130),(146,33),(217,88)],'#cf9252')
        p.poly([(282,88),(353,33),(345,132)],'#cf9252')
        p.poly([(164,94),(159,54),(197,88)],'#dbb2a0')
        p.poly([(301,88),(340,54),(334,96)],'#dbb2a0')
        p.ellipse((141,76,357,239),'#dca361')
        p.poly([(248,80),(227,144),(202,182),(248,208),(293,182),(269,145)],'#fff0d6')
        p.ellipse((180,163,319,226),'#fff0d6')
        p.ellipse((233,173,264,192),'#443b36')
        smile(p,200)
        p.ellipse((247,202,267,225),'#d6838b')
        p.line([(257,207),(257,219)],'#ad6877',1)
        p.round((204,231,297,243),5,'#6e9b9c')
        p.ellipse((242,237,259,254),'#e3bc74')
    elif kind=='capybara':
        for x in (163,300):
            p.ellipse((x,72,x+33,111),'#997353')
            p.ellipse((x+9,81,x+25,103),'#c4a180')
        p.round((147,88,352,236),55,'#b89472')
        p.round((189,157,311,224),27,'#c4a180')
        p.ellipse((228,182,240,190),'#665040')
        p.ellipse((258,182,270,190),'#665040')
        p.line([(236,207),(261,207)],'#665040',2)
        # A tiny hot-spring orange with a leaf.
        p.ellipse((228,55,273,91),'#e9a149')
        p.poly([(251,58),(263,42),(281,46),(264,58)],'#799862')
    elif kind=='otter':
        for x in (150,310):
            p.ellipse((x,91,x+38,135),'#725944')
            p.ellipse((x+10,102,x+30,124),'#b79577')
        p.ellipse((150,77,349,237),'#92755e')
        p.ellipse((165,137,334,226),'#d8c0a1')
        p.ellipse((233,172,264,189),'#493c34')
        smile(p,199)
        for x,d in [(210,-1),(287,1)]:
            for y in (184,194):
                p.line([(x,y),(x+d*43,y-6)],'#6c5949',1)
        # Shell-shaped pendant.
        p.line([(211,228),(248,256),(289,228)],'#7c9b9f',3)
        p.poly([(233,257),(233,247),(242,241),(250,246),(258,241),(267,248),(265,257)],'#a9c9c6')
        for x in (240,249,258):
            p.line([(249,257),(x,247)],'#6c9297',1)
    elif kind=='frog':
        p.ellipse((142,94,357,234),'#86aa65')
        for x in (170,269):
            p.ellipse((x,64,x+62,136),'#86aa65')
            p.ellipse((x+10,77,x+52,124),'#e3e6ad')
        p.line([(176,174),(194,187),(221,195),(278,195),(309,184),(324,172)],'#456947',3)
        for x in (164,308):
            p.ellipse((x,157,x+28,173),'#c9ae8a')
        # Lily-pad beret.
        p.ellipse((220,52,296,74),'#4c805b')
        p.poly([(252,52),(274,52),(264,65)],'#86aa65')
        p.line([(254,55),(258,41)],'#4c805b',4)
    elif kind=='cat':
        # Oversized silhouette with pointed ears.
        p.poly([(151,130),(143,38),(204,72),(299,72),(352,38),(348,137)],'#181b24')
        p.poly([(155,57),(162,108),(193,80)],'#855e75')
        p.poly([(339,57),(304,80),(334,105)],'#855e75')
        p.poly([(159,67),(163,99),(182,81)],'#b27c91')
        p.poly([(332,67),(313,81),(333,97)],'#b27c91')
        p.ellipse((138,68,359,239),'#20242e')
        p.ellipse((156,79,341,218),'#262a35')
        p.poly([(234,76),(244,62),(249,76),(261,65),(263,80)],'#262a35')
        p.ellipse((163,164,217,202),'#2e313d')
        p.ellipse((281,164,335,202),'#2e313d')
        p.poly([(241,178),(255,178),(248,186)],'#c594aa')
        p.line([(248,186),(248,192),(241,196),(235,193)],'#12151e',2)
        p.line([(248,192),(255,196),(261,193)],'#12151e',2)
        for a,b in [((194,184),(125,174)),((192,192),(121,193)),((302,184),(371,174)),((304,192),(376,193))]:
            p.line([a,b],'#747482',1)
        # Collar and small brass bell.
        p.round((205,222,293,232),5,'#8b5365')
        p.ellipse((240,225,257,242),'#ddbb74')
        p.line([(248,234),(248,240)],'#8e713b',1)


def draw_animal(p,kind):
    draw_joint_body(p,kind)
    draw_joint_head(p,kind)


def eyes(p,kind,t,mouse):
    blink=t%5.4>5.08
    if kind=='frog':
        centers=[(201,100),(300,100)]
    else:
        centers=[(205,145),(293,145)]
    for x,y in centers:
        if kind=='capybara' or blink:
            p.line([(x-10,y),(x+10,y+1)],'#453e36',3)
        elif kind=='fox':
            dx=max(-2,min(2,(mouse[0]-434)*.12))
            p.ellipse((x-10,y-13,x+10,y+13),'#6d4e36')
            p.ellipse((x-5+dx,y-10,x+5+dx,y+11),'#302e2e')
            p.ellipse((x-4+dx,y-9,x+1+dx,y-4),'#fff7e8')
        else:
            radius=10 if kind not in ('frog','panda') else 13
            dx=max(-2,min(2,(mouse[0]-434)*.12))
            p.ellipse((x-radius+dx,y-13,x+radius+dx,y+13),'#343439')
            p.ellipse((x-4+dx,y-9,x+1+dx,y-4),'#ffffff')

def work_expression(p,kind,energy,t):
    """Small species-specific reactions to fast typing; no text is retained."""
    if energy<.65: return
    if kind=='cat':
        p.ellipse((240,192,256,204),'#151b23')
        p.ellipse((244,199,252,203),'#c594aa')
    elif kind=='rabbit':
        p.ellipse((181,172,198,183),'#dba1a3')
        p.ellipse((298,172,315,183),'#dba1a3')
    elif kind=='corgi':
        p.ellipse((247,204,269,234),'#d6838b')
    elif kind=='capybara':
        # Remains unhurried even when the user is typing quickly.
        p.line([(236,207),(261,207)],'#665040',2)
    elif kind=='panda':
        p.ellipse((336,137,342,151),'#97b8b7')
    elif kind=='red_panda':
        p.line([(190,125),(204,122),(218,125)],'#f5e3c5',3)
    elif kind=='otter':
        p.line([(196,185),(170,179)],'#6c5949',2)
        p.line([(300,185),(326,179)],'#6c5949',2)
    elif kind=='fox':
        p.line([(193,126),(207,123),(217,126)],'#b47145',2)
    elif kind=='frog':
        p.ellipse((234,199,265,212),'#dce4a2')
