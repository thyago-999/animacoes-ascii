"""Disco espiral em ASCII, com poeira, aglomerados e um núcleo dourado."""
from math import cos, sin, pi, tau, radians

import numpy as np

from painel_galaxia import Editor, W, H, pg, char, glow, tint

CX, CY = 539, 527
COLS, ROWS = 82, 64
DX, DY = 13, 16.5
ROTACAO = radians(32)
RAMP = ".,:;+-=xv*oO#%@"
PALE = (215, 234, 255)
CYAN = np.array([35, 234, 248], dtype=np.float32)
VIOLET = np.array([166, 64, 252], dtype=np.float32)
GOLD = np.array([255, 222, 31], dtype=np.float32)


def gauss(x):
    return np.exp(-x*x)


def angle_delta(x):
    return (x+pi)%tau-pi


def mesa(radius):
    return np.clip((565-radius)/142,0,1)


class Galaxia:
    def __init__(self, duration, inclination):
        self.tela = pg.Surface((W,H))
        self.painel=Editor(duration)
        self.ca, self.sa=cos(ROTACAO), sin(ROTACAO)
        self.ci, self.si=cos(inclination), sin(inclination)
        self.xx,self.yy=np.meshgrid((np.arange(COLS)+.5)*DX,
                                    (np.arange(ROWS)+.5)*DY)
        x,y=self.xx-CX,self.yy-CY
        u=x*self.ca+y*self.sa
        v=(-x*self.sa+y*self.ca)/self.ci
        self.r=np.hypot(u,v)
        self.az=np.arctan2(v,u)
        self.u,self.v=u,v
        i,j=np.meshgrid(np.arange(COLS),np.arange(ROWS))
        self.noise=(np.sin(i*73.15+j*115.31)*44133.237)%1
        self.sketch=(i*47+j*23)%17
        self.sky=self.fundo()
        self.rng = np.random.default_rng(314)
        n=920
        r=self.rng.beta(1.52,1.23,n)*510+14
        arm=self.rng.integers(0,2,n)*pi
        scatter=self.rng.normal(0,.32,n)+self.rng.normal(0,22,n)/np.maximum(r,75)
        az=-self.enrolar(r)+arm+scatter
        z=self.rng.normal(0,8,n)
        strength=self.rng.uniform(.23,1,n)*(1-.18*r/540)
        phase=self.rng.uniform(0,tau,n)
        self.estelar = (r,az,z,strength,phase)
        n=440
        self.distantes=tuple(zip(
            self.rng.uniform(8,1072,n),
            self.rng.uniform(24,1048,n),
            self.rng.uniform(0,tau,n),
            self.rng.uniform(.16,.83,n),
        ))
        self.luminosas=((148,163,0.7),(887,175,2.1),(924,372,1.6),
                        (200,505,3.4),(843,759,3.8),(336,900,5.3),
                        (936,899,1.0),(570,245,1.4))

    @staticmethod
    def enrolar(r):
        return 3.29*np.log1p(r/77) - 1.64

    def fundo(self):
        x=np.arange(0,W,5,dtype=np.float32)[:,None]
        y=np.arange(0,1100,5,dtype=np.float32)[None,:]
        u=(x-CX)/540
        v=(y-CY)/540
        r=np.hypot(u,v)
        curtain=(.55 + .13*np.sin(13*u-8*v) + .18*np.sin(7*u+13*v)
                     + .14*np.cos(19*u-17*v))
        blue=gauss((u-.31)/.62)*gauss((v+.32)/.56)
        purple=gauss((u+.27)/.67)*gauss((v-.43)/.57)
        plume=gauss((v-.66*u+.07*np.sin(18*u))/.22)*gauss(u/.84)
        edge=np.clip(1.24-r*.69,0,1)
        colored=(blue[...,None]*[1,15,43]+purple[...,None]*[23,4,54] +
                 (plume*curtain)[...,None]*[14,16,46])
        blue_black=np.array([1,2,7],dtype=np.float32)
        rgb=(blue_black+colored)*edge[...,None]*(np.clip((1100-y)/135,0,1))[...,None]
        small=pg.surfarray.make_surface(np.clip(rgb,0,255).astype(np.uint8))
        return pg.transform.smoothscale(small,(W,1100))

    def ceu(self,t):
        self.tela.fill((0,0,0))
        self.tela.blit(self.sky,(0,0))
        for i,(x,y,phase,power) in enumerate(self.distantes):
            twinkle = .77 + .20*sin(phase+1.4*t)
            f=tint(PALE,power*twinkle)
            mark="." if power<.67 else "+.:"[i%3]
            char(self.tela,mark,x,y,f,13+round(power*10))
        return self.tela

    def bracos(self,giro):
        r=self.r
        angle=self.az-giro
        phase=angle+self.enrolar(r)+.07*np.sin(r/49+angle*3)
        a=angle_delta(phase)
        b=angle_delta(phase-pi)
        seam=np.where(abs(a)<abs(b),a,b)
        outro=np.where(abs(a)<abs(b),b,a)
        distance=seam*np.maximum(r,38)
        fork=(seam-.47-.04*np.sin(r/65))*np.maximum(r,39)
        width=29+.128*r

        ridge=gauss(distance/width)
        body=gauss((distance-0.075*r)/(48+.125*r))
        outer_fork=gauss(fork/(23+.049*r))*np.clip((r-218)/160,0,1)
        far_arm=gauss(outro*r/(35+.093*r))
        envelope=mesa(r)
        inner=np.clip((r-39)/128,0,1)
        turbulence=(.73+.12*np.sin(.043*r+angle*4)
                    +.09*np.cos(.076*r-angle*7)+.064*np.sin(.12*r+angle*16))
        lane=gauss((distance+.12*r)/(7.5+.040*r))*.37*inner
        arms=(.70*ridge+.45*body+.42*outer_fork+.11*far_arm)
        arms*=turbulence*(1-lane)*envelope
        disk=(.13+.12*gauss((r-289)/155))*envelope*(
             .77+.12*np.cos(r*.064+angle*4.2)+.09*np.sin(angle*7-r*.037))
        middle=.20*gauss(r/147)
        nucleus=1.40*gauss(self.u/41)*gauss(self.v/29)
        atmosphere=.32*gauss(self.u/78)*gauss(self.v/61)
        light=arms*inner+disk+middle+atmosphere+nucleus

        blue = .51+.35*np.cos(angle+.45)+.12*np.sin(r*.016+angle*2)
        blue=np.clip(blue,0,1)
        copper=np.clip(1.37*gauss(self.u/48)*gauss(self.v/39),0,1)
        inner_aqua=gauss((r-91)/51)*(.37+ridge*.29)
        blue=np.clip(blue*(1-inner_aqua)+inner_aqua,0,1)
        rgb=VIOLET+(CYAN-VIOLET)*blue[...,None]
        gamma=np.clip((ridge-.64)*.57+(.29*gauss((r-176)/120)),0,.46)
        rgb=rgb*(1-gamma[...,None])+np.array([196,221,255])*gamma[...,None]
        rgb=rgb*(1-copper[...,None])+GOLD*copper[...,None]
        return light,rgb

    def halo(self,tela,field,palette):
        coverage=(1-np.exp(-field*1.65))
        rgb=np.minimum(255,palette*coverage[...,None]*.60)
        surf=pg.surfarray.make_surface(rgb.astype(np.uint8).transpose(1,0,2))
        smooth=pg.transform.smoothscale(surf,(45,37))
        tela.blit(pg.transform.smoothscale(smooth,(COLS*DX,round(ROWS*DY))),
                  (0,0),special_flags=pg.BLEND_RGB_ADD)

    def ascii(self,tela,field,palette):
        power=np.clip(field*(.77+.49*self.noise),0,1)
        spread=np.clip((power-.07)*1.38,0,1)
        ramps=np.minimum(len(RAMP)-1,(spread*9.3+self.sketch%5).astype(int))
        ink=np.minimum(255,np.rint(palette * (spread[...,None]**.77)*.90 /9)*9
                        ).astype(np.uint8)
        rows,cols=np.nonzero(power > (.132+.069*self.noise))
        for j,i in zip(rows,cols):
            size=24 if power[j,i]>.35 else 21
            char(tela,RAMP[ramps[j,i]],self.xx[j,i],self.yy[j,i],tuple(ink[j,i]),size)

    def nucleo(self,tela,t):
        pulse=.85+.09*sin(t*1.54)+.05*cos(t*3.3)
        glow(tela,CX,CY,133,(21,225,250),pulse*.36)
        glow(tela,CX,CY,77,(255,191,17),pulse*.65)
        for x,y,ch,b in ((0,0,"@",1),(-14,-8,"#",.94),(14,8,"#",.94),
                          (-26,-18,"*",.68),(26,18,"*",.68),
                          (-14,9,"+",.60),(14,-9,"+",.60)):
            char(tela,ch,CX+x,CY+y,tint((255,239,59),b*pulse),28)

    def estrelas(self,tela,giro,t):
        r,az,z,brightness,p=self.estelar
        phi=az+giro
        u=r*np.cos(phi)
        d=r*np.sin(phi)
        v=d*self.ci-z*self.si
        x=CX+u*self.ca-v*self.sa
        y=CY+u*self.sa+v*self.ca
        visible=(1-.49*gauss(r/85))*np.clip((569-r)/150,0,1)
        level=brightness*(.82+.17*np.sin(p+t*2.1))*visible
        colors=((243,246,255),(142,246,255),(243,224,255))
        for i,(px,py,k) in enumerate(zip(x,y,level)):
            ch="." if k<.46 else "+" if k<.69 else "*"
            size=14 if k<.46 else 20 if k<.69 else 24
            char(tela,ch,px,py,tint(colors[i%3],k),size)
        for i,(x,y,p) in enumerate(self.luminosas):
            pulse=(.5+.5*sin(t*1.17+p))**2
            c=((112,232,255),(220,166,255),(235,243,255))[i%3]
            glow(tela,x,y,42,c,.20+.38*pulse)
            char(tela,"*",x,y,tint(c,.67+.33*pulse),23)
            for dx,dy,g in ((-13,0,"-"),(13,0,"-"),(0,-14,"|"),(0,14,"|")):
                char(tela,g,x+dx,y+dy,tint(c,.35*pulse),19)

    def editor(self,tela,t):
        self.painel.draw(tela,t)
