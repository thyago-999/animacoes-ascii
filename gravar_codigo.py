"""Render a scroll through the actual animation source using Python token positions."""
import builtins
import io
import keyword
from pathlib import Path
import subprocess
import sys
import tokenize
from PIL import Image, ImageDraw, ImageFont

OUT = Path("outputs")
OUT.mkdir(exist_ok=True)
WORK = Path("work")
WORK.mkdir(exist_ok=True)
FILE = Path("natal_ascii_4k.py")
SOURCE = FILE.read_text(encoding="utf-8")
LINES = SOURCE.splitlines()
BACKGROUND = "#10141d"
PLAIN = "#e3e9f2"
COLORS = {tokenize.STRING: "#abdb9a", tokenize.COMMENT: "#8799ab",
          tokenize.NUMBER: "#ffb681", tokenize.OP: "#b1bfd4"}


def highlights():
    inks = [[PLAIN]*len(line) for line in LINES]
    for token in tokenize.generate_tokens(io.StringIO(SOURCE).readline):
        row, col = token.start
        if row > len(LINES) or token.end[0] != row:
            continue
        word = token.string
        ink = COLORS.get(token.type,PLAIN)
        if token.type == tokenize.NAME:
            tail = LINES[row-1][token.end[1]:].lstrip()
            if keyword.iskeyword(word):
                ink = "#ce9afc"
            elif word=="self":
                ink = "#f18f9e"
            elif word.isupper() or word in ("math","np","pygame","Image","Path","random","time","os"):
                ink = "#6edac7"
            elif tail.startswith("(") or word in vars(builtins):
                ink = "#78baff"
            elif word[0].isupper():
                ink = "#fcce87"
        elif word in ("(",")","[","]","{","}"):
            ink = "#eed38c"
        elif word in ("=","+","-","*","/","**","==",">","<",">=","<=","+=","-="):
            ink = "#88daec"
        inks[row-1][col:token.end[1]] = [ink]*len(word)
    return inks


def layout(start, end, capacity):
    rows = []
    inks = highlights()
    for number in range(start,end+1):
        line = LINES[number-1]
        indent = len(line)-len(line.lstrip())
        pos = 0
        pieces = []
        while True:
            pad = min(indent+3,18) if pos else 0
            stop = min(len(line),pos+capacity-pad)
            if stop<len(line):
                for cut in range(stop,pos+(capacity-pad)//2,-1):
                    if line[cut-1] in " ,+-*/=":
                        stop = cut
                        break
            rows.append((number if not pos else None, pad, indent, line[pos:stop],
                         inks[number-1][pos:stop]))
            pieces.append(line[pos:stop])
            if stop==len(line):
                break
            pos = stop
        assert "".join(pieces)==line
    return rows


def prepare(short):
    scale = 2 if short else 1
    start, end = (295,448) if short else (1,len(LINES))
    width, height = 1080*scale,1920*scale
    header, step = 92*scale,40*scale
    left = 105*scale
    font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf",29*scale)
    numbers = ImageFont.truetype("C:/Windows/Fonts/consola.ttf",24*scale)
    cell = font.getlength("0")
    rows = layout(start,end,int((width-left-23*scale)/cell))
    body_h = height-header
    strip_h = len(rows)*step+52*scale
    name = "codigo_natal_30s_4k" if short else "codigo_natal_completo"
    top = Image.new("RGB",(width,header),"#090d14")
    draw = ImageDraw.Draw(top)

    def box(x1,y1,x2,y2):
        return tuple(v*scale for v in (x1,y1,x2,y2))

    draw.rectangle(box(0,0,462,92),fill=BACKGROUND)
    draw.rectangle(box(0,0,462,3),fill="#66b9ff")
    draw.rectangle(box(0,91,1080,92),fill="#242b39")
    draw.rounded_rectangle(box(44,26,67,46),radius=6*scale,fill="#5dadf6")
    draw.rounded_rectangle(box(35,36,56,56),radius=6*scale,fill="#5dadf6")
    draw.rounded_rectangle(box(46,47,69,66),radius=6*scale,fill="#ffd366")
    draw.rounded_rectangle(box(57,37,77,56),radius=6*scale,fill="#ffd366")
    draw.ellipse(box(49,29,52,32),fill=BACKGROUND)
    draw.ellipse(box(61,60,64,63),fill=BACKGROUND)
    draw.text((97*scale,47*scale),FILE.name,font=font,fill="#e3ebf7",anchor="lm")
    for y1,y2 in [(39,55),(55,39)]:
        draw.line(box(411,y1,427,y2),fill="#97a5b9",width=2*scale)
    draw.rounded_rectangle(box(943,34,973,60),radius=3*scale,outline="#8793a9",width=2*scale)
    draw.line(box(958,34,958,60),fill="#8793a9",width=2*scale)
    for x in (1011,1023,1035):
        draw.ellipse(box(x,45,x+4,49),fill="#a6b3c4")
    top.save(WORK/f"{name}_header.png")
    strip = Image.new("RGB",(width,strip_h),BACKGROUND)
    draw = ImageDraw.Draw(strip)
    draw.line(box(84,0,84,strip_h//scale),fill="#1e2533",width=scale)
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
    strip.save(WORK/f"{name}_body.png",compress_level=1)
    preview = Image.new("RGB",(width,height))
    preview.paste(top)
    preview.paste(strip.crop((0,0,width,body_h)),(0,header))
    preview.resize((675,1200),Image.Resampling.LANCZOS).save(WORK/f"{name}_test.png")
    duration = 30 if short else round((strip_h-body_h)/step/4.2)+4
    print(name,start,end,len(rows),duration,"seconds",flush=True)
    return name,width,body_h,strip_h-body_h,duration


def encode(spec):
    import imageio_ffmpeg
    name,width,body_h,distance,duration = spec
    fps = 30
    frames = duration*fps
    hold, ramp = 29, 32
    moving = frames-1-2*hold
    # Integrate a trapezoidal velocity profile for gentle starts and stops.
    clock = f"clip(n-{hold},0,{moving})"
    path = (f"st(0,{clock});if(lt(ld(0),{ramp}),ld(0)*ld(0)/{2*ramp},"
            f"if(gt(ld(0),{moving-ramp}),{moving-ramp}-({moving}-ld(0))^2/{2*ramp},ld(0)-{ramp/2}))")
    scroll = f"2*round(({path})*{distance/2}/{moving-ramp})"
    repeat = "format=yuv420p,loop=loop=-1:size=1:start=0,setpts=N/(30*TB)"
    filters = (f"[0:v]{repeat},crop={width}:{body_h}:0:'{scroll}'[body];"
               f"[1:v]{repeat}[top];[top][body]vstack=inputs=2[v]")
    output = OUT/f"{name}.mp4"
    command = [imageio_ffmpeg.get_ffmpeg_exe(),"-hide_banner","-loglevel","error","-y",
               "-framerate","30","-i",str(WORK/f"{name}_body.png"),
               "-framerate","30","-i",str(WORK/f"{name}_header.png"),
               "-filter_complex",filters,"-map","[v]","-frames:v",str(frames),
               "-c:v","libx264","-crf","15","-preset","veryfast","-threads","6",
               "-movflags","+faststart","-an",str(output)]
    subprocess.run(command,check=True)
    print(output,output.stat().st_size,flush=True)


if __name__=="__main__":
    for short in (True,False):
        spec = prepare(short)
        if "--test" not in sys.argv:
            encode(spec)
