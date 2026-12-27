"""Carpa koi em ASCII com espinha ondulante, escamas e nadadeiras."""
from dataclasses import dataclass
from math import cos, sin, tau, pi, hypot, atan2
import numpy as np

from painel_koi import pg, char, tint

DX, DY = 12, 15
COLS, ROWS = 90, 72
SCALE = ".,:;+xvoO0#%@"
KNOTS=np.array([0,.025,.08,.165,.28,.40,.55,.69,.80,.9,1.])
WIDTHS=np.array([13,30,51,71,82,80,66,48,31,17,11])
SPAN=424

# As manchas acompanham as coordenadas da pele quando o corpo se dobra.
PATCHES=((.166,-.18,.135,.92,.4),(.415,.31,.108,1.02,1.62),
         (.583,-.61,.118,.75,3.1),(.743,.15,.086,1.17,4.24),
         (.884,-.21,.046,.64,3.52))
TAIL=((0,-9),(14,-14),(39,-29),(72,-49),(108,-64),(125,-61),
      (120,-49),(94,-25),(82,-5),(85,6),(109,40),(126,55),
      (118,62),(93,58),(66,43),(36,25),(13,14),(0,9))
SIDE_FIN=((0,0),(-17,9),(-30,29),(-32,47),(-17,58),(5,62),
          (25,49),(43,23),(37,4),(18,-1))


def unit(angle):
    return np.array([cos(angle),sin(angle)])


def normal(angle):
    return np.array([-sin(angle),cos(angle)])


def lerp(a,b,ratio):
    return a+(b-a)*ratio[...,None]


def polygon(xx,yy,vertices):
    inside=np.zeros(xx.shape,bool)
    a,b=vertices[-1]
    for c,d in vertices:
        crosses=(b>yy)!=(d>yy)
        if d!=b:
            inside^=crosses&(xx<(c-a)*(yy-b)/(d-b)+a)
        a,b=c,d
    return inside


@dataclass
class Postura:
    pontos: np.ndarray
    rumo: np.ndarray
    passo: float
    indices: tuple
    s: np.ndarray
    lado: np.ndarray
    cobertura: np.ndarray


class Carpa:
    def __init__(self,duracao):
        self.duracao=duracao
        self.track=np.linspace(0,1,81)
        self.xx,self.yy=np.meshgrid((np.arange(COLS)+.5)*DX,(np.arange(ROWS)+.5)*DY)
        self.col=np.array((255,240,203),float)
        self.back=np.array((102,153,168),float)
        self.red=np.array((235,35,25),float)
        self.orange=np.array((255,116,55),float)
        self.ink=np.array((37,46,67),float)

    def espinha(self,t):
        time=t/self.duracao
        stroke=tau*time*9+.42*sin(tau*time)
        angle=tau*time-1.38+.027*sin(stroke-.8)
        x=538+198*cos(angle)+25*cos(2*angle+.5)
        y=539+226*sin(angle)-12*sin(2*angle)
        dx=-198*sin(angle)-50*sin(2*angle+.5)
        dy=226*cos(angle)-24*cos(2*angle)
        direction=atan2(dy,dx)
        # A flexão cresce da cabeça para o pedúnculo da cauda.
        s=self.track
        bend=-(.61+.094*cos(2*angle+.61))*s**1.73
        sweep=(.042+.49*s**1.92)*np.sin(stroke-6.9*s+.24)
        head=direction+.054*sin(stroke+.3)
        headings=head+bend+sweep
        segments=np.c_[np.cos(headings),np.sin(headings)]
        step=SPAN*(segments[:-1]+segments[1:])/(2*(len(s)-1))
        points=np.vstack(([0.,0.],-np.cumsum(step,axis=0)))
        points-=points[32].copy()
        points+=np.array([x,y])
        return points,headings,stroke

    def nadar(self,t):
        pos,angles,step=self.espinha(t)
        lo,hi=pos.min(axis=0)-91,pos.max(axis=0)+91
        rows,cols=np.nonzero((self.xx>lo[0])&(self.xx<hi[0])&
                             (self.yy>lo[1])&(self.yy<hi[1]))
        x,y=self.xx[rows,cols],self.yy[rows,cols]
        ux,uy=np.diff(pos,axis=0).T
        ox=x[:,None]-pos[:-1,0]
        oy=y[:,None]-pos[:-1,1]
        f=np.clip((ox*ux+oy*uy)/(ux*ux+uy*uy),0,1)
        px,py=ox-ux*f,oy-uy*f
        nearest=np.argmin(px*px+py*py,axis=1)
        i=np.arange(len(rows))
        s=(nearest+f[i,nearest])/(len(pos)-1)
        heading=angles[nearest]
        v=-px[i,nearest]*np.sin(heading)+py[i,nearest]*np.cos(heading)
        dist=np.hypot(px[i,nearest],py[i,nearest])
        radius=np.interp(s,KNOTS,WIDTHS)
        cover=np.clip((radius+3.8-dist)/9,0,1)
        return Postura(pos,angles,step,(rows,cols),s,v/radius,cover)

    def sombra(self,tela,pose):
        attenuation=np.full((ROWS,COLS),255,dtype=np.uint8)
        attenuation[pose.indices]=np.rint(255-81*pose.cobertura).astype(np.uint8)
        channels=np.repeat(attenuation.T[...,None],3,axis=2)
        stamp=pg.surfarray.make_surface(channels)
        stamp=pg.transform.smoothscale(stamp,(COLS*DX,ROWS*DY))
        tela.blit(stamp,(9,16),special_flags=pg.BLEND_RGB_MULT)

    def _fin(self,tela,point,angle,verts,base,span,*,flip=1,scale=1):
        u=self.xx-point[0]
        v=self.yy-point[1]
        a=-(u*cos(angle)+v*sin(angle))/scale
        b=(-u*sin(angle)+v*cos(angle))*flip/scale
        visible=polygon(a,b,verts)
        if not np.any(visible): return
        aa,bb=a[visible],b[visible]
        ray=np.arctan2(bb,aa+19)
        vein=(.5+.5*np.cos(ray*21))**6
        taper=np.clip(1-np.hypot(aa,bb)/(span+28),.12,1)
        shear=.72+.28*np.cos(ray*5.7)**2
        shade=(.67+.31*vein)*(.66+.34*taper)*shear
        for x,y,xx,yy,value in zip(self.xx[visible],self.yy[visible],aa,bb,shade):
            ch="/\\-~:v"[(int(abs(xx)*1.53)+int(yy*1.23))%6]
            char(tela,ch,x,y,tint(base,value),22)

    def nadadeiras(self,tela,pose,t):
        # As peitorais abrem em fases alternadas para corrigir a direção.
        for side in (-1,1):
            for i,span,factor in ((54,55,.64),(20,94,1.18)):
                heading=pose.rumo[i]
                spread=.87+.15*cos(pose.passo+.78*side+(i*.095))
                anchor=pose.pontos[i]+normal(heading)*side*(35 if i==54 else 55)
                angle=heading+side*(.30+.19*sin(pose.passo+.74*side))
                self._fin(tela,anchor,angle,SIDE_FIN,(251,213,171),span,
                          flip=side,scale=spread*factor)
        root=pose.pontos[-1]
        sweep=.20*sin(pose.passo-6.2)+.10*sin(pose.passo*2-2.3)
        self._fin(tela,root,pose.rumo[-1]+sweep,TAIL,(255,199,148),154,scale=1.12)
        rays=pose.rumo[-1]+sweep
        for side in (-1,1):
            for k in range(1,10):
                f=k/10
                point=root-unit(rays)*f*131+normal(rays)*side*(8+53*f**1.28)
                char(tela,"~" if k%3 else ".",point[0],point[1],
                     tint((255,222,178),.51-.20*f),17)
        # Linha curta da dorsal, sobre o dorso visto de cima.
        for k in range(24,56,2):
            x,y=pose.pontos[k]+normal(pose.rumo[k])*(-4+3*sin(pose.passo-.19*k))
            char(tela,";" if k%4 else ":",x,y,tint((192,219,199),.46),18)

    def escamas(self,tela,pose,t):
        r,c=pose.indices
        s,q,cover=pose.s,pose.lado,pose.cobertura
        active=cover>.035
        x,y=self.xx[r,c],self.yy[r,c]
        surface=np.sqrt(np.clip(1-q*q,0,1))
        bank=.09+.11*cos(t*tau/self.duracao+1.2)+.06*sin(pose.passo-.4)
        shell=np.clip(.32+.70*surface+(.16+bank)*q,0,1.08)
        shell*=.86+.14*np.sin(s*148+q*14.5)**2
        pearl=lerp(self.back,self.col,np.clip(.91*surface+.20,0,1))
        red=lerp(self.red,self.orange,np.clip(.09+.47*surface+.13*np.cos(s*25),0,1))
        patch=np.zeros_like(s)
        for sp,qp,length,width,phase in PATCHES:
            u,v=(s-sp)/length,(q-qp)/width
            angle=np.arctan2(v,u)
            edge=.91+.14*np.sin(angle*5+phase)+.10*np.cos(angle*9+s*36)
            patch=np.maximum(patch,np.clip((1.08-(u*u+v*v)/edge**2)*3,0,1))
        rgb=lerp(pearl,red,patch)
        fleck=np.exp(-(((s-.52)/.042)**2+((q+.73)/.23)**2))
        fleck+=.78*np.exp(-(((s-.32)/.027)**2+((q-.88)/.27)**2))
        rgb=lerp(rgb,self.ink,np.clip(fleck*.92,0,1))
        eyes=np.zeros_like(s)
        for side in (-1,1):
            ex,ey=pose.pontos[9]+normal(pose.rumo[9])*side*42
            eye=np.exp(-(((x-ex)/10.4)**2+((y-ey)/11.0)**2))
            eyes=np.maximum(eyes,eye)
        rgb=lerp(rgb,self.ink,np.clip(eyes*.98,0,1))
        f0=(.5+.5*np.sin(x*.048+y*.021+t*1.11))**8
        f1=(.5+.5*np.cos(y*.057-x*.018+t*.91))**7
        scales=np.cos(s*166+q*15)*np.cos(q*21+s*16)
        light=np.clip(shell*(.91+.11*scales)+(.18*f0+.12*f1)*surface,.1,1.12)
        level=light*cover**.6*(1-.42*eyes)
        rgb=np.clip(np.round(rgb*level[...,None]/5)*5,0,255).astype(np.uint8)
        n=np.minimum(len(SCALE)-1,(level*8.7 + (s*424+q*23).astype(int)%5).astype(int))
        for xx,yy,code,ink,w in zip(x[active],y[active],n[active],rgb[active],cover[active]):
            # Um pouco da água ainda aparece entre os glifos nas bordas.
            char(tela,SCALE[code],xx,yy,tuple(ink),23 if w>.43 else 18)

    def rosto(self,tela,pose):
        p=pose.pontos
        for side in (-1,1):
            eye=p[9]+normal(pose.rumo[9])*side*42
            char(tela,"o",eye[0],eye[1],(148,125,85),22)
            char(tela,".",eye[0]-2,eye[1]-4,(245,222,166),20)
            for i in range(4):
                twig=p[1]+unit(pose.rumo[1])*(8+6*i)+normal(pose.rumo[1])*side*(14+5.5*i)
                char(tela,"." if i%2 else "'",twig[0],twig[1],tint((248,206,159),.63-i*.11),15)
        mouth=p[1]+unit(pose.rumo[1])*7
        char(tela,"v",mouth[0],mouth[1],(215,139,121),20)

    def rastro(self,tela,t):
        for j in range(6):
            age=.22+j*.29
            p,heading,step=self.espinha(t-age)
            center=p[-1]-unit(heading[-1])*99
            y_axis=normal(heading[-1])
            forward=unit(heading[-1])
            intensity=(1-age/2.05)**1.5*(.73+.27*sin(step)**2)
            for side in (-1,1):
                for k in range(5):
                    v=k/4
                    x,y=center+side*y_axis*(14+(27+53*v)*age)+forward*v*(18+17*age)
                    ch="~" if k in (1,2) else "." if k%2 else "-"
                    char(tela,ch,x,y,tint((128,231,214),.68*intensity),15+(j<2)*4)
