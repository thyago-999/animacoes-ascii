"""Espada de fantasia com fogo vermelho em ASCII procedural."""
from __future__ import annotations

import argparse
from functools import lru_cache
import math
import os
from pathlib import Path
import time

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import numpy as np
import pygame

W,H = 900,1600
CW,CH = 6,10
COLS,ROWS = W//CW,H//CH
PERIOD = 6.
ORIGIN_X,ORIGIN_Y = 404,1080
BACKGROUND = (6,4,9)
ROOT = Path(__file__).resolve().parent
FIRE_GLYPHS = np.array(list(".,:;~+x*%#@"))
METAL_GLYPHS = np.array(list(".,:irsX25hMGS#9B@"))
HEAT_LEVELS = [0,.23,.42,.65,.83,1.]
HEAT_PALETTE = np.array([[17,2,9],[76,2,24],[156,5,38],
                         [226,13,53],[253,41,65],[255,123,133]])


def ramp(glyphs,strength):
    index = np.rint(np.clip(strength,0,1)*(len(glyphs)-1)).astype(int)
    return glyphs[index]


def heat_color(heat):
    return np.stack([np.interp(heat,HEAT_LEVELS,c) for c in HEAT_PALETTE.T],axis=-1)


def blade_width(y):
    run = np.clip(y/760,0,1)
    main = 61.-19.*run
    shoulder = .68+.32*np.clip((y-20)/57,0,1)
    tip = np.clip((768-y)/159,0,1)
    return np.maximum(main*shoulder*tip,0)


def flame_flow(x,y,phase):
    """Two traveling waves and a smaller turbulent layer."""
    base = .024*y-5*phase
    cross = .035*x
    sweep = np.sin(base+.7*np.sin(cross+.031*y-4*phase))
    ripple = np.sin(.052*y-8*phase-cross*1.4)
    fine = np.sin(.11*y-13*phase+cross*2.5)
    # Product of sines suggested by Nemotron, with integer temporal harmonics
    # so that the gust connects seamlessly on the next loop.
    gust = np.sin(.031*y-6*phase+cross*.45)*np.sin(2*phase+.004*y)
    up = np.clip(y/610,0,1)
    warp = (12*sweep+6*ripple+6*gust)*(0.55+.80*up)
    return warp, np.clip(.5+.23*sweep+.14*ripple+.09*fine+.09*gust,0,1)


class Scene:
    def __init__(self):
        pygame.font.init()
        font_path = pygame.font.match_font("consolas,dejavusansmono,couriernew")
        self.font = pygame.font.Font(font_path,11)
        self.font.set_bold(True)
        self.interface_font = pygame.font.Font(font_path,15)
        self.surface = pygame.Surface((W,H))
        self.X,self.Y = np.meshgrid((np.arange(COLS)+.5)*CW,(np.arange(ROWS)+.5)*CH)
        rng = np.random.default_rng(34071)
        self.grain = rng.random((ROWS,COLS))
        self.specs = rng.random((160,8))
        self.fire = True
        self.panel = True

    def compose(self,t):
        phase = math.tau*((t%PERIOD)/PERIOD)
        slant = .22+.029*math.sin(phase)+.011*math.sin(phase*2+.8)
        c,s = math.cos(slant),math.sin(slant)
        px,py = self.X-ORIGIN_X,ORIGIN_Y-self.Y
        x,y = px*c-py*s,px*s+py*c
        chars = np.full(self.X.shape," ",dtype="<U1")
        colors = np.zeros((*self.X.shape,3),dtype=np.uint8)
        width = blade_width(y)
        heat = self.flames(x,y,width,phase) if self.fire else np.zeros_like(x)
        if self.fire:
            self.embers(chars,colors,c,s,phase,back=True)
            # A sparse bed of low red glyphs gives each flame a visible penumbra.
            fire_mask = (heat>.11)&((heat>.29)|(self.grain<heat*2.45))
            density = np.clip((heat-.10)*1.05+self.grain*.16,0,1)
            chars[fire_mask] = ramp(FIRE_GLYPHS,density[fire_mask])
            colors[fire_mask] = heat_color(heat[fire_mask])
        self.sword(chars,colors,x,y,width,heat,phase)
        if self.fire:
            self.embers(chars,colors,c,s,phase,back=False)
        return chars,colors

    def flames(self,x,y,width,phase):
        up = np.maximum(y,0)
        wind,turbulence = flame_flow(x,up,phase)
        plume = np.clip((up-650)/245,0,1)
        lateral = wind+13*np.sin(up*.010-2*phase)+23*plume
        down_fade = np.clip((y+24)/125,0,1)
        top_fade = np.clip((987-up)/177,0,1)
        a = np.clip(up/850,0,1)
        glow = np.exp(-((np.abs(x-lateral*.65)-width-24)/(49+8*a))**2)
        field = glow*(.15+.27*turbulence)*down_fade*top_fade
        # Braided ribbons follow the edge, then curl past the point of the blade.
        for side in (-1,1):
            for k in range(4):
                offset = (k+1)*11
                bend = np.sin(up*(.013+k*.004)-(3+2*k)*phase+k*2.1+side*.85)
                echo = np.sin(up*(.043+k*.004)-(8+k)*phase-side*1.4+k*1.1)
                spread = (15+k*6)*(0.62+.64*a)
                edge = width+offset+spread*bend+6*echo
                center = side*edge + lateral*(.45+k*.19)
                rib = np.exp(-((x-center)/(11+4*k+8*plume))**2)
                contour = .5+.5*np.sin(up*(.019+k*.004)-(4+k)*phase+k*2.17+side*.93)
                streak = np.clip((contour+.53*turbulence-.32)*1.27,0,1)
                field += rib*streak*(.45-k*.041)*down_fade*top_fade
        # The upward jet breaks into asymmetric forks in the free air above the tip.
        above = np.clip((up-650)/125,0,1)*top_fade
        for k in range(3):
            center = lateral*(.87+.23*k)+(k-1)*(17+28*plume)
            center += (12+21*plume)*np.sin(up*(.018+.006*k)-(3+k*3)*phase+1.8*k)
            ribbon = np.exp(-((x-center)/(24-11*plume+k*2))**2)
            field += above*ribbon*(.24+.23*turbulence)
        foot = np.exp(-((y-37)/90)**2)*np.exp(-((np.abs(x)-70-lateral*.4)/37)**2)
        field += foot*(.22+.33*turbulence)
        return np.clip(field,0,1)

    def sword(self,chars,colors,x,y,width,heat,phase):
        ax = np.abs(x)
        blade = (y>=22)&(y<=767)&(ax<=width)
        profile = ax/np.maximum(width,1)
        bevel = np.clip((profile-.66)*3.05,0,1)
        ridge = np.exp(-(x/9.)**2)
        leading = np.exp(-((profile-.945)/.050)**2)
        mid = .5+.5*np.cos((y*.014+phase*2)+x*.029)
        edge = .15+bevel*.32+leading*.33+ridge*.06
        edge += np.where(x<0,.12,.01) + .085*mid
        cooling = edge[...,None]*np.array([155.,166.,184.])
        fire_light = (heat**1.23*(.44+.56*bevel))[...,None]*[146,20,37]
        steel = cooling+fire_light
        narrow = (ax<3.3)&(y>103)&(y<686)
        inscription = (ax<15)&(np.abs((y%69)-30)<5)&(y>137)&(y<615)&(ax<.55*np.abs((y%69)-30)+11)
        hot = narrow | inscription
        if self.fire:
            steel[hot] += (0.45+.18*mid[hot,None])*[169,24,43]
            edge[hot] += .15
        density = np.clip(edge+.08*self.grain,0,.98)
        chars[blade] = ramp(METAL_GLYPHS,density[blade])
        colors[blade] = np.clip(steel[blade],0,255)
        lick = self.fire & blade & (profile>.76) & (heat>.75) & (self.grain<.36)
        if np.any(lick):
            chars[lick] = ramp(FIRE_GLYPHS,heat[lick])
            colors[lick] = heat_color(heat[lick])

        # Swept quillons, wrapped grip, and two pieces of dark ruby ornament.
        arm = np.clip(ax/148,0,1)
        curve = 8+50*arm**1.65
        guard_width = 22-15*arm
        guard = (ax<148)&(np.abs(y-curve)<guard_width)
        guard_edge = np.clip(np.abs(y-curve)/np.maximum(guard_width,1),0,1)
        grip_width = 18+4*np.cos((y+117)*.019)
        grip = (y<=-12)&(y>=-208)&(ax<=grip_width)
        wrap = .5+.5*np.cos(y*.245+x*.118)
        handle_color = (.23+.27*wrap+.24*(1-np.abs(x+5)/34))[...,None]*[154,134,151]
        metal = (.25+.26*guard_edge+.17*(x<0)+.09*mid)[...,None]*[165,154,169]
        metal += (heat*.41)[...,None]*[126,24,34]
        collar = (ax<=23)&((np.abs(y+28)<9)|(np.abs(y+191)<9))
        pommel = (ax/33+np.abs(y+226)/35)<1
        ruby = (ax/29+np.abs(y-11)/37)<1
        inset = (ax/21+np.abs(y-11)/29)<1
        pommel_inset = (ax/17+np.abs(y+226)/20)<1
        hard = guard|collar|pommel|ruby
        chars[grip] = ramp(METAL_GLYPHS,.20+.47*wrap[grip])
        colors[grip] = np.clip(handle_color[grip],0,255)
        chars[hard] = ramp(METAL_GLYPHS,(.31+.41*guard_edge+.15*mid)[hard])
        colors[hard] = np.clip(metal[hard],0,255)
        jewel = inset|pommel_inset
        spark = .48+.20*np.cos(phase*2+.12)+.21*np.exp(-((x+8)/12)**2)
        chars[jewel] = ramp(FIRE_GLYPHS,spark[jewel])
        colors[jewel] = heat_color(np.clip(spark[jewel],0,1))

    def embers(self,chars,colors,c,s,phase,back):
        r = self.specs[:108] if back else self.specs[108:]
        shift = phase/math.tau
        life = np.mod(r[:,0]+shift*(2+np.floor(3*r[:,1])),1)
        side = np.where(r[:,2]<.5,-1,1)
        start = r[:,3]**.77*775
        y = start+life*(80+167*r[:,4])
        x = side*(blade_width(start)+19+(36+87*r[:,5])*life)
        x += (9+life*18)*np.sin(phase*3+life*6+r[:,6]*math.tau)
        screen_x,screen_y = ORIGIN_X+x*c+y*s,ORIGIN_Y-y*c+x*s
        cols,rows = (screen_x/CW).astype(int),(screen_y/CH).astype(int)
        strength = np.sin(np.pi*life)**1.55*(.28+.66*r[:,7])
        valid = (rows>=0)&(rows<ROWS)&(cols>=0)&(cols<COLS)&(strength>.14)
        rows,cols,strength = rows[valid],cols[valid],strength[valid]
        free = chars[rows,cols]==" "
        rows,cols,strength = rows[free],cols[free],strength[free]
        chars[rows,cols] = np.where(strength>.74,"*",np.where(strength>.46,"+","."))
        colors[rows,cols] = heat_color(strength*.93)

    @lru_cache(maxsize=8192)
    def glyph(self,char,color):
        return self.font.render(char,True,color)

    def frame(self,t,controls=False,paused=False,speed=1.):
        chars,colors = self.compose(t)
        self.surface.fill(BACKGROUND)
        rows,cols = np.nonzero(chars!=" ")
        values = (colors[rows,cols]//8*8).tolist()
        self.surface.blits([(self.glyph(g,tuple(v)),(x*CW,y*CH)) for x,y,g,v in
                            zip(cols.tolist(),rows.tolist(),chars[rows,cols].tolist(),values)],
                           doreturn=False)
        if controls and self.panel:
            status = "PAUSADO" if paused else f"AO VIVO  {speed:.2f}x"
            for y,text in ((1462,status),(1490,"ESPACO pausa   +/- velocidade   G fogo"),
                           (1518,"R reinicia   S captura   H painel   ESC sai")):
                self.surface.blit(self.interface_font.render(text,True,(154,93,111)),(48,y))
        return self.surface


def present(window,frame):
    ww,wh = window.get_size()
    scale = min(ww/W,wh/H)
    size = max(1,round(W*scale)),max(1,round(H*scale))
    window.fill(BACKGROUND)
    window.blit(pygame.transform.smoothscale(frame,size),((ww-size[0])//2,(wh-size[1])//2))
    pygame.display.flip()


def live(args):
    pygame.display.init()
    desktop = pygame.display.Info()
    scale = min(1,desktop.current_w*.90/W,desktop.current_h*.87/H)
    window = pygame.display.set_mode((max(270,round(W*scale)),max(480,round(H*scale))),pygame.RESIZABLE)
    pygame.display.set_caption("Espada flamejante | ASCII")
    scene,clock = Scene(),pygame.time.Clock()
    t,speed,paused,frames = 0.,1.,False,0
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
            elif key in (pygame.K_PLUS,pygame.K_EQUALS,pygame.K_KP_PLUS):
                speed = min(4,speed*1.25)
            elif key in (pygame.K_MINUS,pygame.K_KP_MINUS):
                speed = max(.25,speed/1.25)
            elif key==pygame.K_r:
                t,speed,paused = 0.,1.,False
            elif key==pygame.K_g:
                scene.fire = not scene.fire
            elif key==pygame.K_h:
                scene.panel = not scene.panel
            elif key==pygame.K_s:
                captures = ROOT/"capturas"
                captures.mkdir(exist_ok=True)
                path = captures/f"espada_{time.time_ns()}.png"
                pygame.image.save(scene.frame(t),str(path))
                print(path)
        if not paused:
            t = (t+dt*speed)%PERIOD
        present(window,scene.frame(t,True,paused,speed))
        frames += 1
        if args.frames and frames>=args.frames:
            print(f"{frames} quadros; {frames/(time.perf_counter()-started):.1f} fps; {pygame.display.get_driver()}")
            pygame.quit()
            return


def export(args):
    scene = Scene()
    target = Path(args.export)
    if target.suffix.lower()==".png":
        pygame.image.save(scene.frame(args.time),str(target))
        return
    if target.suffix.lower()!=".mp4":
        raise SystemExit("Use .png ou .mp4.")
    try:
        import imageio_ffmpeg
    except ImportError:
        raise SystemExit("Instale imageio-ffmpeg para exportar o MP4.") from None
    video = imageio_ffmpeg.write_frames(str(target),(W,H),fps=args.fps,codec="libx264",
                                      quality=8,macro_block_size=1,output_params=["-movflags","+faststart"])
    video.send(None)
    try:
        for frame_index in range(round(PERIOD*args.fps)):
            video.send(pygame.image.tobytes(scene.frame(args.time+frame_index/args.fps),"RGB"))
    finally:
        video.close()
    print(f"Salvo: {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export",help="Destino .png ou .mp4. Sem esta opcao, abre a janela.")
    parser.add_argument("--time",type=float,default=0.)
    parser.add_argument("--fps",type=int,default=30)
    parser.add_argument("--frames",type=int,default=0,help="Encerra a janela apos N quadros.")
    args = parser.parse_args()
    if not 1<=args.fps<=120 or args.frames<0:
        parser.error("Use 1 a 120 fps e um total nao negativo de quadros.")
    (export if args.export else live)(args)


if __name__=="__main__":
    main()
