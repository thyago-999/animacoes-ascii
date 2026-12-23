import subprocess
import imageio_ffmpeg
import numpy as np
import gravar_codigo as editor
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw

work = Path("work")
work.mkdir(exist_ok=True)
target = Path("outputs/caveira_ascii_tiktok_60fps.mp4")
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
editor.FILE = Path("silencio_perfil.py")
editor.SOURCE = editor.FILE.read_text(encoding="utf-8")
editor.LINES = editor.SOURCE.splitlines()
scale = 2
width, step, left = 2160, 80, 210
font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf",58)
numbers = ImageFont.truetype("C:/Windows/Fonts/consola.ttf",48)
cell = font.getlength("0")
rows = editor.layout(85,226,int((width-left-46)/cell))
strip_h = len(rows)*step+104
BACKGROUND = editor.BACKGROUND
strip = Image.new("RGB",(width,strip_h),BACKGROUND)
draw = ImageDraw.Draw(strip)
draw.line((84*scale,0,84*scale,strip_h),fill="#1e2533",width=scale)
for index,(number,pad,indent,text,inks) in enumerate(rows):
    y = 22*scale+index*step
    if number:
        draw.text((66*scale,y+step//2),str(number),font=numbers,fill="#718098",anchor="rm")
    for x in range(0,indent,4):
        guide = round(left+cell*x)
        draw.line((guide,y,guide,y+step),fill="#242d3c",width=scale)
    j = 0
    while j<len(text):
        k = j+1
        while k<len(text) and inks[k]==inks[j]:
            k += 1
        if text[j:k].strip():
            draw.text((round(left+cell*(pad+j)),y+step//2),text[j:k],
                      font=font,fill=inks[j],anchor="lm")
        j = k

strip.save(work/"cinzas60_code.png",compress_level=1)
distance = strip_h + 330 - 1832
print("Linhas visuais:",len(rows),"pixels de rolagem:",distance,flush=True)

def smooth(v):
    u = np.clip(v,0,1)
    return u*u*(3-2*u)

def mask(name,array):
    h,w = array.shape
    (work/name).write_bytes(f"P5\n{w} {h}\n255\n".encode()+np.rint(array*255).astype(np.uint8).tobytes())

y = np.arange(794)
mask("cinzas60_text.pgm",np.broadcast_to((smooth(y/82)*smooth((794-y)/57))[:,None],(794,936)))
mask("cinzas60_base.pgm",np.broadcast_to(smooth((1120-np.arange(1120)[:,None])/97),(1120,1080)))

# Ease the scroll at both ends. Sample the high-resolution source before scaling it.
motion = "st(0,clip(n-58,0,1683));if(lt(ld(0),64),ld(0)*ld(0)/128,if(gt(ld(0),1619),1619-(1683-ld(0))^2/128,ld(0)-32))"
offset = f"round(({motion})*{distance}/1619)"
graph = (
    "[0:v]setpts=N/(60*TB)[top];"
    "[top][3:v]alphamerge[soft];color=0x10141d:size=1080x1920:rate=60:duration=30[matte];"
    "[matte][soft]overlay=shortest=1[base];"
    f"[1:v]format=yuv444p,pad=2160:{strip_h+330}:0:184:color=0x10141d,loop=loop=-1:size=1:start=0,setpts=N/(60*TB),"
    f"crop=2160:1832:0:'{offset}',scale=936:794:flags=lanczos,setsar=1,fade=t=in:st=0:d=0.52:color=0x10141d,fade=t=out:st=29.48:d=0.52:color=0x10141d[code];"
    "[code][2:v]alphamerge[bottom];[base][bottom]overlay=x=30:y=1020:shortest=1,format=yuv420p,setsar=1[final]"
)
cmd = [ffmpeg,"-hide_banner","-loglevel","error","-y","-filter_complex_threads","4",
       "-f","concat","-safe","1","-threads","3","-i",str(work/"cinzas60_lista.txt"),
       "-framerate","60","-i",str(work/"cinzas60_code.png")]
for filename in ("cinzas60_text.pgm","cinzas60_base.pgm"):
    cmd += ["-framerate","60","-i",str(work/filename)]
cmd += ["-filter_complex",graph,"-map","[final]","-frames:v","1800","-r","60",
        "-c:v","libx264","-profile:v","high","-level:v","4.2","-preset","veryfast",
        "-threads","5","-crf","16","-maxrate","22M","-bufsize","44M","-g","120",
        "-movflags","+faststart","-an","-progress","pipe:1",str(target)]
with subprocess.Popen(cmd,stdout=subprocess.PIPE,text=True) as process:
    step = 0
    for line in process.stdout:
        if line.startswith("frame=") and int(line.split("=")[1])>=step:
            print(line.strip(),flush=True)
            step += 300
    if process.wait():
        raise RuntimeError("Falha na composição")
