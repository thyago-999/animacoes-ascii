"""Three studies of a rotating sculpted skull, shaded with printable ASCII."""
import math
import os
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame
import imageio_ffmpeg

OUT = Path("outputs")
OUT.mkdir(exist_ok=True)
WORK = Path("work")
WORK.mkdir(exist_ok=True)
NAMES = ["olhar_violeta", "cinzas", "falha_digital"]
W,H = 864,1536
COLS,ROWS = 144,160
DX,DY = W/COLS,H/ROWS
PERIOD = 6
FPS = 30
TAU = math.tau
RAMP = np.array(list(" .,:;i!+trxvuXZ23hSHM%#8B&@"))
GRID = .0125
ORIGIN = np.array([1.18,1.53,1.32],dtype=np.float32)


def merge(a,b,k):
    return np.minimum(a,b)-.25/k*np.maximum(k-np.abs(a-b),0)**2


def skull(x,y,z):
    """Bone and cavities in object space. y points down, z toward the viewer."""
    x = np.abs(x)
    def ell(cx,cy,cz,rx,ry,rz,slant=0):
        u = x-cx
        return (np.sqrt((u/rx)**2+((y-cy+u*slant)/ry)**2+((z-cz)/rz)**2)-1)*min(rx,ry,rz)

    dome = ell(0,-.48,-.17,.97,.94,1.047)
    face = ell(0,-.055,.34,.841,.566,.58)
    bone = merge(dome,face,.19)
    # Temple constriction and flared cheekbones.
    bone = -merge(-bone,ell(.994,.045,.63,.226,.285,.48),.056)
    bone = merge(bone,ell(.661,.304,.517,.222,.166,.27,.28),.085)
    bone = merge(bone,ell(.754,.14,.53,.11,.255,.205,.10),.059)
    bone = merge(bone,ell(.47,.328,.645,.295,.124,.206,.04),.065)
    bone = merge(bone,ell(.20,.435,.566,.315,.291,.32),.073)
    bone = merge(bone,ell(0,.589,.608,.552,.178,.319),.051)
    bone = merge(bone,ell(.052,.079,.812,.115,.294,.159),.051)
    # The inner edges of the brows dip toward the nose.
    bone = merge(bone,ell(.382,-.203,.70,.40,.122,.238,.27),.067)
    socket = ell(.422,.022,.819,.321,.249,.484,.22)
    socket = merge(socket,ell(.347,.032,.761,.216,.21,.44,.18),.044)
    bone = -merge(-bone,socket,.034)
    nose = merge(ell(.076,.413,.866,.086,.118,.297,-.34),
                 ell(.041,.329,.885,.070,.178,.215,-.35),.017)
    bone = -merge(-bone,nose,.018)
    # Mandible follows the curve of the dental arch to both hinges.
    chin = ell(0,1.172,.555,.411,.224,.31)
    jaw = merge(chin,ell(.37,1.082,.296,.296,.16,.374,.45),.073)
    jaw = merge(jaw,ell(.603,.758,.068,.12,.37,.178,1.44),.082)
    jaw = merge(jaw,ell(0,1.048,.534,.492,.126,.33),.045)
    bone = np.minimum(bone,jaw)
    # Recess the gums behind two individually shaped rows of teeth.
    for i,(center,width) in enumerate(((.062,.059),(.18,.053),(.282,.047),(.369,.041),(.445,.033),(.508,.029))):
        front = .904-.84*center**2
        bite = .852-.39*center**2
        fang = .028 if i==2 else 0.
        for upper in (True,False):
            cy = bite-.109 if upper else bite+.119
            cz = front if upper else front-.058
            ry = .098+fang if upper else .086
            u = (x-center)/width
            v = (y-cy)/ry
            w = (z-cz)/.095
            tooth = ((u*u)**1.5+(v*v)**1.5+(w*w)**1.5)**(1/3)-1
            bone = np.minimum(bone,tooth*width)
    return bone


def build():
    zz,yy,xx = np.ogrid[:207,:248,:190]
    x,y,z = (a.astype(np.float32)*GRID-b for a,b in zip((xx,yy,zz),ORIGIN))
    volume = np.empty((len(z),248,190),dtype=np.float32)
    for i in range(0,len(z),12):
        volume[i:i+12] = skull(x,y,z[i:i+12])
    np.save(WORK/"bone_field.npy",volume)


def rotation(yaw,pitch,roll):
    a,b = math.cos(yaw),math.sin(yaw)
    c,d = math.cos(pitch),math.sin(pitch)
    e,f = math.cos(roll),math.sin(roll)
    return np.array([[e,-f,0],[f,e,0],[0,0,1]],np.float32) @ np.array(
        [[a,0,b],[0,1,0],[-b,0,a]],np.float32) @ np.array([[1,0,0],[0,c,-d],[0,d,c]],np.float32)


def gauss(x):
    return np.exp(-x*x)


def glyphs(chars,k):
    return chars[np.rint(np.clip(k,0,1)*(len(chars)-1)).astype(int)]


THEMES = [
    ((16,6,31),(143,101,186),(249,237,255),(191,105,255)),
    ((52,10,11),(224,69,14),(255,232,158),(255,113,21)),
    ((6,32,48),(20,186,204),(213,255,248),(66,246,253))
]


class Scene:
    def __init__(self,style):
        self.style = style
        self.low,self.mid,self.high,self.neon = np.asarray(THEMES[style],np.float32)
        self.volume = np.load(WORK/"bone_field.npy",mmap_mode="r")
        self.flat = self.volume.reshape(-1)
        self.surface = pygame.Surface((W,H))
        pygame.font.init()
        mono = pygame.font.match_font("consolas,dejavusansmono,couriernew")
        self.font = pygame.font.Font(mono,10)
        self.font.set_bold(True)
        rng = np.random.default_rng(923)
        self.x,self.y = np.meshgrid((np.arange(COLS,dtype=np.float32)+.5)*DX-W/2,
                                    (np.arange(ROWS,dtype=np.float32)+.5)*DY-H*.483)
        self.rng_grid = rng.random((ROWS,COLS),dtype=np.float32)
        self.dust = rng.random((375,6))
        self.rain = rng.random((1,COLS),dtype=np.float32)
        self.digits = rng.choice(list("01<>+*:/#=%&$@"),(ROWS,COLS))

    def trace(self,rot,scale,lift):
        # Intersect orthographic camera rays with the precomputed distance volume.
        u = self.x.ravel()/scale
        v = (self.y.ravel()-lift)/scale
        ids = np.flatnonzero((np.abs(u)<1.32)&(np.abs(v)<1.68))
        start = rot[0,:,None]*u[ids]+rot[1,:,None]*v[ids]+ORIGIN[:,None]
        ray = rot[2,:,None]
        h = np.full(len(ids),1.53,np.float32)
        march = np.arange(len(ids))
        hit = np.zeros(len(ids),bool)
        for _ in range(43):
            if not march.size:
                break
            p = (start[:,march]+ray*h[march])/GRID
            ix,iy,iz = np.rint(p).astype(np.int32)
            ix = ix.clip(0,189)
            iy = iy.clip(0,247)
            iz = iz.clip(0,206)
            dist = self.flat[(iz*248+iy)*190+ix]
            found = dist<.007
            hit[march[found]] = True
            h[march] -= np.maximum(.006,dist*.93)
            march = march[(~found)&(h[march]>-1.32)]
        loc = start[:,hit]+ray*h[hit]
        point = loc-ORIGIN[:,None]
        idx = np.rint(loc/GRID).astype(np.int32)
        ix,iy,iz = idx
        center = (iz*248+iy)*190+ix
        normal = np.stack([self.flat[center+k]-self.flat[center-k] for k in (1,190,190*248)])
        normal /= np.maximum(1e-6,np.linalg.norm(normal,axis=0))
        return ids[hit],point,rot@normal,h[hit]

    def atmosphere(self,p):
        x,y = self.x/350,self.y/350
        r = np.hypot(x,y)
        mist = (np.sin(x*5+y*3+p+1.7*np.sin(y*3-p))+.61*np.sin(11*x-7*y+2*p)
                +.33*np.sin(19*y+13*x-3*p)+.22*np.sin(37*x-27*y+p))
        veil = (.52+.26*mist)*gauss((r-1.04)/.58)
        density = np.maximum(0,veil*.43+self.rng_grid*.13-.08)
        if self.style==2:
            stream = (y*.43+self.rain*5-p/TAU*(1+np.floor(self.rain*3)))%1
            density = (1-stream)**4*(.17+.54*self.rain)*(.5+self.rng_grid*.5)
            chars = np.where(density>.07,self.digits," ")
        else:
            chars = glyphs(np.array(list("  ..,:;+ixX")),density*1.48)
        colors = density[...,None]*self.neon*.83
        if self.style==0:
            orbit = np.hypot(x,y+.38)
            a = np.arctan2(y+.16,x)
            line = np.minimum(abs(orbit-1.105),abs(orbit-1.152))
            arc = (line<.009)&(np.sin(7*a+p) > -.69)
            chars[arc] = "+"
            colors[arc] = self.neon*(.43+.44*gauss(np.sin(3*a[arc]+p)*4))[:,None]
        return chars,colors

    def compose(self,t):
        p = (t%PERIOD)*TAU/PERIOD
        style = self.style
        if style==0:
            yaw = -.21+.32*math.sin(p-.45)
            pitch = .06+.134*math.cos(p+.22)
            roll = -.065+.066*math.sin(p+.35)
            scale = 345+27*math.sin(p-.41)
        elif style==1:
            yaw,pitch,roll = .59*math.sin(p+.55),.07+.19*math.cos(p),.04*math.sin(p)
            scale = 330+12*math.cos(p)
        else:
            yaw,pitch,roll = .38*math.cos(p+.4),.04+.12*math.sin(2*p),.07*math.cos(p)
            scale = 346+14*math.sin(2*p)
        lift = 24*math.sin(p+.8)
        rot = rotation(yaw,pitch,roll)
        cells,colors = self.atmosphere(p)
        ids,(x,y,z),normals,height = self.trace(rot,scale,lift)
        nx,ny,nz = normals
        ax = np.abs(x)
        key = np.array([-.52+.35*math.sin(p),-.72,.56],np.float32)
        sun = np.maximum(0,key@normals)
        rim = (1-np.maximum(0,nz))**2.3
        noise = (np.sin(x*14+y*8+np.sin(z*16))+np.sin(x*29-y*21+z*9)
                 +.7*np.sin(x*57+z*76-y*49)+.53*np.cos(y*137+x*78))
        sockets = ((ax-.42)/.332)**2+((y-.018+.22*(ax-.42))/.26)**2
        recess = (sockets<1.14)&(z<.795)
        nasal = (ax<.017+.36*y)&(y>.15)&(y<.52-.045*gauss(x/.041))&(z<.864)
        depth = np.clip((z+.39)*.88,.05,1)
        shadow = np.where(recess|nasal,.055,1)
        light = (.08+.75*sun+.17*rim+.061*noise)*depth*shadow
        light += .44*rim*np.clip(.49+.6*nx,0,1)*shadow
        light *= 1-.85*gauss((ax-.61)/.23)*gauss((y-.611)/.215)
        light *= 1-.48*gauss((y-.611)/.072)
        light *= 1-.51*gauss((y-1.079)/.084)
        bite = y-.852+.39*x*x
        teeth = (np.abs(bite)<.207)&(ax<.55)&(z>.606-.84*x*x)
        nearest = np.full_like(x,10)
        for center,width in ((.062,.059),(.18,.053),(.282,.047),(.369,.041),(.445,.033),(.508,.029)):
            nearest = np.minimum(nearest,abs(ax-center)/width)
        enamel = np.clip((.92-nearest)*3.5,0,1)
        enamel *= np.clip((abs(bite)-.021)*25,0,1)*np.clip((.209-abs(bite))*21,0,1)
        light[teeth] = ((.31+.43*sun+.1*nz)*enamel)[teeth]
        light *= 1-.9*gauss((ax-.52)/.082)*gauss(bite/.158)
        if style==0:
            light *= .33+.68*np.clip(.6-1.2*x+.26*math.sin(p),0,1)
        # Fine, forked sutures follow the surface when the skull turns.
        for cx,slope,top,end in [(-.24,-.23,-1.45,-.63),(.52,.20,-1.04,-.32),
                                 (-.206,.53,-1.03,-.79),(-.74,.09,.25,.46),(.18,-.32,1.11,1.38)]:
            crack = np.abs(x-cx-(y-top)*slope-.019*np.sin(39*y)-.012*np.sin(102*y))
            line = (y>=top)&(y<end)&(z>.07)
            light[line] *= 1-.85*gauss(crack[line]/.014)
        lum = np.clip(light,0,1)
        color = self.low+(self.mid-self.low)*np.clip(lum*2.1,0,1)[:,None]
        color += (self.high-self.mid)*np.clip(2.12*lum-.78,0,1)[:,None]
        if style==1:
            fire = gauss((np.sin(7*x+2*y+p)+.41*np.sin(19*x-9*y+z))/.087)
            fire *= np.clip(.6+.46*np.sin(y*5-2*p),0,1)*shadow
            color += fire[:,None]*np.array([235,140,36])
            lum += fire*.54
        chars = glyphs(RAMP,.06+lum*.97)
        chars[recess|nasal|(teeth&(enamel<.13))] = " "
        cells.flat[ids] = chars
        colors.reshape(-1,3)[ids] = color
        self.eyes(cells,colors,rot,scale,lift,p)
        if style==1:
            self.ashes(cells,colors,p)
        if style==2:
            self.glitch(cells,colors,p)
        return cells,colors

    def eyes(self,cells,colors,rot,scale,lift,p):
        for sign in (-1,1):
            center = rot@np.array([sign*.413,.04,.674])
            dx = self.x/scale-center[0]
            dy = (self.y-lift)/scale-center[1]+dx*(sign*.22-rot[1,0])
            flare = max(0,math.sin(p*2-.94))**6
            power = .51+.32*math.sin(p-.32)+.49*flare
            if self.style==2:
                power = .69+.29*math.cos(5*p)
            if self.style==1:
                power = .76+.2*math.sin(3*p)
            ry = .051+.049*power
            distance = np.hypot(dx/.165,dy/ry)
            iris = np.hypot(dx/.083,dy/ry)
            glow = gauss(distance*.55)*power
            core = (distance<1)&(dy>-.046-dx*dx*.7)
            cells[core] = glyphs(RAMP,1-.48*distance[core])
            colors[core] = self.neon*power+np.array([106,85,108])
            colors += glow[...,None]*self.neon*.9
            if self.style==0:
                pupil = (iris<.57)&(dy<.021)
                cells[pupil] = " "
                colors[pupil] = self.low
                iris_edge = (iris>=.67)&(iris<.96)&core
                cells[iris_edge] = "@"
                colors[iris_edge] = (254,242,255)
            if flare>.1 or self.style==2:
                ray = gauss(dy/.015)*gauss(dx/.38)*(flare if self.style!=2 else .73)
                cells[ray>.16] = "-"
                colors += ray[...,None]*self.neon

    def ashes(self,cells,colors,p):
        # A gust breaks the bone into individual embers, then draws it together.
        rise = (.5+.5*math.cos(p))**2
        threshold = (self.y+525)/1040+.10*np.sin(self.x*.031+p)+.19*(self.rng_grid-.5)
        progress = np.clip((rise*.94-threshold)*2.5,0,1)
        r,c = np.nonzero((progress>0)&(cells!=" "))
        weight = progress[r,c]
        dx = (weight*(18*np.sin(r*.19+p)+72*(self.rng_grid[r,c]-.5))).astype(int)
        dy = (weight*(21+65*self.rng_grid[r,c])).astype(int)
        rr,cc = r-dy,c+dx
        valid = (rr>=0)&(cc>=0)&(cc<COLS)
        ink = colors[r,c].copy()
        char = cells[r,c].copy()
        cells[r,c] = " "
        cells[rr[valid],cc[valid]] = char[valid]
        colors[rr[valid],cc[valid]] = ink[valid]+weight[valid,None]*self.neon*.4

    def glitch(self,cells,colors,p):
        beat = max(0,math.cos(3*p-.8))**32+max(0,math.cos(5*p+.31))**52
        rows = np.arange(ROWS)
        bands = np.floor(rows/4)
        shifts = np.rint(beat*np.sin(bands*43+3*p)*15*(np.sin(bands*17+5*p)>.38)).astype(int)
        for r in np.flatnonzero(shifts):
            cells[r] = np.roll(cells[r],shifts[r])
            colors[r] = np.roll(colors[r],shifts[r],axis=0)
        scan = gauss((self.y-620*math.sin(p)) / 27)
        colors += scan[...,None]*np.array([25,93,111])
        colors[...,0] = np.roll(colors[...,0],int(2+beat*11),axis=1)

    @lru_cache(maxsize=26000)
    def glyph(self,char,color):
        return self.font.render(char,True,color)

    def frame(self,t):
        cells,colors = self.compose(t)
        self.surface.fill((4,2,10) if self.style==0 else ((9,3,4) if self.style==1 else (1,7,12)))
        r,c = np.nonzero(cells!=" ")
        tones = np.clip(np.rint(colors[r,c]/10)*10,0,255).astype(np.uint8)
        self.surface.blits([(self.glyph(char,tuple(color)),(col*DX,round(row*DY)))
                            for row,col,color,char in zip(r.tolist(),c.tolist(),tones.tolist(),cells[r,c].tolist())],
                           doreturn=False)
        dust = []
        for a,b,c,d,e,f in self.dust:
            life = (a+t/PERIOD*(1+int(b*2)))%1
            x = W*c+27*math.sin(t*TAU/PERIOD+TAU*e)+31*math.cos(life*5+d*TAU)
            y = H*(1-life) if self.style!=2 else H*life
            power = (d**3*.84+.16)*math.sin(life*math.pi)**.6
            mark = "+" if d>.86 else "."
            tone = tuple((self.neon*round(power,1)).astype(int).tolist())
            dust.append((self.glyph(mark,tone),(int(x),int(y))))
        self.surface.blits(dust,doreturn=False)
        ink = pygame.transform.smoothscale(self.surface,(216,384))
        ink.fill((21,17,20),special_flags=pygame.BLEND_RGB_SUB)
        glow = pygame.Surface(ink.get_size())
        for size in ((80,142),(25,44),(10,18)):
            light = pygame.transform.smoothscale(ink,size)
            glow.blit(pygame.transform.smoothscale(light,ink.get_size()),(0,0),special_flags=pygame.BLEND_RGB_ADD)
        self.surface.blit(pygame.transform.smoothscale(glow,(W,H)),(0,0),special_flags=pygame.BLEND_RGB_ADD)
        return self.surface


def render(style):
    scene = Scene(style)
    filename = OUT/f"caveira_{NAMES[style]}.mp4"
    writer = imageio_ffmpeg.write_frames(str(filename),(W,H),fps=FPS,codec="libx264",
        quality=None,macro_block_size=1,output_params=["-threads","2","-preset","veryfast","-crf","15","-movflags","+faststart"])
    writer.send(None)
    try:
        for i in range(PERIOD*FPS):
            writer.send(pygame.image.tobytes(scene.frame(i/FPS),"RGB"))
    finally:
        writer.close()
    print(filename,flush=True)


if __name__=="__main__":
    if not (WORK/"bone_field.npy").exists() or "--build" in sys.argv:
        build()
    if "--render" in sys.argv:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=3) as pool:
            list(pool.map(render,range(3)))
    else:
        sheet = pygame.Surface((1296,768))
        for style,t in enumerate((1.3,2.9,1.67)):
            scene = Scene(style)
            frame = scene.frame(t)
            sheet.blit(pygame.transform.smoothscale(frame,(432,768)),(432*style,0))
        pygame.image.save(sheet,str(WORK/"caveira_estudos.png"))
