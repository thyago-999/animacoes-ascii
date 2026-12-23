from concurrent.futures import ProcessPoolExecutor
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
import silencio_perfil as cena
from silencio_perfil import pygame, imageio_ffmpeg, WORK, math

cena.original.W = cena.W = 1368
cena.original.COLS = cena.COLS = 228
SIZE = (1080,1120)

def render(k):
    scene = cena.Silence()
    writer = imageio_ffmpeg.write_frames(str(WORK/f"cinzas60_{k}.mp4"),SIZE,fps=60,
        codec="libx264",quality=None,macro_block_size=1,
        output_params=["-threads","1","-preset","ultrafast","-crf","12"])
    writer.send(None)
    try:
        for i in range(k*600,(k+1)*600):
            phase = math.tau*i/1800
            t = 3.78 + i*8/450 + .22*math.sin(phase)
            frame = scene.frame(t)
            zoom = (1-math.cos(phase*2+.5))*.5
            width = 1368-2*round(48*zoom)
            crop = (684-width//2,40+round(30*zoom),width,round(width*1120/1080))
            top = pygame.transform.smoothscale(frame.subsurface(crop),SIZE)
            if i in (0,701,1240):
                pygame.image.save(pygame.transform.smoothscale(top,(540,560)),str(WORK/f"cinzas_top{i}.png"))
            writer.send(pygame.image.tobytes(top,"RGB"))
            if i % 150 == 0:
                print(k,i,flush=True)
    finally:
        writer.close()

if __name__ == "__main__":
    if not (WORK/"bone_field.npy").exists():
        cena.original.build()
    with ProcessPoolExecutor(max_workers=3) as pool:
        list(pool.map(render,range(3)))
    (WORK/"cinzas60_lista.txt").write_text("".join(f"file 'cinzas60_{k}.mp4'\n" for k in range(3)),encoding="ascii")
