"""Renderização de caracteres, editor e exportação."""
import os
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT","1")
import pygame as pg
import numpy as np
from math import sin
from pathlib import Path
from functools import lru_cache
import sys, io, tokenize, keyword

pg.font.init()
DIR = Path(__file__).resolve().parent
W, H = 1080, 1920
ADD = pg.BLEND_RGB_ADD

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

class Editor:
    def __init__(self, duracao):
        self.tempo_digitacao = duracao - 1.0
        self.bg = (18,21,28)
        self.shell = pg.Surface((1000,736))
        rect = self.shell.get_rect()
        pg.draw.rect(self.shell,(50,53,63),rect,border_radius=28)
        pg.draw.rect(self.shell,self.bg,rect.inflate(-4,-4),border_radius=27)
        pg.draw.rect(self.shell,(37,40,49),(2,2,996,73),border_top_left_radius=27,border_top_right_radius=27)
        for i,c in enumerate(("#ff6159","#ffbf43","#2aca4e")):
            pg.draw.circle(self.shell,c,(46+37*i,38),11)
        title = font(31,True).render('aguas_vivas.py',True,'#e0e4ec')
        self.shell.blit(title,title.get_rect(center=(520,38)))
        pg.draw.rect(self.shell,'#8094cf',(373,24,21,27),border_radius=3)
        for i in range(3):
            pg.draw.line(self.shell,'#dfeaff',(376,30+6*i),(389,30+6*i),2)
            pg.draw.circle(self.shell,'#aeb3c4',(916+13*i,38),3)
        pg.draw.rect(self.shell,'#aeb3c4',(825,26,32,23),2,4)
        pg.draw.line(self.shell,'#aeb3c4',(841,27),(841,47),2)
        src=(DIR/"aguas_vivas.py").read_text(encoding="utf-8")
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
        theta=min(t/self.tempo_digitacao,1)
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
        if t<self.tempo_digitacao or sin(9*t)>0:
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
        pg.display.set_caption("Águas-vivas neon em ASCII")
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
