"""Cena ASCII original de Jesus coroado, gerada sem imagens de entrada."""
from __future__ import annotations

import argparse
from functools import lru_cache
import math
import os
from pathlib import Path
import time

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT","1")
import numpy as np
import pygame

from jesus_coroado import DURATION, TAU, Scene, gauss, rgb

WIDTH, HEIGHT = 900, 1600
COLS, ROWS = 120, 128
CELL_X, CELL_Y = WIDTH/COLS, HEIGHT/ROWS
BACKGROUND = (3,4,7)
ROOT = Path(__file__).resolve().parent
STAGE = np.array(list(".,:;~+-x"))
CLOTH = np.array(list(".,:;irsxX234hHMGS#%@"))
CROWN = (
    "     *     ",
    " .   ^   . ",
    " ^_ / \\ _^ ",
    " |o\\o o/o| ",
    " \\o:o:o:o/ ",
    "  =======  ",
)


def map_glyphs(palette,level):
    return palette[np.rint(np.clip(level,0,1)*(len(palette)-1)).astype(int)]


class AsciiScene(Scene):
    def __init__(self):
        super().__init__(COLS,height=ROWS,paint_crown=False,gust_strength=1.05)
        pygame.font.init()
        mono = pygame.font.match_font("consolas,dejavusansmono,couriernew")
        self.font = pygame.font.Font(mono,12)
        self.font.set_bold(True)
        self.interface = pygame.font.Font(mono,16)
        self.surface = pygame.Surface((WIDTH,HEIGHT))
        self.air = True
        self.panel = True

    def compose(self,t):
        phase = (t%DURATION)*TAU/DURATION
        canvas = self.backdrop(phase)
        before = canvas[self.subject_slice].copy()
        self.robed_figure(canvas,phase)
        figure = np.zeros((ROWS,COLS),dtype=bool)
        figure[self.subject_slice] = np.max(canvas[self.subject_slice]-before,axis=-1)>35
        self.figure_bloom(canvas,phase)
        self.crown_light(canvas,phase)
        if self.air:
            swath = self.y-996-14*np.sin(self.x*.014+phase)
            wisps = (.43+.36*np.sin(self.x*.023-2*phase+self.y*.043)
                     +.19*np.sin(self.x*.038+phase-self.y*.055))
            fog = gauss(swath/56)*gauss((self.x-339)/217)*wisps*12
            canvas += fog[...,None]*rgb((1.3,1.07,.8))

        luma = canvas@rgb((.2126,.7152,.0722))
        rolloff = 188+67*(1-np.exp(-np.maximum(luma-188,0)/67))
        canvas *= np.where(luma>188,rolloff/np.maximum(luma,1),1)[...,None]
        luma = np.minimum(luma,rolloff)
        # Character density and color both express the fold shading.
        cells = np.full((ROWS,COLS)," ",dtype="<U1")
        ambient = (~figure)&(luma>9.5)&((luma>23)|(self.grain<(luma-13)/7))
        cells[ambient] = map_glyphs(STAGE,(luma[ambient]-10)/41)
        brightness = luma[figure]
        neutral = np.clip((brightness-158)/93,0,1)
        hair_or_hand = (self.y[figure]<549)|(brightness<130)
        density = np.where(hair_or_hand,.18+.80*np.clip((brightness-49)/203,0,1),
                           .26+.72*neutral)
        density += .018*self.grain[figure]
        cells[figure] = map_glyphs(CLOTH,density)
        gain = np.where(figure,1.03,1.20)
        color = np.clip(canvas*gain[...,None],0,255).astype(np.uint8)

        self.vault_letters(cells,color,figure,phase)
        self.gold_crown(cells,color,phase)
        if self.air:
            self.ember_letters(cells,color,phase)
        return cells,color

    def vault_letters(self,cells,color,figure,phase):
        dx,dy = self.x-360,self.y-701
        distance = np.hypot(dx,dy*.68)
        band = np.minimum(np.abs(distance-164),np.abs(distance-205))
        arches = ((band<3.0)&(self.y>405)&(self.y<898)&(~figure))
        arches &= (self.grain<.48)&(color[...,0]<41)
        line = np.where(np.abs(dx)>133,"|",np.where(dx<0,"/","\\"))
        cells[arches] = line[arches]
        light = (.76+.20*gauss(dy/211)+.07*math.sin(phase))[arches,None]
        color[arches] = np.maximum(color[arches],light*rgb((38,32,28))).astype(np.uint8)

    def gold_crown(self,cells,color,phase):
        col = COLS//2-6
        row = round(410*self.scale_y)
        flash = (.16+.84*max(0,math.cos(phase-.52))**8
                 +.65*max(0,math.cos(phase-3.65))**10)
        center = col+5
        # Rays grow out from the jewel. The crown is drawn last over their roots.
        for dx,dy,mark,length in ((-1,0,"-",9),(1,0,"-",9),(0,-1,"|",6),
                                  (-1,-1,"\\",4),(1,-1,"/",4),(-1,1,"/",3),(1,1,"\\",3)):
            for step in range(1,length+1):
                strength = flash**.8*(1-step/(length+1))**.85
                if strength<.11:
                    continue
                rr,cc = row+dy*step,center+dx*step
                cells[rr,cc] = mark if strength>.22 else "."
                color[rr,cc] = (255*strength,211*strength,111*strength)
        sweep = 5+6*math.sin(phase-.52)
        shine = rgb((249,174,53))
        highlight = rgb((255,255,224))
        for iy,line in enumerate(CROWN):
            for ix,char in enumerate(line):
                if char==" ":
                    continue
                rr,cc = row+iy,col+ix
                cells[rr,cc] = char
                reflection = math.exp(-((ix+.3*iy-sweep)/1.8)**2)
                mix = min(1,.12+.52*flash+.66*reflection+(.18 if char in "*^o" else 0))
                color[rr,cc] = shine*(1-mix)+highlight*mix

    def ember_letters(self,cells,color,phase):
        for a,b,c,d,e,f in self.particles:
            life = (a+b*.37+phase/TAU*(1+int(c*2)))%1
            xx = 360+(b-.5)*(264+125*life)+math.sin(phase*2+e*TAU)*15
            yy = 994-d*508-life*(41+e*76)
            lum = (.27+.58*c)*math.sin(math.pi*life)**1.7
            ix,iy = int(xx*self.scale),int(yy*self.scale_y)
            if (0<=iy<ROWS and 0<=ix<COLS and lum>.21 and cells[iy,ix] in (" ",".",",")):
                cells[iy,ix] = "+" if lum>.62 and f>.71 else "."
                color[iy,ix] = (int(186*lum),int(122*lum),int(61*lum))

    @lru_cache(maxsize=12288)
    def glyph(self,char,color):
        return self.font.render(char,True,color)

    def frame(self,t,*,ui=False,paused=False,speed=1.0):
        cells,colors = self.compose(t)
        rows,cols = np.nonzero(cells!=" ")
        used = colors[rows,cols]
        shades = np.minimum(255,np.rint(used.astype(float)/6)*6).astype(np.uint8).tolist()
        self.surface.fill(BACKGROUND)
        self.surface.blits(
            [(self.glyph(char,tuple(shade)),(round(c*CELL_X),round(r*CELL_Y)))
             for r,c,char,shade in zip(rows.tolist(),cols.tolist(),cells[rows,cols].tolist(),shades)],
            doreturn=False,
        )
        if ui and self.panel:
            for y,text in ((1458,"PAUSADO" if paused else f"AO VIVO   {speed:.2f}x"),
                           (1491,"ESPACO pausa   +/- velocidade   G nevoa"),
                           (1517,"R reinicia   S captura   H painel   ESC fecha")):
                self.surface.blit(self.interface.render(text,True,(149,129,100)),(48,y))
        return self.surface


def present(window,image):
    w,h = window.get_size()
    k = min(w/WIDTH,h/HEIGHT)
    size = max(1,round(WIDTH*k)),max(1,round(HEIGHT*k))
    window.fill(BACKGROUND)
    window.blit(pygame.transform.smoothscale(image,size),((w-size[0])//2,(h-size[1])//2))
    pygame.display.flip()


def live(args):
    pygame.display.init()
    display = pygame.display.Info()
    k = min(display.current_w*.9/WIDTH,display.current_h*.86/HEIGHT,1)
    window = pygame.display.set_mode((max(270,round(WIDTH*k)),max(480,round(HEIGHT*k))),pygame.RESIZABLE)
    pygame.display.set_caption("Jesus coroado | ASCII")
    scene,clock = AsciiScene(),pygame.time.Clock()
    t,speed,paused,count = 0.,1.,False,0
    started = time.perf_counter()
    while True:
        dt = min(clock.tick(args.fps)/1000,.1)
        for event in pygame.event.get():
            if event.type==pygame.QUIT or (event.type==pygame.KEYDOWN and event.key==pygame.K_ESCAPE):
                pygame.quit()
                return
            if event.type!=pygame.KEYDOWN:
                continue
            key = event.key
            if key==pygame.K_SPACE:
                paused = not paused
            elif key in (pygame.K_EQUALS,pygame.K_PLUS,pygame.K_KP_PLUS):
                speed = min(4,speed*1.25)
            elif key in (pygame.K_MINUS,pygame.K_KP_MINUS):
                speed = max(.25,speed/1.25)
            elif key==pygame.K_g:
                scene.air = not scene.air
            elif key==pygame.K_h:
                scene.panel = not scene.panel
            elif key==pygame.K_r:
                t,speed,paused = 0.,1.,False
            elif key==pygame.K_s:
                folder = ROOT/"capturas"
                folder.mkdir(exist_ok=True)
                target = folder/f"coroa_{time.time_ns()}.png"
                pygame.image.save(scene.frame(t),str(target))
                print(target)
        if not paused:
            t = (t+dt*speed)%DURATION
        present(window,scene.frame(t,ui=True,paused=paused,speed=speed))
        count += 1
        if args.frames and count>=args.frames:
            fps = count/(time.perf_counter()-started)
            print(f"{count} frames, {fps:.1f} fps, driver {pygame.display.get_driver()}")
            pygame.quit()
            return


def export(args):
    scene = AsciiScene()
    target = args.export
    ext = target.suffix.lower()
    if ext==".png":
        pygame.image.save(scene.frame(args.time),str(target))
        return
    if ext==".txt":
        cells,_ = scene.compose(args.time)
        target.write_text("\n".join("".join(row) for row in cells)+"\n",encoding="ascii")
        return
    if ext!=".mp4":
        raise SystemExit("Escolha uma extensão .png, .txt ou .mp4.")
    try:
        import imageio_ffmpeg
    except ImportError:
        raise SystemExit("Para exportar MP4, instale imageio-ffmpeg.") from None
    writer = imageio_ffmpeg.write_frames(str(target),(WIDTH,HEIGHT),fps=args.fps,codec="libx264",
        quality=9,macro_block_size=1,output_params=["-movflags","+faststart","-preset","fast"])
    writer.send(None)
    try:
        for i in range(DURATION*args.fps):
            frame = scene.frame(args.time+i/args.fps)
            writer.send(pygame.image.tobytes(frame,"RGB"))
    finally:
        writer.close()
    print(f"Salvo: {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export",type=Path)
    parser.add_argument("--time",type=float,default=0.)
    parser.add_argument("--fps",type=int,default=30)
    parser.add_argument("--frames",type=int,default=0)
    args = parser.parse_args()
    if not 1<=args.fps<=60 or args.frames<0:
        parser.error("Escolha 1 a 60 fps e um total de quadros não negativo.")
    (export if args.export else live)(args)


if __name__=="__main__":
    main()
