"""Galhos, trama de casca e flores procedurais em uma grade ASCII."""
from math import cos, sin, tau, exp, hypot
from random import Random

import numpy as np

from painel_sakura import char, glow, tint

DX, DY = 12, 15
COLS, ROWS = 90, 71
WOOD = ((94,64,81),(160,108,118),(221,152,139))
PINKS = np.array(((110,36,99),(180,58,126),(228,102,156),
                  (248,154,188),(255,199,218),(255,232,224)),float)
BLOSSOMS = ".,:;*xov+O0%@"

# A copa é mais larga a oeste. Os ramos principais têm uma leve queda nas pontas.
BOUGHS=(
    (((472,899),(400,768),(583,691),(489,559)),(48,22,18,13)),
    (((489,559),(460,484),(400,420),(415,343)),(14,9,7,4)),
    (((415,343),(422,278),(491,248),(542,207)),(4.6,3.6,2.8,1.2)),
    (((489,559),(486,448),(569,395),(694,318)),(13,8.2,6,2.5)),
    (((518,476),(632,444),(767,433),(890,490)),(9,6,3.9,1.0)),
    (((508,611),(584,582),(695,523),(785,568)),(9,5.4,3.6,.9)),
    (((477,529),(387,484),(311,451),(179,477)),(11,6,3.0,1.0)),
    (((455,466),(355,426),(282,366),(168,391)),(8,5.1,3.5,.9)),
    (((432,398),(349,349),(307,328),(242,314)),(6,4.9,2.5,.8)),
    (((555,408),(585,344),(623,267),(733,252)),(6,4.6,2.1,.7)),
    (((665,338),(751,299),(810,299),(867,333)),(3.7,2.8,1.7,.6)),
    (((461,875),(430,890),(371,907),(334,912)),(22,13,5.8,1.0)),
    (((481,881),(532,896),(568,911),(632,920)),(25,14,6.0,1.2)),
    (((477,874),(452,903),(463,918),(442,930)),(16,10,6.6,1.5)),
)

# Volumes sobrepostos de flores em planos próximos e distantes.
CROWNS=(
    (250,354,118,66,.96,.30),(347,286,112,65,1.07,.76),
    (443,231,104,57,1.25,.62),(562,246,96,58,.99,.55),
    (621,288,101,62,1.13,.66),(743,294,87,57,1.04,.32),
    (809,332,89,56,.79,.51),(328,380,109,69,.92,.52),
    (437,358,111,67,.76,.39),(516,417,86,64,.73,.25),
    (679,386,93,65,1.06,.69),(774,451,98,52,1.18,.70),
    (804,507,77,54,.88,.46),(678,516,88,49,.79,.61),
    (235,412,97,45,.73,.55),(369,464,78,49,.62,.51),
)

def vento(t):
    brisa=.40*sin(.92*t+.35)+.25*sin(1.72*t-.61)
    rajada=.83*exp(-((t-5.1)/1.34)**2)+.68*exp(-((t-10.7)/1.78)**2)
    return brisa+rajada,t


def flex(x,y,estado):
    force,t=estado
    height=np.clip((903-y)/718,0,1.14)
    pliant=height**2.06*(.71+.52*np.clip(np.abs(x-490)/440,0,1))
    dx=pliant*(19.7*force+4.4*np.sin(1.86*t+x*.020+y*.008))
    dy=pliant*(6.4*np.sin(.92*t+x*.010)+2.3*force*np.sin(x*.011))
    return x+dx,y+dy


def cubic(points,t):
    p=np.asarray(points,float)
    f=np.asarray(t)
    w=np.stack(((1-f)**3,3*f*(1-f)**2,3*f*f*(1-f),f**3),axis=-1)
    return w@p


class Cerejeira:
    def __init__(self):
        rng=Random(7017)
        self.xx,self.yy=np.meshgrid((np.arange(COLS)+.5)*DX,(np.arange(ROWS)+.5)*DY)
        self.noise=(np.sin(self.xx*14.053+self.yy*74.864)*71361.32)%1
        self.branches=[]
        self.sources=[]
        self.clumps=[]
        for kind,(points,sizes) in enumerate(BOUGHS):
            self.branches.append((points,sizes,1.0 if kind<11 else .8))
            if kind==0 or kind>10:
                continue
            for j in range(5 if kind not in (7,8,10) else 6):
                f=.25+j*.129+rng.uniform(-.045,.05)
                root=cubic(points,f)
                reach=rng.uniform(49,106)*(1-.20*f)
                turn=-1 if root[0]<483 else 1
                turn*=rng.choice((1,1,1,-1))
                tip=np.array([root[0]+turn*reach,root[1]-rng.uniform(24,87)])
                if j%4==2:
                    tip[1]+=rng.uniform(34,64)
                delta=tip-root
                twig=(root,root+delta*.34+np.array([0,12]),
                      root+delta*.73+np.array([-turn*15,-17]),tip)
                w=np.interp(f,[0,1],[sizes[0],sizes[-1]])
                self.branches.append((twig,(max(1.5,w*.49),2.55,1.42,.34),.82))
                for k in range(2):
                    anchor=cubic(twig,.70+k*.28)
                    top=anchor+np.array([rng.uniform(-14,24),rng.uniform(-24,4)])
                    self.sources.append(tuple(anchor))
                    self.clumps.append((float(top[0]),float(top[1]),
                         rng.uniform(25,68),rng.uniform(20,47),
                         rng.uniform(.29,.90),rng.random(),rng.random()*tau))
            end=points[-1]
            self.clumps.append((end[0],end[1]-11,63,38,.79,.64,rng.random()*tau))
        self.clumps.extend((*volume,rng.random()*tau) for volume in CROWNS)
        self.bark=self.make_bark()
        self.blossom_layers=self.make_blossoms()

    def make_bark(self):
        strength=np.zeros_like(self.xx)
        color=np.zeros_like(self.xx)
        glyph=np.zeros(self.xx.shape,dtype=np.uint8)
        for points,widths,tone in self.branches:
            pts=cubic(points,np.linspace(0,1,60))
            ws=cubic(tuple((w,0) for w in widths),np.linspace(0,1,60))[:,0]
            for (x,y),(nx,ny),w in zip(pts,pts[1:],ws):
                dx,dy=nx-x,ny-y
                d2=dx*dx+dy*dy
                if d2<.001:
                    continue
                t=np.clip(((self.xx-x)*dx+(self.yy-y)*dy)/d2,0,1)
                distance=np.hypot(self.xx-x-t*dx,self.yy-y-t*dy)
                coverage=np.clip((w+5.0-distance)/(6+min(w,5)),0,1)
                left=(-dy*(self.xx-x)+dx*(self.yy-y))/max(hypot(dx,dy),.01)
                bark=.52+.29*np.tanh(left/max(w,1)*1.8)
                grain=.62+.22*np.sin(.15*self.xx+.051*self.yy)+.15*self.noise
                highlight=.69*bark+.36*grain+.1
                old=coverage>strength
                strength[old]=coverage[old]
                color[old]=(tone*highlight)[old]
                mark=0 if abs(dx)>abs(dy)*1.05 else 1 if dx*dy<0 else 2
                glyph[old]=3 if w>=13 else mark
        keep=strength>.14
        x,y=self.xx[keep],self.yy[keep]
        inks=[]
        chars=[]
        for b,s,k,seed in zip(color[keep],strength[keep],glyph[keep],self.noise[keep]):
            ch=("-:","/;","\\;","MW#%#H&o")[k]
            chars.append(ch[int(seed*47)%len(ch)])
            pal=WOOD[min(2,int(b*2.6))]
            inks.append(tint(pal,(.65+.45*b)*s**.7))
        return x,y,tuple(chars),tuple(inks)

    def make_blossoms(self):
        front=np.zeros(self.xx.shape)
        back=np.zeros(self.xx.shape)
        heat=np.zeros(self.xx.shape)
        tinting=np.zeros(self.xx.shape)
        for x,y,rx,ry,w,frontness,phase in self.clumps:
            xx=(self.xx-x)/rx
            yy=(self.yy-y)/ry
            ang=np.arctan2(yy,xx)
            petal=.93+.13*np.sin(ang*5+phase)+.072*np.sin(ang*9-phase)
            r2=(xx*xx+yy*yy)/petal**2
            cloud=w*np.exp(-r2*2.1)*np.clip((1.53-r2)/.52,0,1)
            lit=cloud*np.clip(.82-.49*yy-.13*xx,.35,1.32)
            heat+=lit
            tinting+=cloud*(.19+.81*frontness)
            (front if frontness>.46 else back)[:]+=cloud
        combined=front+back
        porous=(.60+.40*self.noise)*(.71+.29*np.cos(self.xx*.054+self.yy*.095)**2)
        lighting=np.clip((1-np.exp(-heat*.85))*porous*1.48,0,1)
        shade=np.clip(tinting/np.maximum(.0001,combined)*.34+lighting*.83,0,1)
        positions=shade*(len(PINKS)-1)
        lower=np.minimum(positions.astype(int),len(PINKS)-2)
        palette=PINKS[lower]*(1-(positions-lower)[...,None])+PINKS[lower+1]*(positions-lower)[...,None]
        colors=np.minimum(255,np.round(palette*(.35+.78*lighting[...,None])/5)*5).astype(np.uint8)
        leaves=(self.noise>.83)&(lighting<.53)&(combined>.24)
        colors[leaves]=np.clip(np.array([146,135,111])*lighting[leaves,None]**.56*1.47,
                              0,255).astype(np.uint8)
        threshold=.093+.15*(1-self.noise)**2
        occupied=lighting>threshold
        ramps=np.minimum(len(BLOSSOMS)-1,(lighting*7.7+self.noise*6).astype(int))
        out=[]
        for mask in (occupied&(front<=back),occupied&(front>back)):
            x,y=self.xx[mask],self.yy[mask]
            chars=tuple(("v" if leaf else BLOSSOMS[i]) for leaf,i in zip(leaves[mask],ramps[mask]))
            inks=tuple(map(tuple,colors[mask]))
            out.append((x,y,chars,inks,lighting[mask]))
        return tuple(out)

    def _flowers(self,tela,estado,layer):
        x,y,chars,inks,light=layer
        x,y=flex(x,y,estado)
        for px,py,ch,ink,power in zip(x,y,chars,inks,light):
            char(tela,ch,px,py,ink,23 if power>.39 else 19)

    def galhos(self,tela,estado):
        for x,y,r in ((282,349,176),(443,253,184),(659,315,171),(789,468,150)):
            px,py=flex(x,y,estado)
            glow(tela,px,py,r,(224,78,161),.147)
        self._flowers(tela,estado,self.blossom_layers[0])
        x,y,chars,inks=self.bark
        x,y=flex(x,y,estado)
        for px,py,ch,ink in zip(x,y,chars,inks):
            char(tela,ch,px,py,ink,22)

    def flores(self,tela,estado):
        self._flowers(tela,estado,self.blossom_layers[1])
