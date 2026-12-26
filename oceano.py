"""Medusas bioluminescentes desenhadas em uma grade de caracteres ASCII."""
from math import cos, sin, pi, tau
from random import Random

import numpy as np

from painel_aguas_vivas import Editor, W, H, pg, char, glow, tint, ease

COLS, ROWS = 88, 67
DX, DY = 12, 16
RAMP = ".,:;=+xv*oO0#%@"
PALETTES = (
    ((43,196,255),(167,245,255),(230,121,253)),
    ((164,81,255),(244,192,255),(245,108,185)),
    ((47,200,188),(145,246,214),(111,143,253)),
    ((70,129,222),(144,188,255),(184,119,255)),
    ((230,75,136),(255,189,211),(243,141,236)),
)


def cloud(value):
    return np.exp(-(value*value))


def join(parts):
    return np.concatenate(parts,axis=0)


def color(channels, palette):
    weights=channels.sum(axis=0)
    rgb=channels.reshape(3,-1).T@palette
    rgb/=np.maximum(.0001,weights.reshape(-1,1))
    return weights,rgb.reshape(ROWS,COLS,3)


SWIM_CLOCK=np.linspace(0,1,481)
# A velocidade ganha força após o fechamento e perde força durante o deslize.
SWIM_FORCE=.30+np.exp(-((SWIM_CLOCK-.356)/.14)**2)
SWIM_DISTANCE=np.r_[0,np.cumsum((SWIM_FORCE[:-1]+SWIM_FORCE[1:])*.5)]
SWIM_DISTANCE/=SWIM_DISTANCE[-1]


def swim_distance(cycle):
    return np.floor(cycle)+np.interp(cycle%1,SWIM_CLOCK,SWIM_DISTANCE)


class Medusa:
    def __init__(self,x,y,r,palette,phase,lum,seed,period,rise,drift):
        self.x,self.y,self.r,self.phase=x,y,r,phase
        self.period,self.rise,self.drift=period,rise,drift
        self.palette=np.asarray(PALETTES[palette],np.float32)
        self.lum=lum
        rng=np.random.default_rng(seed)
        n=3800
        angle=rng.uniform(0,tau,n)
        polar=rng.uniform(.04,pi*.501,n)
        noise=rng.uniform(.44,1.28,n)
        self.skin=(angle,polar,noise)
        meridians=np.arange(15).reshape(-1,1)*tau/15
        polarline=np.linspace(.15,pi/2,91).reshape(1,-1)
        self.veins=((meridians+.10*np.sin(polarline*3+meridians)).ravel(),
                    np.broadcast_to(polarline,(15,91)).ravel())
        self.lip=np.linspace(0,tau,510,endpoint=False)
        self.inner=np.linspace(0,tau,156,endpoint=False)
        n=13
        self.roots=np.arange(n).reshape(-1,1)*tau/n
        self.jelly_lengths=rng.uniform(1.25,2.39,(n,1))
        self.jelly_phase=rng.uniform(0,tau,(n,1))
        self.jelly_power=rng.uniform(.36,.76,(n,1))
        self.fan=np.linspace(0,1,126).reshape(1,-1)

    def route(self,t):
        cycle=t/self.period+self.phase
        progress=(swim_distance(cycle)-swim_distance(self.phase))*self.period/15
        current=tau*t/15+self.phase*tau
        x=self.x+self.drift*t/15+24*np.sin(current)
        y=self.y-self.rise*progress+11*np.cos(current+.8)
        return x,y

    @staticmethod
    def dome(a,p,width,depth,beat):
        rho=width*np.sin(p)*(1+.023*np.cos(a*9+p*2))
        x=rho*np.cos(a)
        z=rho*np.sin(a)
        y=-depth*np.cos(p)+.045*np.sin(a*9+beat)*np.sin(p)**4
        return x,y,z

    def samples(self,t):
        cycle=t/self.period+self.phase
        phase=tau*cycle
        pulse=ease((cycle%1-.025)/.245)*(1-ease((cycle%1-.295)/.48))
        width=1-.22*pulse
        depth=.54+.24*pulse
        pa,pp,grit=self.skin
        skin=self.dome(pa,pp,width,depth,phase)
        # A membrana fica mais clara onde a luz passa de raspão.
        profile=(.25+.75*(1-abs(np.sin(pa)*np.sin(pp)))**2.7)
        bands=.75+.25*np.cos(pp*18+pa*5)**2
        ripples=.80+.20*np.sin(pa*8+pp*16+phase)
        skin_power=(.032+.117*profile)*bands*ripples*grit
        skin_tone=np.where((profile>.73)&(grit>1.05),1,0)

        va,vp=self.veins
        veins=self.dome(va,vp,width*1.002,depth,phase)
        veins_power=.075+.218*np.sin(vp)**.72
        veins_power*=.54+.46*np.cos(va*2+vp*8-phase)**2

        a=self.lip
        lip=self.dome(a,np.full_like(a,pi/2),width,depth,phase)
        lip_power=(.67+.28*np.cos(a*10-phase)**2)*(.79+.41*np.sin(a)**2)

        mx,my,mz=[],[],[]
        petal=self.inner
        for k in range(4):
            angle=k*pi/2+.35
            rr=.29+.115*np.cos(petal)
            side=.123*np.sin(petal)
            mx.append(width*(rr*cos(angle)-side*sin(angle)))
            mz.append(width*(rr*sin(angle)+side*cos(angle)))
            my.append(-.26-.032*np.cos(petal))
        inside=(join(mx),join(my),join(mz))
        inner_power=.31+.14*np.cos(np.tile(petal,4)*2-phase)**2

        # Cada ponta segue a posição anterior do corpo com um atraso maior.
        a,q=self.roots,self.fan
        delayed=phase-q*6.25+self.jelly_phase
        drift=(.026*q+.245*q**1.3)*(np.sin(q*9-t*1.29+a*1.8)
                                   +.42*np.sin(q*17-delayed))
        rim=width*(1+.023*np.cos(a*9+pi))
        opening=(rim+.32*q)*np.cos(a)
        now_x,now_y=self.route(t)
        old_x,old_y=self.route(t-1.55*q**1.22)
        x=opening+drift+.16*q**1.5*sin(t*.47+self.phase*tau)
        x+=(old_x-now_x)/self.r
        y=self.jelly_lengths*q*(.95-.054*np.sin(delayed))
        y+=.045*np.sin(a*9+phase)+(old_y-now_y)/self.r
        z=(rim*(1-.43*q))*np.sin(a)
        z=z+.15*q*np.sin(q*9.5+t*1.11+a)
        spines=(x.ravel(),y.ravel(),z.ravel())
        flash=(.64+.27*np.cos(q*21-phase+a*4)**4)
        flash+=.22*cloud((((q-(cycle%1)+.5)%1)-.5)/.10)
        length=np.clip((1.06-q)/.22,0,1)
        far_side=.48+.52*(.5+.5*np.sin(a+.52))
        spine_power=(self.jelly_power*flash*length*(1-.24*q)*far_side).ravel()
        spine_tone=np.broadcast_to(np.where(np.cos(a*2-.42)>.30,2,0),x.shape).ravel()

        # Três fitas centrais, com franjas mais espessas perto da base.
        a=np.arange(3).reshape(-1,1)*tau/3+.32
        spiral=a+q*5.2+.32*np.sin(phase-q*5)
        rr=.13+.058*np.sin(q*13+phase+a)
        ox=rr*np.cos(spiral)+.18*q*np.sin(q*9-phase*.7+a)
        ox+=np.linspace(-.23,.23,3).reshape(-1,1)*(1+.61*q)
        oz=rr*np.sin(spiral)
        oy=.07+q*(1.16+.21*np.cos(a))+.039*np.sin(q*22+phase+a)
        ribbon=.055*(1-.71*q)*np.sin(q*84+phase+a*2)
        texture=(.49+.48*np.sin(q*59+a+phase)**2)*np.clip((1.015-q)/.31,0,1)
        oy+=(old_y-now_y)/self.r*.70
        ox+=(old_x-now_x)/self.r*.70
        arms=(join((ox.ravel(),(ox-ribbon).ravel(),(ox+ribbon).ravel())),
              join((oy.ravel(),(oy+.02).ravel(),(oy-.02).ravel())),
              join((oz.ravel(),oz.ravel(),oz.ravel())))
        armpower=np.tile((.34*texture).ravel(),3)

        pieces=(spines,arms,inside,skin,veins,lip)
        x,y,z=(join(tuple(p[i] for p in pieces)) for i in range(3))
        p=join((spine_power,armpower,inner_power,skin_power,veins_power,lip_power))
        channel=join((spine_tone,np.full(armpower.size,2),np.full(inner_power.size,2),
                      skin_tone,np.zeros(veins_power.size),np.full(lip_power.size,1))).astype(np.int32)
        return x,y,z,p,channel

    def project(self,t):
        x,y,z,power,channel=self.samples(t)
        theta=t*tau/15+self.phase*tau
        phase=tau*(t/self.period+self.phase)
        scale=self.r*(.94+.14*(t/15)+.027*cos(theta))
        lean=.06+.14*sin(theta)+.080*sin(phase-.64)
        pitch=-.43+.14*cos(theta+.25)+.06*sin(phase)
        yaw=.28*sin(theta)+self.phase*.80
        u=x*cos(yaw)-z*sin(yaw)
        w=x*sin(yaw)+z*cos(yaw)
        v=y*cos(pitch)-w*sin(pitch)
        depth=y*sin(pitch)+w*cos(pitch)
        view=1/(1+.133*depth)
        xx=(u*cos(lean)-v*sin(lean))*view*scale
        yy=(u*sin(lean)+v*cos(lean))*view*scale
        xx0,yy0=self.route(t)
        xx+=xx0
        yy+=yy0
        weight=power*self.lum*np.clip(1-.20*depth,.61,1.3)
        return xx,yy,weight,channel


class Oceano:
    def __init__(self,duration):
        self.tela=pg.Surface((W,H))
        self.painel=Editor(duration)
        self.jellies=(
            Medusa(917,295,66,2,.81,.57,9,4.55,119,-14),
            Medusa(157,822,51,3,.47,.36,81,4.9,131,35),
            Medusa(245,372,117,1,.16,.86,12,4.10,142,-105),
            Medusa(886,651,106,4,.66,.86,17,4.59,132,-41),
            Medusa(524,510,199,0,.79,1.20,31,3.65,158,104),
        )
        self.sky=self._fundo()
        rng=Random(265)
        self.snow=tuple((rng.uniform(13,W-13),rng.uniform(17,1060),
                         rng.random()*tau,rng.uniform(.13,.82),
                         rng.choice("..:;*+")) for _ in range(378))
        x,y=np.meshgrid((np.arange(COLS)+.5)*DX+12,(np.arange(ROWS)+.5)*DY)
        self.xx,self.yy=x,y
        self.hashes=(x*31+y*11+x*y/161).astype(np.int32)%49

    @staticmethod
    def _fundo():
        x=np.arange(0,W,5,dtype=np.float32)[:,None]
        y=np.arange(0,1100,5,dtype=np.float32)[None,:]
        u=(x-540)/540
        v=y/1100
        sea=cloud((u-.11)/1.21)*cloud((v-.45)/.56)
        ray=(cloud((u+.62-.66*v)/(.095+.14*v))+
             .48*cloud((u+.38-.49*v)/(.039+.10*v))+
             .74*cloud((u-.52+.37*v)/(.083+.22*v)))
        beam=ray*np.exp(-v*2.9)
        layer=(.38+.22*np.cos(u*12+v*7)+.24*np.sin(v*17-u*16))
        color=([1,4,13]+sea[...,None]*[3,18,37]+beam[...,None]*[9,40,50]
               + (layer*sea*cloud((v-.75)/.25))[...,None]*[9,16,31])
        color*=np.clip((1100-y)/111,0,1)[...,None]
        small=pg.surfarray.make_surface(color.astype(np.uint8))
        return pg.transform.smoothscale(small,(W,1100))

    def fundo(self,t):
        self.tela.fill((0,0,0))
        self.tela.blit(self.sky,(0,0))
        phase=t*tau/15
        for i,(x,y,p,strength,ch) in enumerate(self.snow):
            if i%6==0: continue
            xx=x+15*sin(p+phase)
            yy=y+17*cos(p+phase)
            c=(111,193,244) if i%3 else (127,148,243)
            b=(.48+.37*sin(phase*3+p))*strength
            char(self.tela,ch,xx,yy,tint(c,b),14+round(strength*6))
        return self.tela

    @staticmethod
    def _grid(xx,yy,weight,channel):
        gx,gy=(xx-12)/DX-.5,yy/DY-.5
        ix,iy=np.floor(gx).astype(np.int32),np.floor(gy).astype(np.int32)
        u,v=gx-ix,gy-iy
        plane=COLS*ROWS
        result=np.zeros(plane*3,np.float64)
        for x,y,factor in ((0,0,(1-u)*(1-v)),(1,0,u*(1-v)),(0,1,(1-u)*v),(1,1,u*v)):
            i,j=ix+x,iy+y
            ok=(i>=0)&(i<COLS)&(j>=0)&(j<ROWS)
            keys=channel*plane+j*COLS+i
            result+=np.bincount(keys[ok],(weight*factor)[ok],minlength=plane*3)
        return result.reshape(3,ROWS,COLS)

    def pulsar(self,t):
        flux=np.zeros((ROWS,COLS))
        rgb=np.zeros((ROWS,COLS,3))
        for medusa in self.jellies:
            x,y,power,channel=medusa.project(t)
            weights,palette=color(self._grid(x,y,power,channel),medusa.palette)
            cover=1-np.exp(-weights*.21)
            rgb*=1-(.47*cover)[...,None]
            flux*=1-.47*cover
            rgb+=weights[...,None]*palette
            flux+=weights
        return flux,rgb/np.maximum(.0001,flux[...,None])

    def bioluminescencia(self,tela,scene):
        weight,palette=scene
        shine=(-np.expm1(-weight*.37))[...,None]
        rgb=(palette*shine*.30).clip(0,255).astype(np.uint8)
        field=pg.surfarray.make_surface(rgb.transpose(1,0,2))
        soft=pg.transform.smoothscale(field,(44,33))
        light=pg.transform.smoothscale(soft,(COLS*DX,ROWS*DY))
        tela.blit(light,(12,0),special_flags=pg.BLEND_RGB_ADD)

    def desenhar_ascii(self,tela,scene):
        weight,palette=scene
        level=np.clip(np.log1p(weight*1.63)*.61,0,1)
        level*=.84+.19*self.hashes/48
        index=np.clip((8.3*level+self.hashes%6).astype(int),0,len(RAMP)-1)
        rgb=np.rint(palette*level[...,None]**.76/9)*9
        rgb=rgb.clip(0,255).astype(np.uint8)
        rows,cols=np.nonzero(weight>.105+.075*self.hashes/49)
        for j,i in zip(rows,cols):
            char(tela,RAMP[index[j,i]],self.xx[j,i],self.yy[j,i],tuple(rgb[j,i]),
                 23 if level[j,i]>.33 else 19)

    def plancton(self,tela,t):
        phase=t*tau/15
        for i in range(0,len(self.snow),6):
            x,y,p,strength,ch=self.snow[i]
            x+=34*sin(p+phase)
            y+=25*cos(p+phase)
            c=((151,240,252),(201,150,249),(124,207,255))[i%3]
            beam=(.46+.48*sin(phase*3+p))**2
            b=beam*strength
            char(tela,ch,x,y,tint(c,b),16+round(8*strength))
            if b>.47:
                glow(tela,x,y,29,c,b*.55)

    def editor(self,tela,t):
        self.painel.draw(tela,t)
