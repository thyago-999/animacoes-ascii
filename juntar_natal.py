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
target = out/"natal_arvore_e_codigo_4k.mp4"
edges = work/"laterais_natal.mp4"
fps = 30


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
    writer = imageio_ffmpeg.write_frames(str(edges),(800,1920),fps=30,quality=8,codec="libx264",
                                         output_params=["-preset","veryfast","-threads","4"])
    writer.send(None)
    try:
        for n in range(1 if test else 900):
            layer = base.copy()
            t = n/900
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


def compose(test):
    x = np.arange(1350)
    feather = smooth(np.minimum(x,1349-x)/98)
    mask("feather.pgm",np.broadcast_to(feather,(2240,1350)))
    y = np.arange(1800)
    mask("join.pgm",np.broadcast_to(smooth((y[:,None]-8)/182),(1800,2160)))
    # Follow the existing motion curve to expose the entire last page despite the shorter viewport.
    motion = "st(0,clip(n-29,0,841));if(lt(ld(0),32),ld(0)*ld(0)/64,if(gt(ld(0),809),809-(841-ld(0))^2/64,ld(0)-16))"
    crop_y = f"2*round(({motion})*1014/809)"
    graph = (
        "[0:v]scale=1350:2400:flags=lanczos,crop=1350:2240:0:44,split[tree][a];"
        "[a]scale=270:280,gblur=sigma=8,scale=2160:2240[amb];"
        "[2:v]scale=1000:2400,crop=1000:2240:0:44,split[el][er];"
        "[el]crop=500:2240:0:0,pad=2160:2240:0:0:color=0x030715[pad];"
        "[er]crop=500:2240:500:0[r];[pad][r]overlay=x=1660:y=0[land];"
        "[land][amb]blend=all_mode=normal:all_opacity=0.86[bg];"
        "[3:v]format=gray,loop=loop=-1:size=1:start=0,setpts=N/(30*TB)[alpha];"
        "[tree][alpha]alphamerge[fg];[bg][fg]overlay=x=404:y=0:shortest=1[top];"
        "[top]pad=2160:3840:0:0:color=0x10141d[base];"
        "[1:v]crop=2160:3656:0:184,pad=2160:3828:0:172:color=0x10141d,"
        f"crop=2160:1800:0:'{crop_y}',fade=t=in:st=0:d=0.8:color=0x10141d[code];"
        "[4:v]format=gray,loop=loop=-1:size=1:start=0,setpts=N/(30*TB)[band];"
        "[code][band]alphamerge[bottom];"
        "[base][bottom]overlay=x=0:y=2040:shortest=1,format=yuv420p[final]"
    )
    if test:
        graph = graph.replace("fade=t=in:st=0:d=0.8:color=0x10141d","null")
        graph += ";[final]scale=675:1200:flags=lanczos[view]"
    cmd = [ffmpeg,"-hide_banner","-loglevel","error","-y","-filter_complex_threads","4"]
    for path in [out/"natal_ascii_4k.mp4",out/"codigo_natal_30s_4k.mp4",edges,work/"feather.pgm",work/"join.pgm"]:
        cmd += ["-threads","3","-i",str(path)]
    cmd += ["-filter_complex",graph]
    if test:
        cmd += ["-map","[view]","-frames:v","1",str(work/"natal_duplo.png")]
    else:
        cmd += ["-map","[final]","-frames:v","900","-c:v","libx264","-preset","veryfast",
                "-threads","6","-crf","15","-movflags","+faststart","-an","-progress","pipe:1",str(target)]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,text=True) as process:
        step = 0
        for line in process.stdout:
            if line.startswith("frame=") and int(line.split("=")[1])>=step:
                print(line.strip(),flush=True)
                step += 120
        if process.wait():
            raise RuntimeError("Falha na composição")


test = "--test" in sys.argv
if "--reuse" not in sys.argv:
    draw_edges(test)
compose(test)
