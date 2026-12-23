from natal_tiktok import np, subprocess, work, target, edges, mask, smooth, ffmpeg

x = np.arange(676)
mask("natal60_sides.pgm",np.broadcast_to(smooth(np.minimum(x,675-x)/50),(1120,676)))
y = np.arange(794)
mask("natal60_text.pgm",np.broadcast_to((smooth(y/82)*smooth((794-y)/57))[:,None],(794,936)))
mask("natal60_base.pgm",np.broadcast_to(smooth((1120-np.arange(1120)[:,None])/97),(1120,1080)))

# Ease the scroll at both ends. Sample the high-resolution source before scaling it.
motion = "st(0,clip(n-58,0,1683));if(lt(ld(0),64),ld(0)*ld(0)/128,if(gt(ld(0),1619),1619-(1683-ld(0))^2/128,ld(0)-32))"
offset = f"round(({motion})*15082/1619)"
graph = (
    "[0:v]setpts=N/(60*TB),scale=676:1200:flags=lanczos,crop=676:1120:0:22,setsar=1,split[tree][a];"
    "[a]scale=136:140,gblur=sigma=4,scale=1080:1120,setsar=1[amb];"
    "[2:v]scale=500:1200,crop=500:1120:0:22,split[el][er];"
    "[el]crop=250:1120:0:0,pad=1080:1120:0:0:color=0x030715[pad];"
    "[er]crop=250:1120:250:0[r];[pad][r]overlay=x=830:y=0[land];"
    "[land][amb]blend=all_mode=normal:all_opacity=0.86[bg];"
    "[tree][3:v]alphamerge[fg];[bg][fg]overlay=x=202:y=0:shortest=1[top];"
    "[top][5:v]alphamerge[soft];color=0x10141d:size=1080x1920:rate=60:duration=30[matte];"
    "[matte][soft]overlay=shortest=1[base];"
    "[1:v]format=yuv444p,pad=2160:16914:0:184:color=0x10141d,loop=loop=-1:size=1:start=0,setpts=N/(60*TB),"
    f"crop=2160:1832:0:'{offset}',scale=936:794:flags=lanczos,setsar=1,fade=t=in:st=0:d=0.8:color=0x10141d[code];"
    "[code][4:v]alphamerge[bottom];[base][bottom]overlay=x=30:y=1020:shortest=1,format=yuv420p,setsar=1[final]"
)
cmd = [ffmpeg,"-hide_banner","-loglevel","error","-y","-filter_complex_threads","4",
       "-f","concat","-safe","1","-threads","3","-i",str(work/"natal_60_list.txt"),
       "-framerate","60","-i",str(work/"codigo_natal_30s_4k_body.png"),
       "-threads","2","-i",str(edges)]
for filename in ("natal60_sides.pgm","natal60_text.pgm","natal60_base.pgm"):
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
