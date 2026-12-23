from pathlib import Path
import subprocess
import sys
import math
import random
import numpy as np
import imageio_ffmpeg

import natal_ascii_4k as art
from natal_ascii_4k import pygame

ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
work = Path("work")
work.mkdir(exist_ok=True)
out = Path("outputs")
out.mkdir(exist_ok=True)
target = out/"natal_arvore_e_codigo_60fps.mp4"
edges = work/"laterais_natal_60.mp4"
fps = 60


def draw_edges(test):
    # A pair of narrow extensions to continue the night scene past the portrait frame.
    rng = random.Random(7373)
    scene = art.AsciiScene()
    base = pygame.Surface((800,1920))
    base.fill(art.BACKGROUND)
    for side in range(2):
        for col in range(50):
            x = (side*50+col)*8
            edge = 49-col if side==0 else col
            for row in range(121):
                src = (edge+3 if side==0 else 131-edge)
                if row<55:
                    if rng.random()>.20:
                        continue
                    ch = rng.choice("....,:")
                    color = (31,48,83)
                elif row<91:
                    if edge>27:
                        src = 58-edge if side==0 else 76+edge
                    sample_row = row if row<79 else 73+(row-79)%6
                    ch = scene.cells[sample_row,src]
                    color = scene.colors[sample_row,src]
                else:
                    ch = rng.choice(".. :.,-;_~=.")
                    color = art.scaled((104,156,219),rng.uniform(.4,1))
                base.blit(scene.glyph(str(ch),art.scaled(color,1.03-.009*edge)),(x,row*15))
        # Snow on the tips of the nearer pines.
        for j in range(9):
            x0 = side*50+int(4.9*j)+rng.randint(0,3)
            height = rng.randint(11,29)
            bottom = rng.randint(91,96)
            for k in range(height):
                half = int((.18+.045*(k%4))*k)
                for dx in range(-half,half+1):
                    if not side*50<=x0+dx<side*50+50:
                        continue
                    snow = abs(dx)==half and k%4 in (1,3)
                    color = (126,162,200) if snow else (27,68,86)
                    glyph = rng.choice("/Yv\\+")
                    base.blit(scene.glyph(glyph,art.scaled(color,rng.uniform(.53,.94))),
                              ((x0+dx)*8,(bottom-height+k)*15))
    flakes = [(rng.uniform(0,800),rng.random(),rng.random()*math.tau,rng.choice([2,3,4,5,6,7]))
              for _ in range(300)]
    writer = imageio_ffmpeg.write_frames(str(edges),(800,1920),fps=fps,quality=8,codec="libx264",
                                         output_params=["-preset","veryfast","-threads","4"])
    writer.send(None)
    try:
        for n in range(1 if test else 1800):
            layer = base.copy()
            t = n/1800
            for x0,y0,a,rate in flakes:
                y = (y0+t*rate)*1960%1960-20
                x = (x0+27*math.sin(t*math.tau*3+a)+21*math.sin(t*math.tau*6-y*.002))%800
                ch = "." if rate<=3 else ("+" if rate<=5 else "*")
                level = (.28+rate*.078)*(.82+.18*math.sin(t*math.tau*9+a))
                flake = scene.flake(ch,art.scaled((216,236,255),round(level,1)))
                layer.blit(flake,(round(x),round(y)))
            writer.send(pygame.image.tobytes(layer,"RGB"))
    finally:
        writer.close()


def smooth(value):
    u = np.clip(value,0,1)
    return u*u*(3-2*u)


def mask(name, array):
    # Static ramp used as video alpha, saved as a one-frame grayscale stream.
    h,w = array.shape
    (work/name).write_bytes(f"P5\n{w} {h}\n255\n".encode()+np.rint(array*255).astype(np.uint8).tobytes())


def render_part(part):
    scene = art.AsciiScene()
    filename = work/f"natal_60_part_{part}.mp4"
    writer = imageio_ffmpeg.write_frames(str(filename),(1080,1920),fps=fps,codec="libx264",
        quality=None,macro_block_size=1,output_params=["-preset","ultrafast","-crf","13","-threads","1"])
    writer.send(None)
    try:
        for index in range(part*600,(part+1)*600):
            frame = scene.frame(index/fps)
            writer.send(pygame.image.tobytes(frame,"RGB"))
            if (index+1)%150==0:
                print(f"Parte {part+1}: {index%600+1}/600",flush=True)
    finally:
        writer.close()


def render():
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(render_part,p) for p in range(3)]
        draw_edges(False)
        for job in jobs:
            job.result()
    (work/"natal_60_list.txt").write_text(
        "".join(f"file 'natal_60_part_{i}.mp4'\n" for i in range(3)),encoding="ascii")


if __name__=="__main__":
    render()
