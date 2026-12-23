"""Cena em caracteres. Execute natal.py para ver a animação."""
import os
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT","1")
import pygame as pg
import numpy as np
from math import sin, cos, tau, sqrt, pi, exp
from pathlib import Path
from functools import lru_cache
from types import SimpleNamespace
import sys, io, tokenize, keyword
from random import Random

pg.font.init()
DIR = Path(__file__).resolve().parent
W, H = 1080, 1920
X, Y = 16, 18.5
TOP = 198
N = 40
ADD = pg.BLEND_RGB_ADD
rand = Random(126)
mint = (103,255,179)
gold = (255,194,67)

def font(size,bold=False):
    path = pg.font.match_font("consolas,dejavusansmono,menlo,couriernew",bold=bold)
    return pg.font.Font(path,size)

def ease(u):
    u = max(0,min(u,1))
    return u*u*(3-2*u)

def tint(c,g):
    return tuple(min(255,round(v*g)) for v in c)

@lru_cache(None)
def face(size):
    return font(size,True)

@lru_cache(18000)
def glyph(ch,c,size):
    assert len(ch)==1 and 32<=ord(ch)<127
    im = face(size).render(ch,True,c,(0,0,0))
    return im.convert(32)

def char(screen,ch,x,y,c,size=26):
    im = glyph(ch,c,size)
    screen.blit(im, im.get_rect(center=(round(x),round(y))),special_flags=ADD)

@lru_cache(600)
def flare(r,c,k):
    a = np.linspace(-1,1,2*r+1,dtype=np.float32)
    d = a[:,None]**2 + a[None,:]**2
    f = (np.exp(-d*5)*.38+np.exp(-d*27)*.62)*k/30
    return pg.surfarray.make_surface(np.minimum(255,f[:,:,None]*c).astype('uint8'))

def glow(screen,x,y,r,c,level):
    if level>.015:
        screen.blit(flare(r,c,round(min(level,2)*30)),(round(x)-r,round(y)-r),special_flags=ADD)

@lru_cache(None)
def dim(r):
    a = np.linspace(-1,1,2*r+1)
    d = a[:,None]**2 + a[None,:]**2
    col = 255*np.clip((d-.36)/.64,.035,1)
    return pg.surfarray.make_surface(np.repeat(col[:,:,None],3,axis=2).astype('uint8'))

def shade(screen,x,y,r):
    screen.blit(dim(r),(round(x)-r,round(y)-r),special_flags=pg.BLEND_RGB_MULT)

def radius(i):
    return 1.15 + .581*i + (1.6+.061*i)*((i+2)%7/6-.49)

class Galho:
    def __init__(self,i,j):
        self.x = 540+j*X
        self.y = round(TOP+i*Y)
        self.inicio = .40+(39-i)*.108 + rand.uniform(-.12,.12)+.11*cos(j*.49)
        self.a = j/max(1,radius(i))
        self.fase = 1.17*i+.46*j
        self.forca = rand.uniform(.68,1.05)*(.93+.15*cos((i-3)*tau/7))
        self.ch = rand.choice("vVvYxwXvV*+v" + ("//" if j>0 else "\\\\"))
        self.tipo = rand.randrange(3)

    def verde(self,giro):
        lum = (.76-.18*self.a+.17*cos(self.fase-giro*3)+.13*sin(giro*4+self.a*5))
        return int(max(3,min(16,round(self.forca*lum*14))))

    def geada(self,cor,idade):
        return 17+round((1-ease(idade/.42))*10)

@lru_cache(None)
def folha(ch,tipo,n):
    if n>=17:
        u = (n-17)*.1
        rgb = (int(50+205*u),int(202+53*u),int(127+128*u))
        if n>=24: ch = "#"
    else:
        rgb = tint(((61,250,133),(51,228,153),(104,248,118))[tipo],n/15)
    im = glyph(ch,rgb,26)
    return im,im.get_width()//2,im.get_height()//2

class Cena:
    def __init__(self):
        self.tela = pg.Surface((W,H))
        self.painel = Editor()
        self.galhos = []
        for i in range(N):
            for j in range(-27,28):
                if abs(j)>radius(i)+rand.uniform(-.6,.6): continue
                if i>=38 and abs(j)>20-5*(i-38): continue
                if i==39 and rand.random()<.24: continue
                self.galhos.append(Galho(i,j))
        self.flakes = []
        for k in range(970):
            f = rand.random()**2
            size = round(10+f*14)
            ch = rand.choice("...,+*'" if f<.58 else ".+**")
            self.flakes.append((rand.random()*W,rand.random()*1130,34+f*98,
                                rand.random()*tau,ch,size,k>=80))
        x = np.arange(W)[:,None]
        y = np.arange(1100)[None,:]
        halo = np.exp(-((x-540)/500)**2-((y-590)/440)**2)
        horizon = np.exp(-((y-830)/190)**2)
        ground = np.exp(-((x-540)/390)**2-((y-1000)/43)**2)
        rgb = ([2,4,10]+halo[...,None]*[1,15,20]+horizon[...,None]*[3,5,10]
               +ground[...,None]*[7,16,20])
        rgb *= np.minimum(1,(1100-y)/85)[...,None]
        self.sky = pg.surfarray.make_surface(rgb.astype('uint8'))
        for i in range(20):
            row = 735+round(5*i+.64*i*i)
            for xx in range(rand.randrange(12),W,10+i):
                if rand.random()<.25: continue
                col = tint((60,112,138),rand.randrange(2,7)*.075)
                char(self.sky,rand.choice("..:-"),xx,row+rand.randrange(3),col,14+i//3)
        for _ in range(205):
            xx,yy=rand.randrange(W),rand.randrange(1050)
            char(self.sky,rand.choice("..+"),xx,yy,(44,64,87),rand.choice([11,14,16]))
        self.cordao=[]
        # Distância constante ao longo da hélice, mesmo perto da ponta.
        u=.0
        while u<1:
            i = 36-32*u
            r = (.567*i+1.09)*X
            self.cordao.append((u,i, r,rand.random()*tau))
            u+=21/sqrt(615**2+(tau*4*r)**2)
        self.bolas=[]
        for row,count in enumerate((3,5,7,8,10)):
            for j in range(count):
                u=(row+.5)/5
                i=6+row*7+1.16*sin(2.4*j+row)
                a=tau*(j/count+.31*row+.018*rand.random())
                self.bolas.append((a,i,(j+row*2)%5,7.05+(35-i)*.091+.38*rand.random()))
        self.star=[]
        poly=[(100+sin(k*pi/5)*(96 if k%2==0 else 43),
               100-cos(k*pi/5)*(96 if k%2==0 else 43)) for k in range(10)]
        mask=pg.Surface((200,200))
        pg.draw.polygon(mask,(255,255,255),poly)
        for dy in range(-84,85,14):
            for dx in range(-84,85,12):
                if mask.get_at((dx+100,dy+100))[0]:
                    self.star.append((dx,dy,rand.choice("*+x#@"),rand.random()*tau))

    def noite(self,t):
        self.tela.fill((0,0,0))
        self.tela.blit(self.sky,(0,0))
        return self.tela

    def neve(self,tela,t,fundo):
        for x,y,v,p,ch,size,back in self.flakes:
            if back!=fundo: continue
            yy=(y+v*t)%1130-28
            xx=(x+19*sin(p+t*1.3)+t*.23*v)%W
            if yy>1070 or (not back and 140<xx<940 and v<80): continue
            b=(.38+.59*(v-34)/98)*(.74+.26*sin(3*t+p))*ease((1070-yy)/57)
            if v>114:
                glow(tela,xx,yy-2,19,(147,209,255),.31*b)
            char(tela,ch,xx,yy,tint((210,237,255),round(15*b)/15),size)

    def tronco(self,tela,altura):
        for i in range(5):
            if i>altura*96+1: break
            for j,ch in enumerate("#HMH#"):
                cor = tint((229,139,78),(.49,.92,.8,.57,.34)[j])
                char(tela,ch,540+(j-2)*16,1012-19*i,cor)

    def folhas(self,tela,g,cor):
        im,w,h = folha(g.ch,g.tipo,cor)
        tela.blit(im,(g.x-w,g.y-h),special_flags=ADD)

    def espiral(self,giro):
        for n,(u,i,r,f) in enumerate(self.cordao):
            a = u*tau*4+giro+.93
            z = cos(a)
            if z<-.16: continue
            yield SimpleNamespace(x=540+r*sin(a),y=TOP+i*Y+25*z+9*sin(3*a+u),
                inicio=4.53+3.95*u, fase=f, n=n, z=ease((z+.16)/.4))

    def pisca(self,tela,luz,brilho):
        x,y = luz.x,luz.y
        if luz.n%2:
            char(tela,"+" if luz.n%2 else "o",x,y,tint((255,202,90),.77*luz.z),18)
            return
        b = brilho*luz.z
        if luz.z>.4: shade(tela,x,y,16)
        glow(tela,x,y,62,(255,162,52),b*.85)
        glow(tela,x,y,26,(255,240,170),b*.95)
        char(tela,"*" if b>.63 else "o",x,y,tint((255,233,145),.42+b),30)
        if b>.95:
            char(tela,"+",x,y-2,(255,246,211),29)

    def enfeites(self,giro):
        for a,i,k,start in self.bolas:
            z = cos(a+giro)
            if z<-.06: continue
            yield SimpleNamespace(x=540+(.562*i+.66)*X*sin(a+giro),
              y=TOP+i*Y+15*z,inicio=start,cor=k, z=ease((z+.06)/.39))

    def pendurar(self,tela,bola,t):
        f=ease((t-bola.inicio)/.32)
        if f==0: return
        x,y = bola.x,bola.y-19*(1-f)
        c = ((255,37,58),gold,(255,36,58),(143,205,255),(255,29,58))[bola.cor]
        b=(.39+.61*bola.z)*f
        shade(tela,x,y,max(1,round(34*f)))
        glow(tela,x,y,45,c,.85*b)
        char(tela,"+",x,y-25,tint(gold,b),16)
        for dx,dy,ch,size,g in ((0,0,"@",28,1.22),(-15,0,"O",20,1.1),
             (15,0,"O",20,.76),(0,-14,"O",20,1.2),(0,14,"O",20,.77),
             (-11,11,"o",16,.91),(11,11,"o",16,.8),(11,-11,"o",16,1.06)):
            char(tela,ch,x+dx,y+dy,tint(c,round(g*b*14)/14),size)
        char(tela,"*",x-11,y-10,tint((255,241,203),b),17)

    def estrela(self,tela,t,brilho):
        age=t-10
        k=ease(age/.72)
        glow(tela,540,138,206,gold,.39*k+.86*exp(-((age-.77)/.32)**2))
        glow(tela,540,138,95,(255,203,62),.46*k*brilho)
        for dx,dy,ch,p in self.star:
            u=ease((age-.004*sqrt(dx*dx+dy*dy))/.32)
            light = .8+.14*cos(4*t+p)+.28*cos(.045*dx-4*t)
            char(tela,ch,540+dx,138+dy,tint((255,221,90),round((.19+light*brilho)*u*14)/14),21)
        if age<2:
            for i in range(32):
                a = i*2.4
                r = (age-.49)*(87+56*sin(i*12))
                if r>0:
                    char(tela,"+",540+sin(a)*r,138+cos(a)*r,tint(gold,ease((2-age)/1.1)),20)

    def editor(self,tela,t):
        self.painel.draw(tela,t)

class Editor:
    def __init__(self):
        self.bg = (18,21,28)
        self.shell = pg.Surface((1000,736))
        rect = self.shell.get_rect()
        pg.draw.rect(self.shell,(50,53,63),rect,border_radius=28)
        pg.draw.rect(self.shell,self.bg,rect.inflate(-4,-4),border_radius=27)
        pg.draw.rect(self.shell,(37,40,49),(2,2,996,73),border_top_left_radius=27,border_top_right_radius=27)
        for i,c in enumerate(("#ff6159","#ffbf43","#2aca4e")):
            pg.draw.circle(self.shell,c,(46+37*i,38),11)
        title = font(31,True).render('natal.py',True,'#e0e4ec')
        self.shell.blit(title,title.get_rect(center=(520,38)))
        pg.draw.rect(self.shell,'#8094cf',(418,24,21,27),border_radius=3)
        for i in range(3):
            pg.draw.line(self.shell,'#dfeaff',(421,30+6*i),(434,30+6*i),2)
            pg.draw.circle(self.shell,'#aeb3c4',(916+13*i,38),3)
        pg.draw.rect(self.shell,'#aeb3c4',(825,26,32,23),2,4)
        pg.draw.line(self.shell,'#aeb3c4',(841,27),(841,47),2)
        src=(DIR/"natal.py").read_text(encoding="utf-8")
        self.lines=src.splitlines()[:src.splitlines().index("    return tela")+1]
        colors=[["#e8e9ee"]*len(s) for s in self.lines]
        for tk in tokenize.generate_tokens(io.StringIO(src).readline):
            n,j=tk.start
            if n>len(colors): break
            val=tk.string
            c=None
            if keyword.iskeyword(val): c="#ff93bb"
            elif tk.type==tokenize.NUMBER: c="#ffbf88"
            elif tk.type==tokenize.NAME:
                if self.lines[n-1][tk.end[1]:].startswith('('): c="#bbabff"
                elif val.isupper(): c="#83dff3"
                elif val in ("tela","cena"): c="#97e5ca"
            elif tk.type==tokenize.OP and val in ("=","+","-","/","*","**","<",">",">="): c="#ff9dbc"
            if c: colors[n-1][j:tk.end[1]]=[c]*len(val)
        self.font=font(32)
        number=font(25)
        self.dx=self.font.size("0")[0]
        self.dy=41
        self.sheet=pg.Surface((982,len(colors)*self.dy+900))
        self.sheet.fill(self.bg)
        self.starts=[]
        total=0
        for n,line in enumerate(self.lines):
            row=n*self.dy
            label=number.render(str(n+1),True,'#788295')
            self.sheet.blit(label,label.get_rect(midright=(48,row+21)))
            self.starts.append(total)
            total+=max(7,len(line)+5)
            for i,s in enumerate(line):
                if s==' ': continue
                tile=self.font.render(s,True,colors[n][i])
                self.sheet.blit(tile,tile.get_rect(midleft=(72+i*self.dx,row+21)))
            assert len(line)*self.dx+72 < 982,(line,self.dx)
        self.duration=total-self.starts[7]
        self.sheet.set_clip(None)

    def draw(self,tela,t):
        theta=min(t/19.25,1)
        p=self.starts[7]+theta*self.duration
        k=max(i for i,v in enumerate(self.starts) if v<=p)
        nch=min(len(self.lines[k]),int(p-self.starts[k]))
        scroll=0
        for a in self.starts[13:]:
            scroll+=ease((p-a+5)/12)
        dy=round(scroll*self.dy)
        top=(k+1)*self.dy-dy
        tela.blit(self.shell,(40,1110))
        tela.set_clip((49,1199,982,619))
        tela.blit(self.sheet,(49,1199),(0,dy,982,top))
        cursor=121+nch*self.dx
        cy=1199+top-self.dy
        pg.draw.rect(tela,self.bg,(cursor,cy,1031-cursor,self.dy))
        if t<19.25 or sin(9*t)>0:
            pg.draw.rect(tela,'#f5f4ec',(cursor+1,cy+4,3,32))
        tela.set_clip(None)

def reproduzir(frame,fps,seconds):
    if "--exportar" in sys.argv:
        import imageio_ffmpeg as ff
        output=Path(sys.argv[sys.argv.index("--exportar")+1])
        enc=ff.write_frames(str(output),(W,H),fps=fps,quality=None,codec="libx264",
            macro_block_size=1,output_params=["-crf","15","-preset","veryfast","-threads","5",
            "-maxrate","23M","-bufsize","46M","-g","120","-movflags","+faststart"])
        enc.send(None)
        try:
            for i in range(seconds*fps):
                enc.send(pg.image.tobytes(frame(i/fps),"RGB"))
                if i%180==0: print(i,flush=True)
        finally:
            enc.close()
    else:
        pg.display.init()
        unit=min(60,int(pg.display.Info().current_h*.87/16))
        screen=pg.display.set_mode((9*unit,16*unit))
        pg.display.set_caption("Natal em ASCII")
        clock=pg.time.Clock()
        t=0
        play=True
        while True:
            for e in pg.event.get():
                if e.type==pg.QUIT or (e.type==pg.KEYDOWN and e.key==pg.K_ESCAPE):
                    pg.quit()
                    return
                if e.type==pg.KEYDOWN:
                    if e.key==pg.K_SPACE: play=not play
                    if e.key==pg.K_r: t=0
            pg.transform.smoothscale(frame(t),screen.get_size(),screen)
            pg.display.flip()
            dt=clock.tick(fps)/1000
            if play: t=(t+dt)%seconds
