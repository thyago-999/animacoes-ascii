from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
import sys
import imageio_ffmpeg
import numpy as np

import solar_ascii_v2 as solar
from solar_ascii_v2 import pygame

FPS = 60
FRAMES = 30*FPS
WORK = Path("work")
WORK.mkdir(exist_ok=True)


class VideoScene(solar.Scene):
    def draw_labels(self):
        for name,x,y,radius,color in self.positions:
            width,height = self.font_small.size(name)
            if name=="MERCURIO":
                # Keep Mercury's label clear of the solar glow during its transit.
                side = np.clip((x-solar.CX)/120,-1,1)
                lx = x-width/2+side*32
                ly = y-radius-height-14
            elif name=="URANO":
                lx,ly = x-width/2,y-radius-height-12
            else:
                lx,ly = x-width/2,y+radius+14
            rect = pygame.Rect(round(lx)-4,round(ly)-2,width+8,height+4)
            self.surface.fill(solar.BG,rect)
            self.text(name,lx,ly,tuple(int(70+c*.71) for c in color))


def camera():
    # Reframe the orbital plane in the top pane, keeping space for the right rail.
    solar.W, solar.H = 1080,1120
    solar.COLS, solar.ROWS = solar.W//solar.CW, solar.H//solar.CH
    solar.CX, solar.CY = 512,544
    angles = (3.73064,2.06167,6.08684,3.68155,1.81623,5.25235,.83449,3.09251)
    solar.PLANETS = tuple(replace(p,phase=a) for p,a in zip(solar.PLANETS,angles))
    scene = VideoScene()
    scene.hud = False
    scene.roll,scene.tilt,scene.zoom = -.68,.76,.81
    mono = pygame.font.match_font("consolas,dejavusansmono,couriernew")
    scene.font_small = pygame.font.Font(mono,20)
    return scene


def render(part):
    scene = camera()
    writer = imageio_ffmpeg.write_frames(str(WORK/f"solar60_{part}.mp4"),(solar.W,solar.H),
        fps=FPS,codec="libx264",quality=None,macro_block_size=1,
        output_params=["-preset","ultrafast","-crf","12","-threads","1"])
    writer.send(None)
    try:
        for i in range(part*600,(part+1)*600):
            frame = scene.frame(i/FPS)
            writer.send(pygame.image.tobytes(frame,"RGB"))
            if i%200==199:
                print(f"Parte {part+1}: {i%600+1}/600",flush=True)
    finally:
        writer.close()


if __name__=="__main__":
    scene = camera()
    samples = pygame.Surface((1620,560))
    for i,t in enumerate((0,15,29.983)):
        samples.blit(pygame.transform.smoothscale(scene.frame(t),(540,560)),(540*i,0))
    pygame.image.save(samples,str(WORK/"solar60_teste.png"))
    if "--test" not in sys.argv:
        with ProcessPoolExecutor(max_workers=3) as pool:
            list(pool.map(render,range(3)))
        (WORK/"solar60_lista.txt").write_text("".join(f"file 'solar60_{i}.mp4'\n" for i in range(3)),encoding="ascii")
