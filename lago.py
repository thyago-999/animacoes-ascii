"""Lago visto de cima com reflexos, nenúfares e seixos em ASCII."""
from math import cos, sin, pi, tau
from random import Random
import numpy as np

from painel_koi import Editor, W, H, pg, char, glow, tint


def bell(x):
    return np.exp(-x*x)


class Lago:
    def __init__(self,duration):
        self.tela=pg.Surface((W,H))
        self.painel=Editor(duration)
        self.duration=duration
        self.sky=self._cor_agua()
        r=Random(75167)
        self.lines=tuple((r.randrange(11,1070),r.randrange(15,1057),r.random()*tau,
                          r.uniform(.16,.96),r.choice("..~:-"))
                         for _ in range(1190))
        self.rings=((190,370,1.8,96),(891,417,4.5,93),(249,855,7.2,103),
                    (731,237,8.9,88),(788,880,12.3,117),(458,195,13.7,80))
        self.pads=((130,180,82,-.91,.72),(264,133,53,2.61,.5),(212,257,54,.35,.0),
                    (943,231,63,-2.71,.0),(920,776,104,2.91,1.0),
                    (965,909,79,-2.64,.43),(759,954,65,.39,.0),
                    (126,809,66,.69,.0),(62,904,36,-.54,.0))
        self.plants=self._margem(r)
        self.pad_ink=self._nenufares()
    
    @staticmethod
    def _cor_agua():
        x=np.arange(0,W,5,dtype=float)[:,None]
        y=np.arange(0,1100,5,dtype=float)[None,:]
        u=(x-542)/540
        v=(y-491)/540
        jade=bell((u-.06)/.87)*bell((v-.10)/1.15)
        turquoise=bell((u+.62)/.61)*bell((v+.62)/.81)
        reflection=bell((u+.29+.27*np.sin(v*2.8))/.26)*bell((v+.37)/.95)
        reflection*=.48+.33*np.sin(v*8+u*15)+.19*np.cos(u*18-v*15)
        indigo=bell((u-.66)/.73)*bell((v-.54)/.72)
        margin=np.clip((1100-y)/74,0,1)
        rgb=([2,9,18]+jade[...,None]*[2,38,39]+turquoise[...,None]*[3,33,37]
             +reflection[...,None]*[16,32,35]+indigo[...,None]*[9,10,31])
        rgb*=margin[...,None]
        return pg.transform.smoothscale(pg.surfarray.make_surface(rgb.astype(np.uint8)),(W,1100))

    @staticmethod
    def _margem(r):
        stones=[]
        for bx,by,spread,n in ((62,480,99,31),(1044,171,93,26),(63,1001,110,26),(990,1015,112,27)):
            for i in range(n):
                x=r.gauss(bx,spread*.54)
                y=r.gauss(by,spread*1.03)
                if not -30<x<1110 or not 28<y<1064: continue
                stones.append((x,y,r.uniform(10,42),r.uniform(9,28),
                              r.uniform(.18,.67),r.randrange(7)))
        stage=pg.Surface((W,1100))
        for x,y,w,h,lit,k in sorted(stones,key=lambda x:x[1]):
            for j in range(-3,4):
                for i in range(-4,5):
                    u,v=i*10/w,j*12/h
                    r2=u*u+v*v
                    if r2>.99: continue
                    b=lit*(.55+.35*(1-r2)-.2*v-.14*u)
                    ch=".:oO*"[int((i*13+j*5+k)%5)]
                    char(stage,ch,x+i*10,y+j*12,tint((104,157,153),b),17)
        for x,y,angle in ((61,718,-.54),(1008,637,.77),(32,251,-.45),(1001,421,.52)):
            for j in range(8):
                t=j/8
                for stem in (-1,0,1):
                    bend=stem*(12*t+t*t*15)
                    char(stage,"/" if angle<0 else "\\",x+t*34*sin(angle)+bend,
                         y-107*t,tint((101,146,126),.34+.20*t),17+j//3)
        return stage

    def _nenufares(self):
        rng=Random(915)
        plan=[]
        for cx,cy,size,angle,flower in self.pads:
            radius=int(size/11)+1
            ink=[]
            for iy in range(-radius,radius+1):
                for ix in range(-radius,radius+1):
                    x,y=ix*11,iy*14
                    u,v=x/size,y/(size*.79)
                    r=np.hypot(u,v)
                    a=np.arctan2(v,u)
                    rim=.96+.025*cos(a*9)+.035*sin(a*5)
                    wedge=(a-angle+pi)%tau-pi
                    if r>rim or (abs(wedge)<.23 and r>.13): continue
                    ray=(.5+.5*cos(a*13+2*r))**6
                    lit=.68+.16*ray-.23*v+.09*sin(13*u+v*9)
                    border=r>.777
                    palette=(111,206,133) if border else (67,143,101)
                    b=lit*(.85+.18*rng.random())
                    ch=rng.choice("oCxv*" if border else ",:;=+xvo")
                    ink.append((ch,x,y,tint(palette,b),21 if border else 19))
            if flower:
                for k in range(8):
                    phase=k*tau/8+.13
                    r=(19 if k%2 else 24)*flower
                    col=(255,173,211) if k%2 else (252,125,180)
                    x=r*cos(phase)+size*.05
                    y=r*.74*sin(phase)-size*.16
                    mark="v*xo"[k%4]
                    ink.append((mark,x,y,col,21+round(7*flower)))
                    ink.append((".",x*1.36,y-(3 if k%2 else 1),tint(col,.65),17))
                ink.append(("*",size*.05,-size*.16,(255,225,153),26))
            plan.append((cx,cy,flower,ink))
        return plan

    def agua(self,t):
        self.tela.fill((0,0,0))
        self.tela.blit(self.sky,(0,0))
        self.tela.blit(self.plants,(0,0),special_flags=pg.BLEND_RGB_ADD)
        z=t*tau/self.duration
        for i,(x,y,p,b,ch) in enumerate(self.lines):
            if y>1020: continue
            caustic=.41+.24*sin(p+z*2+x*.012)+.25*sin(y*.042+x*.027-z*3)
            caustic=max(.015,caustic)**1.23*b
            beam=(96,189,179) if i%4 else (125,192,196)
            char(self.tela,ch,x+12*sin(z+p*.57),y+2.8*cos(z+p),
                 tint(beam,caustic*.61),14+round(10*b))
        return self.tela

    def ondas(self,tela,t):
        for k,(cx,cy,birth,r) in enumerate(self.rings):
            age=(t-birth)%self.duration
            if age>2.85: continue
            fade=min(1,age*5.3)*(1-age/2.85)**1.47
            radius=(9+r*age*.50)
            for level in range(2):
                ri=radius-12*level
                if ri<4: continue
                for i in range(28):
                    a=(i+k*.39)*tau/28
                    gain=fade*(.57+.32*cos(a+k-.6))*(1-.36*level)
                    x,y=cx+ri*cos(a),cy+ri*.55*sin(a)
                    ch=("-" if abs(sin(a))>.73 else "/" if cos(a)*sin(a)<0 else "\\")
                    char(tela,ch,x,y,tint((143,213,207),gain*.55),17)

    def margens(self,tela,t):
        theta=t*tau/self.duration
        for i,(x,y,flower,layer) in enumerate(self.pad_ink):
            x+=5*sin(theta+i*.73)
            y+=3.2*cos(theta+i*1.3)
            if flower>.60:
                glow(tela,x,y-15,52,(249,101,172),.19)
            for ch,dx,dy,ink,size in layer:
                char(tela,ch,x+dx,y+dy,ink,size)

    def editor(self,tela,t):
        self.painel.draw(tela,t)
