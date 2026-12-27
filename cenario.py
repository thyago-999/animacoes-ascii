"""Céu de crepúsculo, serras e nuvens em velocidades diferentes."""
from math import sin, cos, tau
from random import Random
import numpy as np

from painel_dragao import Editor, W, H, pg, char, glow, tint

DX, DY = 12, 15
COLS, ROWS = 90, 72
FAR=".,:;~-=+o"


def halo(v):
    return np.exp(-v*v)


class Ceu:
    def __init__(self,duracao):
        self.tela=pg.Surface((W,H))
        self.painel=Editor(duracao)
        self.duracao=duracao
        self.x,self.y=np.meshgrid((np.arange(COLS)+.5)*DX,(np.arange(ROWS)+.5)*DY)
        self.grain=(np.sin(self.x*13.427+self.y*71.29)*43715.23)%1
        rng=Random(15311)
        self.fundo=self.criar_fundo(rng)
        self.serras=self.montanhas(rng)
        self.bancos=(
            (61,334,107,29,.78),(134,315,94,37,.78),(220,339,119,30,.52),
            (826,191,129,36,.55),(919,158,127,42,.61),(1032,206,135,30,.57),
            (63,596,132,56,.89),(132,561,136,42,.68),(248,595,107,26,.63),
            (754,535,146,26,.48),(884,499,152,48,.71),(978,527,143,37,.70),
            (63,868,194,50,.90),(216,847,132,43,.59),(360,894,136,39,.64),
            (689,866,211,43,.72),(815,826,166,44,.80),(1031,871,209,56,.92),
            (471,971,212,28,.49),(899,987,186,32,.52),
        )

    @staticmethod
    def criar_fundo(rng):
        x=np.arange(0,W,5,dtype=float)[:,None]
        y=np.arange(0,1100,5,dtype=float)[None,:]
        u=(x-530)/540
        v=y/1100
        sunset=halo((v-.76)/.26)*halo((u+.19)/1.4)
        east=halo((u-.60)/.88)*halo((v-.32)/.49)
        falloff=halo((u+.2)/1.37)
        dusk=([3,8,19]+sunset[...,None]*[51,25,43]+east[...,None]*[3,19,31]
              +(falloff*halo((v-.51)/.53))[...,None]*[5,14,27])
        dusk*=np.clip((1100-y)/82,0,1)[...,None]
        bg=pg.transform.smoothscale(pg.surfarray.make_surface(dusk.astype(np.uint8)),(W,1100))
        for _ in range(222):
            x,y=rng.uniform(5,W-5),rng.uniform(17,791)
            b=rng.uniform(.19,.73)*max(.06,1-y/990)
            char(bg,rng.choice("..:;+"),x,y,tint((182,192,220),b),13+rng.randrange(7))
        mx,my=183,156
        glow(bg,mx,my,181,(255,169,126),.34)
        glow(bg,mx,my,91,(255,211,167),.36)
        for j in range(-5,6):
            for i in range(-6,7):
                u,v=i*10/64,j*13/64
                r=u*u+v*v
                if r>1: continue
                shade=.92-.17*r-.13*u-.21*np.exp(-(((u-.31)/.25)**2+((v-.15)/.23)**2))
                ch=rng.choice("oO0%@")
                char(bg,ch,mx+i*10,my+j*13,tint((255,222,174),shade),21)
        return bg

    @staticmethod
    def montanhas(rng):
        serras=pg.Surface((W,1100))
        layers=((994,105,.009,1.3,(75,66,111)),
                (1014,93,.0103,3.2,(65,67,100)),
                (1055,69,.0141,2.7,(58,75,99)))
        for low,amp,freq,p,ink in layers:
            for x in range(6,W-2,11):
                peak=low-amp*abs(sin(x*freq+p))**2.3
                peak-=.36*amp*abs(cos(x*.018-p))**4
                peak+=8*sin(x*.054+p)
                for j,y in enumerate(range(round(peak),1065,12)):
                    if j>1 and rng.random()<.17: continue
                    ch=rng.choice("^/\\-") if j==0 else rng.choice("..:;v")
                    char(serras,ch,x,y,tint(ink,max(.22,.77-j*.067)),17 if j==0 else 14)
        return serras

    def anoitecer(self,t):
        self.tela.fill((0,0,0))
        self.tela.blit(self.fundo,(0,0))
        self.tela.blit(self.serras,(0,0),special_flags=pg.BLEND_RGB_ADD)
        return self.tela

    def _massa(self,t,near):
        q=t*tau/self.duracao
        x=self.x
        y=self.y
        if near:
            knots=[(-48,742,185,55,.9),(71,724,127,50,.62),
                   (947,621,144,42,.74),(1091,638,175,47,.94),
                   (819,904,163,60,.86),(990,941,191,49,1.1),
                   (591,918,135,41,.89),(516,940,97,32,.65),
                   (198,1001,215,41,.86),(554,1016,219,32,.71)]
            drift=53*sin(q-.42)+18*sin(q*2+.66)
        else:
            knots=self.bancos
            drift=22*sin(q+.7)+14*sin(q*2-.27)
        shift_x=x+6*np.sin(y*.028+q)+8*np.sin(x*.025-y*.017-q)
        mass=np.zeros_like(x)
        for i,(cx,cy,rx,ry,w) in enumerate(knots):
            u=(shift_x-cx-drift-8*sin(q+i*1.7))/rx
            v=(y-cy-8*cos(q+i*.86)+.091*(x-cx)*sin(i*2.4))/ry
            tuft=.19*np.cos(u*8.9+i*1.9)*(1-.34*np.tanh(v))
            value=halo(u)*halo(v+tuft)
            mass+=value*w
        grain=.65+.16*np.cos(x*.021+y*.034+q)+.14*np.sin(x*.047-y*.034-q*2)+.08*np.sin(.073*x+.099*y+q)
        level=np.clip((1-np.exp(-mass*1.17))*grain,0,1)
        level*=np.clip((1075-y)/48,0,1)
        return level

    def _pintar(self,tela,mass,near):
        # O brilho segue o contorno superior de cada banco.
        rim=np.maximum(0,mass-np.vstack((mass[:1],mass[:-1])))
        i0=np.clip(.73*mass+1.12*rim,0,1)
        shade=np.clip(.21+1.9*rim+.14*np.sin(self.y*.026-self.x*.008),0,1)
        base=np.array((90,117,155) if near else (70,97,138))
        hilite=np.array((234,193,161) if near else (198,165,161))
        rgb=base+(hilite-base)*shade[...,None]
        glowmap=np.clip(rgb*i0[...,None]*(.31 if near else .34),0,255).astype(np.uint8)
        soft=pg.surfarray.make_surface(glowmap.transpose(1,0,2))
        small=pg.transform.smoothscale(soft,(45,36))
        full=pg.transform.smoothscale(small,(W,ROWS*DY))
        if near:
            fog=np.rint(255-i0*99).astype(np.uint8)
            attenuation=pg.surfarray.make_surface(np.repeat(fog.T[...,None],3,axis=-1))
            tela.blit(pg.transform.smoothscale(attenuation,(W,ROWS*DY)),(0,0),
                      special_flags=pg.BLEND_RGB_MULT)
        tela.blit(full,(0,0),special_flags=pg.BLEND_RGB_ADD)
        level=i0*(.59+.43*self.grain)
        keep=level>(.118+.08*self.grain if near else .103+.065*self.grain)
        ink=np.clip(np.rint(rgb*level[...,None]*(.80 if near else .83)/5)*5,0,255).astype(np.uint8)
        marks=np.clip((level*6+3*self.grain).astype(int),0,len(FAR)-1)
        for x,y,k,c in zip(self.x[keep],self.y[keep],marks[keep],ink[keep]):
            char(tela,FAR[k],x,y,tuple(c),18)

    def nuvens_distantes(self,tela,t):
        self._pintar(tela,self._massa(t,False),False)

    def nevoa(self,tela,t):
        self._pintar(tela,self._massa(t,True),True)

    def editor(self,tela,t):
        self.painel.draw(tela,t)
