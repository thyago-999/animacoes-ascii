"""Dragão oriental procedural, desenhado em células de caracteres ASCII."""
from dataclasses import dataclass
from math import atan2, cos, hypot, pi, sin, tau
import numpy as np

from functools import lru_cache
from painel_dragao import pg, char, glow, tint
from trajetoria import Rota

COLS, ROWS = 90, 72
DX, DY = 12, 15
JADE = np.array([50, 181, 154],float)
INK = np.array([14, 57, 74],float)
GOLD = np.array([255,203,112],float)
PEARL = np.array([223,249,212],float)
MANE = (235,101,73)
RAMP = ".,:;+xovXOH#%@"
MANE_SHAPE=((-34,-55),(-52,-67),(-81,-61),(-103,-41),(-78,-35),
            (-108,-23),(-75,-9),(-99,4),(-71,8),(-92,31),
            (-60,27),(-76,48),(-40,45),(-47,65),(-17,55),
            (3,38),(12,-39))
SKULL=((-49,7),(-57,-22),(-41,-48),(-19,-57),(11,-60),(36,-47),
       (64,-29),(96,-26),(124,-35),(144,-28),(154,-17),(153,-2),
       (137,11),(111,9),(83,22),(55,30),(27,41),(-4,46),(-30,34))
SNOUT=((68,-24),(88,-23),(127,-32),(144,-26),(154,-14),(148,0),
       (130,8),(105,6),(84,18),(65,16),(54,2))
JAW=((-32,17),(9,17),(32,24),(70,18),(104,5),(141,4),(143,14),
     (117,28),(78,43),(37,53),(1,54),(-22,43),(-38,32))
MOUTH=((12,20),(41,20),(70,12),(109,0),(140,-4),(135,9),
       (111,15),(71,26),(38,33),(18,31))
CREST=((-53,-26),(-47,-48),(-25,-69),(-8,-59),(14,-73),
       (31,-53),(50,-38),(40,-27),(22,-45),(-4,-40),(-23,-20))


def mix(a,b,q):
    return a+(b-a)*q[...,None]


def enclosed(x,y,points):
    inside=np.zeros(x.shape,dtype=bool)
    a,b=points[-1]
    for c,d in points:
        if d!=b:
            inside^=((b>y)!=(d>y))&(x<(c-a)*(y-b)/(d-b)+a)
        a,b=c,d
    return inside


@lru_cache(maxsize=12)
def head_mesh(poly,low,high,phase):
    u,v=np.meshgrid(np.arange(-115,160,11),np.arange(-78,69,13))
    mask=enclosed(u,v,poly)
    x,y=u[mask],v[mask]
    shine=np.clip(.53-.0042*y+.21*np.sin(x*.041+phase)+
                  .125*np.cos(x*.22+y*.27+phase),.10,1.)
    rgb=np.clip(np.rint(mix(np.array(low),np.array(high),shine)/4)*4,0,255).astype(np.uint8)
    codes=np.clip((shine*8+(np.rint(x*.69+y*.26).astype(int)%5)).astype(int),0,len(RAMP)-1)
    return x,y,tuple(RAMP[k] for k in codes),tuple(map(tuple,rgb))


def draw_line(tela,points,color,size=23,step=10):
    for a,b in zip(points,points[1:]):
        dx,dy=np.asarray(b)-a
        n=max(1,int(round(hypot(dx,dy)/step)))
        ch="-" if abs(dy)<.32*abs(dx) else "|" if abs(dx)<.30*abs(dy) else "/" if dx*dy<0 else "\\"
        for j in range(n):
            x,y=a+(np.asarray(b)-a)*j/n
            char(tela,ch,x,y,color,size)


@dataclass
class Pose:
    points: np.ndarray
    tangent: np.ndarray
    normal: np.ndarray
    size: np.ndarray
    phase: float
    depth: np.ndarray
    lead: np.ndarray


class Dragao:
    def __init__(self,duracao):
        self.duration=duracao
        self.rota=Rota()
        self.s=np.linspace(0,1,151)
        self.breadth=np.interp(self.s,[0,.10,.27,.49,.69,.86,1.],
                              [40,44,42,34,26,15,2.5])
        self.xx,self.yy=np.meshgrid((np.arange(COLS)+.5)*DX,(np.arange(ROWS)+.5)*DY)
        skin=[]
        for i in range(0,len(self.s),2):
            n=max(1,round(2*self.breadth[i]/12.1))
            for j in range(n):
                q=(j+.52+(i%4)*.037)*2/n-1
                variation=(i*71+j*137+i*j*19)%97/97
                skin.append((i,q,variation))
        self.skin=np.array(skin,float)
        self.ids=self.skin[:,0].astype(int)

    def voar(self,t):
        p=t*tau/self.duration
        s=self.s
        travel=self.rota.length*(t/self.duration+.044*np.sin(p-.58)+.012*np.sin(2*p))
        past=travel+119-1055*s
        world=self.rota.pontos(past)
        path=self.rota.pontos(past+5)-self.rota.pontos(past-5)
        lateral=np.column_stack((-path[:,1],path[:,0]))
        lateral/=np.linalg.norm(lateral,axis=1)[:,None]
        # A cabeça abre a curva. O restante do corpo percorre o mesmo caminho.
        wave=(4+45*s**1.44)*np.sin(2*p-10.7*s+.52)
        wave+=(1+10*s)*np.sin(3*p-12.3*s)
        wave+=21*s*np.sin(p-4.5*s)
        world[:,:2]+=lateral*wave[:,None]
        world[:,2]+=16*np.sin(2*p-6.0*s)
        scale=1+world[:,2]*.00090
        points=world[:,:2]*scale[:,None]+np.array((538,536))
        direction=-np.gradient(points,axis=0)
        direction/=np.linalg.norm(direction,axis=1)[:,None]
        normals=np.column_stack((-direction[:,1],direction[:,0]))
        width=self.breadth*scale
        width*=1+.027*np.sin(2*p-8.7*s+.5)
        look=self.rota.pontos(np.array([past[0]-37,past[0]+44]))
        lead=.75*(look[1,:2]-look[0,:2])+direction[0]*20
        return Pose(points,direction,normals,width,p,world[:,2],lead)

    def escamas(self,tela,pose,t):
        # Cada glifo acompanha uma escama, inclusive quando o dorso se dobra.
        i=self.ids
        q=self.skin[:,1]
        pattern=self.skin[:,2]
        points=pose.points[i]+pose.normal[i]*(q*pose.size[i])[:,None]
        cross=np.sqrt(np.maximum(0,1-q*q))
        key=-.36*pose.normal[i,0]-.80*pose.normal[i,1]
        illumination=np.clip(.26+.56*cross+.28*q*key+.14*pattern,.12,1.10)
        belly=np.clip((q-.08)*2.17,0,1)**1.19
        base=mix(INK,JADE,np.clip(.18+.85*illumination,0,1))
        base=mix(base,GOLD,belly*.92)
        stripes=(.5+.5*np.cos(i*.54+q*13))**7
        shine=np.clip((.25*stripes+.23*pattern**3)*illumination,0,.39)
        base=mix(base,PEARL,shine)
        dim=np.clip(.89+pose.depth[i]*.0017,.68,1.13)
        rgb=np.clip(np.rint(base*(illumination*dim)[:,None]/5)*5,0,255).astype(np.uint8)
        ramps=np.clip((5.8+7.9*pattern-3.4*np.abs(q)).astype(int),0,len(RAMP)-1)
        for j in np.argsort(pose.depth[i]):
            x,y=points[j]
            size=23 if pose.size[i[j]]>9 else 18
            char(tela,RAMP[ramps[j]],x,y,tuple(rgb[j]),size)
        for i in range(4,143,4):
            radius=pose.size[i]
            root=pose.points[i]-pose.normal[i]*(radius*.83)
            length=6+radius*.36
            tip=root-pose.tangent[i]*(5+radius*.23)-pose.normal[i]*length
            w=.49+.27*(pose.depth[i]+160)/320
            char(tela,"^",tip[0],tip[1],tint((203,180,102),w),21)
        self._cauda(tela,pose)

    def _cauda(self,tela,pose):
        tip=pose.points[-1]
        t=pose.tangent[-1]
        n=pose.normal[-1]
        for k in range(7):
            q=(k-3)/3
            spine=[]
            for u in np.linspace(0,1,9):
                wave=9*u*sin(pose.phase*3+u*4+q)
                spine.append(tip-t*(u*(40+32*(1-abs(q))))+n*(u**.8*32*q+wave))
            draw_line(tela,spine,tint((229,151,78),.38+(1-abs(q))*.43),22,12)

    def garras(self,tela,pose,perto):
        side=1 if perto else -1
        for limb,i in enumerate((37,92)):
            root=pose.points[i]+side*pose.normal[i]*pose.size[i]*.50
            along,across=pose.tangent[i],pose.normal[i]*side
            bend=sin(pose.phase*2-3.48*limb+side*.96)
            knee=root+across*(36-6*bend)-along*(22+12*bend)
            wrist=knee+across*(22+7*bend)+along*(4+13*bend)
            ink=(119,196,150) if perto else (70,124,108)
            for j in range(7):
                f=j/6
                center=root*(1-f)**2+knee*2*f*(1-f)+wrist*f*f
                width=13-8*f
                for index,sideways in enumerate((-1,0,1) if j<4 else (-.51,.56)):
                    x,y=center+along*width*sideways
                    char(tela,"o#vX%"[(j*3+index)%5],x,y,
                         tint(ink,.63+.29*cos(j*4.7+sideways)**2),21)
            draw_line(tela,[root+along*11,knee+along*8,wrist+along*5],
                      tint((187,207,139),.75 if perto else .40),20,11)
            for k in range(3):
                base=wrist+along*(k-1)*9
                tip=base+across*(17-3*k)+along*(14+6*k)
                bend=tip-across*5+along*9
                draw_line(tela,[base,tip,bend],tint((239,204,135),.83 if perto else .52),21,8.4)
                char(tela,"'",bend[0],bend[1],tint((250,229,171),.75 if perto else .38),17)

    def cabeca(self,tela,pose,t):
        p=pose.points[0]+pose.tangent[0]*12
        # A mandíbula acompanha a direção do pescoço, com inclinação amortecida.
        d=pose.lead
        angle=atan2(d[1],d[0])+.058*sin(pose.phase*2-.58)
        ux=np.array((cos(angle),sin(angle)))
        uy=np.array((-sin(angle),cos(angle)))
        scale=1.03+pose.depth[0]*.00094
        height=1.16
        def world(x,y):
            return p+(ux*x+uy*y*height)*scale

        def shape(vertices,low,high,phase=0,dim=.0):
            uq,vq,marks,inks=head_mesh(vertices,low,high,phase)
            xys=p+(uq[:,None]*ux+vq[:,None]*uy*height)*scale
            stamp=pg.Surface((12,14))
            if dim:
                stamp.fill((round(255*(1-dim)),)*3)
            for (x,y),ch,col in zip(xys,marks,inks):
                if dim:
                    tela.blit(stamp,(round(x)-6,round(y)-7),special_flags=pg.BLEND_RGB_MULT)
                char(tela,ch,x,y,col,22)

        def line(points,ink,size=20,step=9):
            draw_line(tela,[world(x,y) for x,y in points],ink,size,step)

        # Chifres e orelhas ficam atrás da crina.
        for i,offset in enumerate((-13,15)):
            color=(164,133,86) if i==0 else (248,212,137)
            points=[(-18+offset,-43),(-27+offset,-75),(-54+offset,-109),(-78+offset,-114)]
            line(points,color,23)
            line([(-26+offset,-73),(-57+offset,-71),(-72+offset,-85)],color,22)
            line([(-44+offset,-95),(-43+offset,-123),(-54+offset,-137)],color,22)
        shape(MANE_SHAPE,(99,48,58),(255,125,80),2.21,.42)
        for k in range(11):
            u=k/10
            root=(-31-12*sin(pi*u),-51+u*97)
            y=13*sin(11*u-2.8*pose.phase)*(u+.21)
            tip=(-79-42*sin(u*pi+.38),root[1]+y)
            line((root,(tip[0]+25,(tip[1]+root[1])*.5),tip),
                 tint(MANE,.65+.29*u),20,11)
        shape(SKULL,(33,102,98),(144,217,161),.31,.81)
        shape(JAW,(69,77,51),(242,191,102),3.25,.62)
        shape(CREST,(84,100,65),(250,198,110),1.21,.56)
        shape(SNOUT,(62,135,115),(211,228,167),4.3,.64)
        shape(MOUTH,(13,29,38),(66,40,43),0,.88)
        line([(27,32),(65,30),(107,17),(136,9)],(248,190,111),20)
        for x,y in ((65,20),(82,14),(106,8)):
            px,py=world(x,y)
            char(tela,"v",px,py,(249,231,174),19)
        line([(-35,-9),(-9,-32),(22,-41),(45,-30)],(235,210,124),22)
        line([(-26,14),(-7,2),(15,-6)],(185,229,154),22)
        eye=world(27,-25)
        glow(tela,*eye,35,(255,183,66),.50)
        char(tela,"O",*eye,(255,183,58),32)
        char(tela,".",*(eye+np.array((-2,-6))),(255,251,208),26)
        nostril=world(126,-17)
        char(tela,":",*nostril,(123,64,50),20)
        for i,side in enumerate((-1,1)):
            pts=[]
            for s in np.linspace(0,1,16):
                wave=sin(pose.phase*3-6*s+i)*s
                x=132+86*sin(s*pi*.83)-58*s*s
                y=3+side*(s*29+s*s*13)+wave*30
                pts.append((x,y))
            line(pts,(255,216,134) if i else (192,186,133),21,11)
