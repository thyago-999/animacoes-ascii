"""Cenário ao anoitecer com lua, montanhas e um lago."""
from math import cos, sin, tau
from random import Random

import numpy as np

from painel_sakura import Editor, W, H, pg, char, glow, tint
from cerejeira import Cerejeira, vento


def solo(x):
    return 929-40*np.exp(-((x-520)/317)**2)+8*np.sin(x*.0107+.3)


class Bosque:
    vento=staticmethod(vento)

    def __init__(self,duracao):
        self.tela=pg.Surface((W,H))
        self.painel=Editor(duracao)
        self.cerejeira=Cerejeira()
        rng=Random(11211)
        self.fundo=self.ceu(rng)
        self.serras=self.serra(rng)
        self.margem=self.terra(rng)
        self.ripples=tuple((rng.uniform(10,W-10),rng.uniform(716,995),
                            rng.random()*tau,rng.uniform(.21,.95))
                            for _ in range(646))

    @staticmethod
    def ceu(rng):
        x=np.arange(0,W,4,dtype=np.float32)[:,None]
        y=np.arange(0,1096,4,dtype=np.float32)[None,:]
        u=(x-540)/540
        v=y/1096
        horizon=np.exp(-((v-.66)/.24)**2)*np.exp(-((u+.17)/1.25)**2)
        cold=np.exp(-(((u-.50)/.9)**2+((v-.20)/.54)**2))
        arch=(.48+.30*np.sin(8*u-22*v)+.14*np.sin(13*u+10*v))
        mist=np.exp(-((v-.35-.08*np.sin(u*4.2))/.10)**2)*arch
        sky=(np.array([3,5,20])+horizon[...,None]*[44,15,48]+
             cold[...,None]*[5,21,35]+mist[...,None]*[16,6,26])
        sky*=np.minimum(1,(1096-y)/75)[...,None]
        bg=pg.transform.smoothscale(pg.surfarray.make_surface(sky.astype(np.uint8)),(W,1096))
        for _ in range(230):
            px,py=rng.uniform(0,W),rng.uniform(15,717)
            size=rng.uniform(.18,1)
            gain=max(0,.7-py/1080)*size
            char(bg,rng.choice("...:+"),px,py,tint((206,171,244),gain),12+round(size*8))
        mx,my=876,137
        glow(bg,mx,my,168,(239,157,204),.29)
        glow(bg,mx,my,87,(255,192,179),.44)
        for j in range(-4,5):
            for i in range(-6,7):
                r=(i*11/62)**2+(j*14/62)**2
                if r>1: continue
                crater=.21*np.exp(-(((i-1.8)/2)**2+((j-.8)/1.2)**2))
                crater+=.14*np.exp(-(((i+2.65)/1.7)**2+((j+1.7)/.8)**2))
                b=.94-.17*r-.13*i/6-crater
                ch=rng.choice("O0%%@#") if b>.64 else rng.choice("*o")
                char(bg,ch,mx+i*11,my+j*14,tint((255,221,203),b),21)
        return bg

    @staticmethod
    def serra(rng):
        scene=pg.Surface((W,1096))
        layers=[
            (717,72,.0071,1.1,(83,67,134)),
            (754,85,.0088,2.9,(51,49,103)),
            (782,57,.011,5.2,(43,51,91)),
        ]
        for ground,height,freq,phase,hue in layers:
            for x in range(5,W,11):
                peak=ground-height*abs(sin(x*freq+phase))**2.6
                peak-=height*.51*abs(cos(x*(freq+1/190)+phase))**5
                peak+=7*sin(x*.0407+phase)
                for k,y in enumerate(range(round(peak),797,13)):
                    dark=np.clip(.70-.044*k,.22,1)
                    if k>=2 and rng.random()<.17: continue
                    marks="/\\^v" if k==0 else ".,::+"
                    char(scene,rng.choice(marks),x,y,tint(hue,dark),17 if k==0 else 13)
        for i in range(102):
            x=rng.uniform(15,W-12)
            y=784+9*sin(.011*x)
            height=rng.uniform(11,36)
            for row in range(3):
                ch="^" if row==0 else "v"
                w=tint((72,77,117),.35+.20*(1-row/3))
                char(scene,ch,x,y-height+row*height*.34,w,13+round(height/7+row*1.4))
        return scene

    @staticmethod
    def terra(rng):
        scene=pg.Surface((W,1096))
        for x in range(5,W,11):
            rim=float(solo(x))
            char(scene,rng.choice("'^;:~"),x,rim,tint((159,108,150),rng.uniform(.31,.58)),17)
            for j in range(13):
                y=rim+8+j*13
                if y>1059 or rng.random()<.21: continue
                earth=.56+.30*np.exp(-((x-490)/250)**2)
                ink=tint((84,62,104),earth*rng.uniform(.47,.86)*(1-j/26))
                char(scene,rng.choice(".::;,~"),x+1.5*rng.random(),y,ink,16+j%4)
        for i in range(88):
            x=rng.uniform(7,W-7)
            y=float(solo(x))+rng.uniform(3,82)
            if 427<x<531 and y<934: continue
            c=tint((137,105,146),rng.uniform(.34,.69))
            char(scene,rng.choice("|v/\\;,"),x,y,c,15+rng.randrange(8))
        return scene

    def anoitecer(self,t):
        self.tela.fill((0,0,0))
        self.tela.blit(self.fundo,(0,0))
        return self.tela

    def montanhas(self,tela):
        tela.blit(self.serras,(0,0),special_flags=pg.BLEND_RGB_ADD)

    def reflexos(self,tela,t):
        for i,(x,y,p,k) in enumerate(self.ripples):
            if y>=float(solo(x))-13:
                continue
            f=(.54+.42*sin(p+1.08*t))**2*k
            hue=(145,133,210) if i%4 else (244,157,199)
            b=f*(.36+.50*np.exp(-((x-850)/113)**2))
            dx=7*sin(p+.81*t)+11*sin(x*.014+t*.62)
            char(tela,"-" if k>.67 else "~" if k>.41 else ".",x+dx,y,
                 tint(hue,b),14+round(9*k))

    def chao(self,tela):
        tela.blit(self.margem,(0,0),special_flags=pg.BLEND_RGB_ADD)

    def editor(self,tela,t):
        self.painel.draw(tela,t)
