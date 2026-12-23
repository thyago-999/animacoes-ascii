"""Anel de prata e diamante azul em ASCII procedural, 9:16."""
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

WIDTH, HEIGHT = 900, 1600
CELL_W, CELL_H = 6, 10
COLS, ROWS = WIDTH // CELL_W, HEIGHT // CELL_H
BACKGROUND = (3, 7, 15)
RAMP = np.array(list(".,:;irsxX253hMHGS#9B&@"))
ROOT = Path(__file__).resolve().parent
PERIOD = 8.0
INITIAL_PHASE = .39


def unit(v):
    v = np.asarray(v, dtype=float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-10)


def ring_mesh():
    """Silver band. The wider, flattened section reads as a metal ribbon."""
    a, b = np.meshgrid(np.arange(112)*math.tau/112, np.arange(24)*math.tau/24, indexing="ij")
    c, s = np.cos(a), np.sin(a)
    u, v = np.cos(b), np.sin(b)
    # Superellipse: rounded edges with a wide inner and outer face.
    radial = .134*np.sign(u)*np.abs(u)**.74
    axial = .19*np.sign(v)*np.abs(v)**.74
    points = np.stack(((.98+radial)*c, (.98+radial)*s, axial), axis=-1)
    nr = np.sign(u)*np.abs(u)**1.26/.134
    nz = np.sign(v)*np.abs(v)**1.26/.19
    normals = unit(np.stack((nr*c, nr*s, nz), axis=-1))
    ids = np.arange(a.size).reshape(a.shape)
    j, k = np.roll(ids, -1, 0), np.roll(ids, -1, 1)
    jk = np.roll(j, -1, 1)
    faces = np.stack((ids, j, jk, ids, jk, k), axis=-1).reshape(-1, 3)
    return points.reshape(-1, 3)[faces], normals.reshape(-1, 3)[faces]


def brilliant_mesh():
    """Closed gem with a table, crown, girdle and pointed pavilion."""
    def belt(n, radius, height, offset=0):
        a = (np.arange(n)+offset)*math.tau/n
        return np.column_stack((radius*np.cos(a), np.full(n, height), radius*np.sin(a)))

    top = belt(8, .205, 1.568, .5)
    girdle_hi = belt(16, .366, 1.391)
    girdle_lo = belt(16, .363, 1.357)
    pavilion = belt(8, .174, 1.142, .5)
    table_center = np.array([0., 1.568, 0.])
    culet = np.array([0., .982, 0.])
    all_faces, kinds = [], []

    def face(a, b, c, kind):
        all_faces.append((a,b,c))
        kinds.append(kind)

    for i in range(8):
        ni = (i+1) % 8
        g0, g1, g2 = 2*i, 2*i+1, (2*i+2)%16
        face(table_center, top[i], top[ni], 3)
        face(top[i], girdle_hi[g0], girdle_hi[g1], 2)
        face(top[i], girdle_hi[g1], girdle_hi[g2], 2)
        face(top[i], girdle_hi[g2], top[ni], 2)
        face(pavilion[i], girdle_lo[g1], girdle_lo[g0], 0)
        face(pavilion[i], girdle_lo[g2], girdle_lo[g1], 0)
        face(pavilion[i], pavilion[ni], girdle_lo[g2], 0)
        face(culet, pavilion[ni], pavilion[i], 0)
    for i in range(16):
        j = (i+1)%16
        face(girdle_hi[i], girdle_lo[i], girdle_lo[j], 1)
        face(girdle_hi[i], girdle_lo[j], girdle_hi[j], 1)
    faces = np.asarray(all_faces)
    normals = unit(np.cross(faces[:,1]-faces[:,0], faces[:,2]-faces[:,0]))
    outward = faces.mean(axis=1)-np.array([0.,1.323,0.])
    normals[np.sum(normals*outward,axis=1)<0] *= -1
    return faces, np.repeat(normals[:,None,:], 3, axis=1), np.array(kinds)


def tube(path, radii, sides=10):
    """Sweep a small round silver prong along a curved path."""
    path = np.array(path, dtype=float)
    tangents = unit(np.gradient(path, axis=0))
    side = unit(np.cross(tangents, [0.,0.,1.]))
    other = np.cross(tangents, side)
    angle = np.arange(sides)*math.tau/sides
    normal = (side[:,None,:]*np.cos(angle)[None,:,None]
              + other[:,None,:]*np.sin(angle)[None,:,None])
    points = path[:,None,:]+np.array(radii)[:,None,None]*normal
    grid = np.arange(len(path)*sides).reshape(len(path),sides)
    following = np.roll(grid, -1, axis=1)
    faces = np.stack((grid[:-1], grid[1:], following[1:],
                      grid[:-1], following[1:], following[:-1]), axis=-1).reshape(-1,3)
    return points.reshape(-1,3)[faces], normal.reshape(-1,3)[faces]


def make_mesh():
    steel, normals = ring_mesh()
    triangles, directions = [steel], [normals]
    for angular in (math.pi/4, 3*math.pi/4, 5*math.pi/4, 7*math.pi/4):
        c, s = np.cos(angular), np.sin(angular)
        path = [(c*r,y,s*r) for r,y in ((.088,1.016),(.215,1.103),(.29,1.228),
                                        (.342,1.373),(.321,1.426),(.286,1.438),(.262,1.435))]
        shape, n = tube(path, (.038,.045,.042,.038,.039,.036,.008))
        triangles.append(shape)
        directions.append(n)
    steel = np.concatenate(triangles)
    normals = np.concatenate(directions)
    gem, gem_n, cuts = brilliant_mesh()
    return (np.concatenate((steel,gem)), np.concatenate((normals,gem_n)),
            np.concatenate((np.full(len(steel),-1),cuts)))


def matrix(yaw, pitch, roll):
    a,b = math.cos(yaw),math.sin(yaw)
    c,d = math.cos(pitch),math.sin(pitch)
    e,f = math.cos(roll),math.sin(roll)
    return (np.array([[e,-f,0],[f,e,0],[0,0,1]]) @
            np.array([[1,0,0],[0,c,-d],[0,d,c]]) @
            np.array([[a,0,b],[0,1,0],[-b,0,a]]))


def rotating_reflection(normals, phase):
    # The NVIDIA draft supplied this moving lobe. Normalize its light direction.
    half_vector = unit((.49*math.cos(phase+.4),.49*math.sin(phase+.4),.76))
    return .72*np.clip(normals@half_vector,0,1)**30


class Scene:
    def __init__(self):
        pygame.font.init()
        font_path = pygame.font.match_font("consolas,dejavusansmono,couriernew")
        self.font = pygame.font.Font(font_path, 11)
        self.font.set_bold(True)
        self.ui_font = pygame.font.Font(font_path, 15)
        self.surface = pygame.Surface((WIDTH,HEIGHT))
        self.mesh, self.normals, self.material = make_mesh()
        self.xx, self.yy = np.meshgrid(np.arange(COLS),np.arange(ROWS))
        self.seed = np.random.default_rng(817).random((ROWS,COLS))
        self.glints = True
        self.panel = True
        self.pitch = .53
        self.zoom = 1.
        self.angle_offset = 0.

    def compose(self,t):
        phase = math.tau*(t%PERIOD)/PERIOD
        transform = matrix(INITIAL_PHASE+phase+self.angle_offset,
                           self.pitch+.033*math.sin(phase), -.19+.055*math.sin(phase))
        vertices = self.mesh@transform.T
        normals = self.normals@transform.T
        useful = np.max(normals[:,:,2],axis=1) > 0
        vertices,normals,materials = vertices[useful],normals[useful],self.material[useful]
        scale = 288*self.zoom
        perspective = 1/(1-vertices[:,:,2]*.085)
        xy = np.empty_like(vertices[:,:,:2])
        xy[:,:,0] = (WIDTH/2+vertices[:,:,0]*scale*perspective)/CELL_W-.5
        xy[:,:,1] = (HEIGHT*.551-vertices[:,:,1]*scale*perspective)/CELL_H-.5
        cell, depth, direction, material, facet = self.rasterize(xy,vertices,normals,materials)

        chars = np.full((ROWS,COLS)," ",dtype="<U1")
        colors = np.zeros((ROWS,COLS,3),np.uint8)
        gem = material >= 0
        lights, bright, shine = self.shade(direction,material,facet,phase)
        row,col = cell//COLS,cell%COLS
        glyph_index = np.clip(np.rint(bright*(len(RAMP)-1)),1,len(RAMP)-1).astype(int)
        chars[row,col] = RAMP[glyph_index]
        colors[row,col] = np.clip(lights,0,255)
        if self.glints:
            self.flare(chars,colors,row[gem],col[gem],shine[gem],phase,depth[gem])
        return chars, colors

    @staticmethod
    def rasterize(xy,vertices,normals,materials):
        # Expand each triangle's screen bounds only to the character cells it can cover.
        lo = np.ceil(xy.min(axis=1)).astype(int)
        hi = np.floor(xy.max(axis=1)).astype(int)
        lo = np.maximum(lo,(0,0))
        hi = np.minimum(hi,(COLS-1,ROWS-1))
        spans = np.maximum(hi-lo+1,0)
        counts = spans[:,0]*spans[:,1]
        entries = np.repeat(np.arange(len(xy)),counts)
        if not len(entries):
            return (np.zeros(0,int),np.zeros(0),np.zeros((0,3)),np.zeros(0,int),np.zeros(0,int))
        offset = np.arange(len(entries))-(np.cumsum(counts)-counts)[entries]
        x = lo[entries,0]+offset%spans[entries,0]
        y = lo[entries,1]+offset//spans[entries,0]
        a,b,c = (xy[entries,i,:] for i in range(3))
        ab,ac = b-a,c-a
        delta = np.column_stack((x,y))-a
        det = ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]
        safe = np.where(np.abs(det)>1e-9,det,1)
        v = (delta[:,0]*ac[:,1]-delta[:,1]*ac[:,0])/safe
        w = (ab[:,0]*delta[:,1]-ab[:,1]*delta[:,0])/safe
        u = 1-v-w
        inside = (u>=-1e-6)&(v>=-1e-6)&(w>=-1e-6)&(np.abs(det)>1e-9)
        tri = entries[inside]
        cells = y[inside]*COLS+x[inside]
        weights = np.column_stack((u[inside],v[inside],w[inside]))
        depth = np.sum(weights*vertices[tri,:,2],axis=1)
        order = np.lexsort((-depth,cells))
        if not len(order):
            return (np.zeros(0,int),np.zeros(0),np.zeros((0,3)),np.zeros(0,int),np.zeros(0,int))
        pick = order[np.r_[True,np.diff(cells[order])!=0]]
        tri_id = tri[pick]
        n = unit(np.sum(weights[pick,:,None]*normals[tri_id],axis=1))
        return cells[pick],depth[pick],n,materials[tri_id],tri_id

    @staticmethod
    def shade(n, material, facet, phase):
        # The "studio" is fixed to the camera, so reflection bands move over the metal.
        def lamp(vector, exponent):
            return np.maximum(0,n@unit(vector))**exponent

        x,y,z = n.T
        key = lamp((-.68,.51,.72),14)
        rim = lamp((.78,-.24,.47),24)
        overhead = lamp((.13,.91,.43),16)
        fill = lamp((.28,.08,1),5)
        softbox = np.exp(-((x+.36+.25*y)/.20)**2)*np.maximum(0,z+.21)
        linebox = np.exp(-((x-.53+.14*y)/.105)**2)*np.maximum(0,z+.33)
        dark_reflection = .22+.16*(1+np.sin(9*x-4*y+2*z))*.5
        metal = np.clip(dark_reflection+.32*softbox+.36*linebox+.44*key+.46*rim
                        +.34*overhead+.16*fill,0,1)
        silver = metal[:,None]*np.array([196,216,237])+key[:,None]*[42,39,27]
        silver += (linebox+rim)[:,None]*[7,19,38]
        density = .08+.88*metal

        is_gem = material>=0
        random_facet = .5+.5*np.sin(facet*13.773)
        broad = lamp((-.39,.69,.65),3)+lamp((.68,.40,.63),5)*.66
        refraction = np.clip(.16+.42*broad+.18*random_facet+.14*(1-z),0,1)
        table = material==3
        refraction[table] *= .92
        spec = (lamp((-.33,.72,.60),30)*1.7 + lamp((.57,.34,.75),38)*1.55
                + lamp((.09,-.27,.96),47)*1.1)
        spec *= .81+.19*np.cos(phase*3+.6)
        spec += rotating_reflection(n,phase)
        base = refraction[:,None]*np.array([35,133,235]) + material[:,None]*[3.,4.,3.]
        base += (random_facet*.12)[:,None]*[0,62,135]
        cyan = np.minimum(spec,1.35)[:,None]*[139,185,210]
        silver[is_gem] = (base+cyan)[is_gem]
        density[is_gem] = np.clip((.13+refraction*.67+spec*.39)[is_gem],.13,1)
        return silver,density,spec

    def flare(self,chars,colors,rows,cols,strength,phase,depth):
        if not len(rows):
            return
        occupied = chars!=" "
        # A spotlight aligns with the camera twice per turn. The strongest pulse
        # lasts about half a second, leaving the blue facets visible in between.
        main = max(0,math.cos(phase-.43))**15
        secondary = .84*max(0,math.cos(phase-3.59))**23
        pulse = max(main,secondary)
        score = strength+.035*depth
        peak = float(score.max())
        weights = np.maximum(score-peak*.83,1e-7)**2
        px = int(np.round(np.average(cols,weights=weights)))
        py = int(np.round(np.average(rows,weights=weights)))
        ref_x, ref_y = (cols-px)*CELL_W,(rows-py)*CELL_H
        nearest = int(np.argmin(ref_x**2+ref_y**2))
        px,py = int(cols[nearest]),int(rows[nearest])

        # Use only a small region of the ASCII grid around the lit facet.
        box = np.s_[max(0,py-19):min(ROWS,py+20),max(0,px-32):min(COLS,px+33)]
        dx,dy = (self.xx[box]-px)*CELL_W,(self.yy[box]-py)*CELL_H
        rr = dx*dx+dy*dy
        glow = .10+min(.25,max(0,peak)*.16)+.70*pulse
        halo = np.exp(-rr/(57+44*pulse)**2)*glow
        dust = (~occupied[box])&(self.seed[box]<halo*.83)&(halo>.055)
        glyph = chars[box]
        tint = colors[box]
        glyph[dust] = np.where(halo[dust]>.46,":",".")
        tint[dust] = np.clip(halo[dust,None]*np.array([77,172,255]),0,255)
        if pulse<.10:
            return

        def ray(along,across,reach,width):
            taper = np.maximum(0,1-np.abs(along)/reach)
            return taper**1.35*np.exp(-np.abs(across)/width)

        rays = np.stack((ray(dx,dy,94+92*pulse,2.2),
                         ray(dy,dx,103+86*pulse,2.4),
                         ray((dx+dy)*.707,(dy-dx)*.707,94,2.8)*.72,
                         ray((dx-dy)*.707,(dy+dx)*.707,94,2.8)*.72))
        brightest_ray = rays.max(axis=0)*pulse
        ray_mask = brightest_ray>.12
        ray_glyphs = np.array(["-","|","\\","/"])
        glyph[ray_mask] = ray_glyphs[rays.argmax(axis=0)[ray_mask]]
        ray_color = np.minimum(1,brightest_ray*2.1)[ray_mask,None]*[181,231,255]
        tint[ray_mask] = np.maximum(tint[ray_mask],ray_color).astype(np.uint8)

        # Specular bloom saturates close to the facet and bleeds into the stone.
        core = pulse*np.exp(-rr/(12+20*pulse)**2)
        bloom = core>.20
        tint[bloom] = np.clip(tint[bloom].astype(float)+core[bloom,None]*[230,234,255],0,255)
        glyph[bloom & (core>.54)] = "*"
        glyph[(dx==0)&(dy==0)] = "+" if pulse<.75 else "@"

    @lru_cache(maxsize=8192)
    def glyph(self,glyph,color):
        return self.font.render(glyph,True,color)

    def frame(self,t,controls=False,paused=False,speed=1):
        self.surface.fill(BACKGROUND)
        chars,colors = self.compose(t)
        r,c = np.nonzero(chars!=" ")
        shades = (colors[r,c]//8*8).tolist()
        blits = [(self.glyph(ch,tuple(color)),(x*CELL_W,y*CELL_H))
                 for x,y,ch,color in zip(c.tolist(),r.tolist(),chars[r,c].tolist(),shades)]
        self.surface.blits(blits,doreturn=False)
        if controls and self.panel:
            status = "PAUSADO" if paused else f"AO VIVO  {speed:.2f}x"
            for y,txt in ((1458,status),(1490,"ESPACO pausa   +/- velocidade   G brilho"),
                          (1516,"SETAS vista   R reinicia   S captura   H painel   ESC sai")):
                self.surface.blit(self.ui_font.render(txt,True,(107,137,157)),(48,y))
        return self.surface


def present(window, frame):
    ww,wh = window.get_size()
    ratio = min(ww/WIDTH,wh/HEIGHT)
    dest = max(1,round(WIDTH*ratio)),max(1,round(HEIGHT*ratio))
    window.fill(BACKGROUND)
    window.blit(pygame.transform.smoothscale(frame,dest),((ww-dest[0])//2,(wh-dest[1])//2))
    pygame.display.flip()


def live(args):
    pygame.display.init()
    info = pygame.display.Info()
    factor = min(.92*info.current_w/WIDTH,.86*info.current_h/HEIGHT,1)
    window = pygame.display.set_mode((round(WIDTH*factor),round(HEIGHT*factor)),pygame.RESIZABLE)
    pygame.display.set_caption("Joia ASCII | Prata e diamante azul")
    scene,clock = Scene(),pygame.time.Clock()
    t,speed,paused,count = 0.,1.,False,0
    started = time.perf_counter()
    while True:
        dt = min(.1,clock.tick(args.fps)/1000)
        for event in pygame.event.get():
            if event.type==pygame.QUIT or (event.type==pygame.KEYDOWN and event.key==pygame.K_ESCAPE):
                pygame.quit()
                return
            if event.type==pygame.MOUSEWHEEL:
                scene.zoom = float(np.clip(scene.zoom*1.075**event.y,.62,1.36))
            if event.type!=pygame.KEYDOWN:
                continue
            if event.key==pygame.K_SPACE:
                paused = not paused
            elif event.key in (pygame.K_PLUS,pygame.K_EQUALS,pygame.K_KP_PLUS):
                speed = min(4,speed*1.25)
            elif event.key in (pygame.K_MINUS,pygame.K_KP_MINUS):
                speed = max(.25,speed/1.25)
            elif event.key==pygame.K_g:
                scene.glints = not scene.glints
            elif event.key==pygame.K_h:
                scene.panel = not scene.panel
            elif event.key==pygame.K_r:
                t,speed,paused,scene.zoom,scene.pitch,scene.angle_offset = 0.,1.,False,1.,.53,0.
            elif event.key==pygame.K_s:
                output = ROOT/"capturas"
                output.mkdir(exist_ok=True)
                dest = output/f"joia_{time.time_ns()}.png"
                pygame.image.save(scene.frame(t),str(dest))
                print(dest)
        keys = pygame.key.get_pressed()
        scene.pitch = float(np.clip(scene.pitch+(keys[pygame.K_UP]-keys[pygame.K_DOWN])*dt*.7,.08,1.15))
        scene.angle_offset += (keys[pygame.K_RIGHT]-keys[pygame.K_LEFT])*dt
        if not paused:
            t = (t+dt*speed)%PERIOD
        present(window,scene.frame(t,True,paused,speed))
        count += 1
        if args.frames and count>=args.frames:
            print(f"{count} quadros; {count/(time.perf_counter()-started):.1f} fps; {pygame.display.get_driver()}")
            pygame.quit()
            return


def export(args):
    target = Path(args.export)
    scene = Scene()
    if target.suffix.lower()==".png":
        pygame.image.save(scene.frame(args.time),str(target))
        return
    if target.suffix.lower()!=".mp4":
        raise SystemExit("A exportacao aceita .png ou .mp4.")
    try:
        import imageio_ffmpeg
    except ImportError:
        raise SystemExit("Para exportar MP4: python -m pip install imageio-ffmpeg") from None
    writer = imageio_ffmpeg.write_frames(str(target),(WIDTH,HEIGHT),fps=args.fps,
                                         codec="libx264",quality=8,macro_block_size=1,
                                         output_params=["-movflags","+faststart"])
    writer.send(None)
    try:
        for i in range(round(PERIOD*args.fps)):
            writer.send(pygame.image.tobytes(scene.frame(args.time+i/args.fps),"RGB"))
    finally:
        writer.close()
    print(f"Salvo: {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export",help="Destino PNG ou MP4. Sem a opcao, abre a janela.")
    parser.add_argument("--time",type=float,default=0,help="Instante inicial para a exportacao.")
    parser.add_argument("--fps",type=int,default=30)
    parser.add_argument("--frames",type=int,default=0,help="Encerra a janela apos N quadros.")
    args = parser.parse_args()
    if not 1<=args.fps<=120 or args.frames<0:
        parser.error("fps deve estar entre 1 e 120; frames deve ser 0 ou mais.")
    if args.export:
        export(args)
    else:
        live(args)


if __name__=="__main__":
    main()
