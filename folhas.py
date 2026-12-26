"""Queda com resistência do ar, torção e acúmulo no solo."""
from dataclasses import dataclass
from math import sin, cos, tau
from random import Random

import numpy as np

from painel_sakura import char, tint, glow
from cerejeira import vento, flex
from bosque import solo

DT=1/100
PETALAS=((252,167,211),(255,202,226),(240,119,173),(255,220,230))
FOLHAS=((163,183,118),(210,187,128),(215,147,128))


@dataclass
class Folha:
    inicio: float
    pontos: np.ndarray
    fase: float
    giro: float
    cor: tuple
    tamanho: int
    lamina: bool
    fim: float
    pouso: tuple


class Queda:
    def __init__(self,cerejeira):
        rng=Random(12071)
        self.folhas=[]
        sources=cerejeira.sources
        for i in range(244):
            if i<33:
                birth=rng.uniform(-4.0,1.9)
            elif i<108:
                birth=rng.uniform(1,7.4)
            else:
                birth=rng.uniform(7,14.8)
            ox,oy=rng.choice(sources)
            p=flex(ox+rng.uniform(-14,14),oy+rng.uniform(-3,28),vento(birth))
            self.folhas.append(self.cair(float(p[0]),float(p[1]),birth,rng,i%5==0))
        self.folhas.sort(key=lambda f:f.fim)
        self.piso=[]
        for _ in range(14):
            x=rng.uniform(287,875)
            y=float(solo(x))+rng.uniform(7,106)
            self.piso.append((x,y,rng.choice("*;:,."),rng.choice(PETALAS),rng.randrange(17,25)))
        piles={}
        for index,folha in enumerate(self.folhas):
            x,y=folha.pouso
            if not 12<x<1067:
                continue
            tile=(int(x/32),int(y/17))
            stack=piles.get(tile,0)
            piles[tile]=stack+1
            folha.pouso=(x+sin(index*13.1)*min(stack,4)*2,y-min(stack,5)*2.1)

    @staticmethod
    def cair(x,y,birth,rng,lamina):
        phase=rng.random()*tau
        rate=rng.uniform(3.2,7.2)
        fall=rng.uniform(83,149) if not lamina else rng.uniform(109,161)
        depth=rng.triangular(15,116,58)
        size=rng.randrange(17,29) if not lamina else rng.randrange(22,34)
        breeze=rng.uniform(13,37)
        vx,vy=rng.uniform(-12,15),rng.uniform(-6,15)
        path=[(x,y)]
        cor=rng.choice(FOLHAS if lamina else PETALAS)
        for step in range(1,1520):
            age=step*DT
            force,t=vento(birth+age)
            wing=phase+rate*age+.31*sin(2.1*age+phase)
            # Arrasto limita a velocidade de queda; o giro alterna a sustentação.
            equilibrium=breeze+34*force+23*sin(wing)+8*cos(1.5*age+phase)
            descent=fall*(.82+.26*cos(wing)*sin(wing+.7))
            vx+=(equilibrium-vx)*DT*2.65
            vy+=(descent-vy)*DT*2.2
            old_x,old_y=x,y
            x+=vx*DT
            y+=vy*DT
            ground=float(solo(x))+depth
            if y>=ground:
                fraction=np.clip((ground-old_y)/max(.01,y-old_y),0,1)
                x=old_x+(x-old_x)*fraction
                y=ground
                path.append((x,y))
                return Folha(birth,np.asarray(path,np.float32),phase,rate,cor,size,lamina,
                             birth+(step-1+fraction)*DT,(x,y))
            path.append((x,y))
        return Folha(birth,np.asarray(path,np.float32),phase,rate,cor,size,lamina,
                     birth+(len(path)-1)*DT,(x,y))

    def tapete(self,tela,t):
        for x,y,ch,col,size in self.piso:
            char(tela,ch,x,y,tint(col,.47),size)
        for i,folha in enumerate(self.folhas):
            age=t-folha.fim
            if age<0:
                break
            x,y=folha.pouso
            if not 4<x<1076:
                continue
            # Um pequeno deslize termina antes de o papel da folha assentar.
            slide=11*(1-np.exp(-age*8))
            bounce=5*max(0,sin(age*25))*np.exp(-age*12)
            ch="v" if folha.lamina else "x;*o.,+"[i%7]
            gain=.63+.20*cos(i*6.2)
            if i%9==0:
                glow(tela,x+slide,y,33,folha.cor,.108)
            char(tela,ch,x+slide,y-bounce,tint(folha.cor,gain),folha.tamanho)
            if folha.lamina or i%4==0:
                char(tela,"," if folha.lamina else ".",x-5+slide,y+4-bounce,
                     tint(folha.cor,gain*.52),17)

    def no_ar(self,tela,t):
        for i,folha in enumerate(self.folhas):
            if not folha.inicio<=t<folha.fim:
                continue
            age=t-folha.inicio
            at=age/DT
            index=min(len(folha.pontos)-2,int(at))
            f=np.clip(at-index,0,1)
            x,y=folha.pontos[index]*(1-f)+folha.pontos[index+1]*f
            if not 3<x<1077:
                continue
            spin=folha.fase+age*folha.giro+.31*sin(2.1*age+folha.fase)
            profile=abs(cos(spin))
            bright=.49+.48*profile
            ch=("|/\\v" if folha.lamina else ".,()o*")[int(spin*6/tau)%(
               4 if folha.lamina else 6)]
            c=tint(folha.cor,bright)
            if folha.lamina or (i%7==0 and profile>.25):
                glow(tela,x,y,27,folha.cor,.12*bright)
                char(tela,"+" if folha.lamina else ".",x+5*sin(spin),y+5,c,15)
            char(tela,ch,x,y,c,round(folha.tamanho*(.78+.25*profile)))
