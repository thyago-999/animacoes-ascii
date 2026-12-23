"""Sistema solar procedural ASCII. Python 3.10+ / pygame-ce / NumPy.

Todas as formas visiveis sao glifos ASCII; nenhuma imagem e usada como textura.
As proporcoes e os periodos sao artisticos. Veja README.md para os controles.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from functools import lru_cache
import math
import os
from pathlib import Path
import time

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import numpy as np
import pygame

W, H = 900, 1600  # 9:16, independentemente do tamanho da janela.
CW, CH = 6, 10
COLS, ROWS = W // CW, H // CH
CX, CY = W / 2, H / 2
BG = (3, 5, 14)
RAMP = np.array(list(".,:;irsxXA253hMHGS#9B&@"))
ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Planet:
    name: str
    orbit: float
    radius: float
    phase: float
    speed: float
    color: tuple
    spin: float


PLANETS = (
    Planet("MERCURIO", 184, 20, 4.058, 0.114, (181, 166, 145), .20),
    Planet("VENUS", 248, 32, 1.309, 0.098, (239, 192, 116), -.07),
    Planet("TERRA", 319, 45, 4.55, 0.089, (65, 149, 227), .30),
    Planet("MARTE", 382, 30, 5.95, 0.078, (225, 107, 69), .27),
    Planet("JUPITER", 450, 82, 1.505, 0.054, (223, 173, 126), .40),
    Planet("SATURNO", 520, 65, 3.62, 0.043, (213, 164, 109), .34),
    Planet("URANO", 565, 46, 0.63, 0.036, (119, 215, 217), -.22),
    Planet("NETUNO", 615, 47, 5.25, 0.032, (75, 117, 235), .28),
)


def normalize(v):
    v = np.asarray(v, dtype=float)
    return v / max(float(np.linalg.norm(v)), 1e-8)


def waves(x, y, z):
    """Campo continuo e deterministico na superficie, sem ruido por quadro."""
    return (np.sin(3.8*x + 2.2*z + .8*np.sin(4*y)) * .48
            + np.sin(8.1*z - 5.7*y + 2*x) * .24
            + np.sin(15*x + 9*y - 7*z) * .15
            + np.sin(29*z + 19*y + 8*x) * .08)


class Scene:
    def __init__(self):
        pygame.font.init()
        path = pygame.font.match_font("consolas,dejavusansmono,couriernew")
        self.font = pygame.font.Font(path, 10)
        self.font.set_bold(True)
        self.font_title = pygame.font.Font(path, 29)
        self.font_small = pygame.font.Font(path, 16)
        self.surface = pygame.Surface((W, H))
        self.xx, self.yy = np.meshgrid((np.arange(COLS)+.5)*CW,
                                     (np.arange(ROWS)+.5)*CH)
        rng = np.random.default_rng(191)
        self.grain = rng.random((ROWS,COLS))
        self.sky = self.make_sky(rng)
        self.stars = [(int(row),int(col),float(phase),float(energy))
                      for row,col,phase,energy in zip(rng.integers(0,ROWS,420),
                      rng.integers(0,COLS,420),rng.uniform(0,math.tau,420),rng.uniform(45,178,420))]
        self.rocks = rng.uniform(0,1,(380,4))
        self.orbits = True
        self.labels = True
        self.hud = True
        self.corona = True
        self.roll = -.20
        self.tilt = .45
        self.zoom = 1.0
        self.positions = []
        self.label_surfaces = {}

    def make_sky(self, rng):
        # Two wisps along a diagonal strip of sky, sampled in character space.
        x, y = self.xx/W, self.yy/H
        dust = waves(x*3,y*5,1.3)+.38*waves(x*8,y*12,2.1)
        arc = x+1.9*y-1.29+.12*dust
        core = np.exp(-(arc/.27)**2)*np.clip(.56+dust,0,1.4)
        veil = np.exp(-((arc-.43)/.42)**2)*np.clip(.4-dust,0,1.2)
        ink = core[...,None]*np.array([36,75,122])+veil[...,None]*np.array([95,52,115])
        ink *= rng.uniform(.4,1.08,(ROWS,COLS,1))
        glyphs = rng.choice(list(".....,:+"),size=(ROWS,COLS))
        glyphs[self.grain>np.clip(.65*core+.38*veil,0,.8)] = " "
        return glyphs, np.clip(ink,0,255).astype(np.uint8)

    def asteroid_belt(self,t):
        angle,offset,brightness,drift = self.rocks.T
        world = self.world(398+23*offset,angle*math.tau+t*(.056+.008*drift))
        world[1] += (drift-.5)*16
        x,y,z,_ = self.project(world)
        c,r = (x/CW).astype(int),(y/CH).astype(int)
        valid = (c>=0)&(c<COLS)&(r>=0)&(r<ROWS)
        c,r = c[valid], r[valid]
        light = (40+90*brightness[valid])*(.92+.25*z[valid]/410)
        self.chars[r,c] = np.where(brightness[valid]>.84,"+",".")
        self.colors[r,c] = light[:,None]*np.array([1.,.85,.69])

    def bloom(self):
        # Diffuse the light emitted by the glyphs, retaining their sharp centers.
        ink = pygame.transform.smoothscale(self.surface,(225,400))
        ink.fill((23,23,24),special_flags=pygame.BLEND_RGB_SUB)
        halo = pygame.Surface(ink.get_size())
        for size in ((90,160),(25,44),(10,18)):
            blur = pygame.transform.smoothscale(ink,size)
            halo.blit(pygame.transform.smoothscale(blur,ink.get_size()),(0,0),
                      special_flags=pygame.BLEND_RGB_ADD)
        self.surface.blit(pygame.transform.smoothscale(halo,(W,H)),(0,0),
                          special_flags=pygame.BLEND_RGB_ADD)

    def reset_view(self):
        self.roll, self.tilt, self.zoom = -.20, .45, 1.0

    def world(self, radius, angle):
        u, v = radius*np.cos(angle), radius*np.sin(angle)
        cr, sr = math.cos(self.roll), math.sin(self.roll)
        return np.array([u*self.tilt*cr-v*sr,
                         u*self.tilt*sr+v*cr,
                         u*math.sqrt(1-self.tilt**2)])

    def project(self, world):
        scale = 4000 / (4000-world[2]) * self.zoom
        return CX+world[0]*scale, CY+world[1]*scale, world[2], scale

    def patch(self, x, y, radius):
        c0, c1 = max(0, int((x-radius)/CW)), min(COLS, int((x+radius)/CW)+1)
        r0, r1 = max(0, int((y-radius)/CH)), min(ROWS, int((y+radius)/CH)+1)
        sl = np.s_[r0:r1, c0:c1]
        return sl, (self.xx[sl]-x), (self.yy[sl]-y)

    def paint(self, sl, mask, depth, rgb, density):
        visible = mask & (depth >= self.depth[sl])
        self.depth[sl][visible] = np.broadcast_to(depth, visible.shape)[visible]
        value = np.clip(density, 0, 1)
        index = np.minimum((value*(len(RAMP)-1)).astype(int), len(RAMP)-1)
        self.chars[sl][visible] = np.broadcast_to(RAMP[index], visible.shape)[visible]
        colors = np.broadcast_to(np.clip(rgb, 0, 255).astype(np.uint8), (*visible.shape, 3))
        self.colors[sl][visible] = colors[visible]

    def orbit(self, p):
        a = np.linspace(0, math.tau, 1100)
        x, y, z, scale = self.project(self.world(p.orbit, a))
        cols, rows = (x/CW).astype(int), (y/CH).astype(int)
        valid = (cols >= 0) & (cols < COLS) & (rows >= 12) & (rows < ROWS-12)
        c, r, zz = cols[valid], rows[valid], z[valid]
        # An orbit is a guide, so it always sits behind the physical bodies.
        strength = 45 + 47*(zz/p.orbit+1)/2
        self.chars[r,c] = np.where(zz>p.orbit*.44,":",".")
        self.colors[r,c] = np.stack((strength*.52,strength*.85,strength*1.20),axis=-1)

    def sun(self, t):
        radius = 102*self.zoom
        x, y, z, scale = self.project(np.zeros(3))
        if self.corona:
            sl, dx, dy = self.patch(x, y, radius*2.08)
            rr = np.sqrt(dx*dx+dy*dy)/radius
            angle = np.arctan2(dy, dx)
            filament = .5+.5*np.sin(angle*19+1.7*np.sin(angle*7-t*.48)+t*.62)
            field = waves(dx/radius*2,dy/radius*2,t*.18)
            edge = (rr-1)/(.14+.15*filament+.07*field)
            strength = np.exp(-np.maximum(edge,0))*(.77+.23*filament)
            # Arcs anchored to the limb of the rotating photosphere.
            for a,extent in ((.59,.33),(2.67,.25),(4.08,.28),(5.7,.2)):
                arc = np.hypot(rr-1.01,np.sin((angle-a-.05*t)/2)*2)
                loop = extent*(.82+.16*np.sin(1.7*t+a))
                strength += .68*np.exp(-((arc-loop)/.039)**2)*np.exp(-(rr-1)**2/.32)
            mask = (rr>1)&(rr<2)&(self.grain[sl]<strength*1.55)
            rgb = np.stack([strength*332,strength*136,strength*29],axis=-1)
            self.paint(sl,mask,-1000,rgb,.10+strength*.58)
        sl, dx, dy = self.patch(x, y, radius)
        nx, ny = dx/radius, dy/radius
        d = nx*nx+ny*ny
        nz = np.sqrt(np.maximum(0, 1-d))
        a = t*.08
        tx, tz = nx*np.cos(a)+nz*np.sin(a), nz*np.cos(a)-nx*np.sin(a)
        noise = waves(tx*2.8, ny*2.8, tz*2.8)
        heat = np.clip(.49+.37*noise+.27*nz+.11*waves(tx*6,ny*6,t*.18),0,1)
        rgb = np.stack([np.full_like(heat, 255), 52+heat*185, 8+heat*105], axis=-1)
        self.paint(sl, d<=1, nz*radius, rgb, .24+heat*.74)

    def rings(self, x, y, z, radius, light):
        # Plano inclinado: profundidade varia de forma continua por celula.
        sl, dx, dy = self.patch(x, y, radius*2.10)
        angle, flatten = -.37, .39
        ca, sa = math.cos(angle), math.sin(angle)
        u, v = dx*ca+dy*sa, (-dx*sa+dy*ca)/flatten
        rho = np.sqrt(u*u+v*v)/radius
        ring_z = z-v*math.sqrt(1-flatten**2)
        mask = (rho>1.25) & (rho<2.08) & ~((rho>1.77) & (rho<1.86))
        bands = .74+.13*np.cos(rho*93)+.10*np.sin(rho*34)-.16*(rho>1.86)
        # Sombra projetada pela esfera sobre o plano dos aneis.
        rx, ry, rz = dx, dy, ring_z-z
        dot = rx*light[0]+ry*light[1]+rz*light[2]
        dist2 = rx*rx+ry*ry+rz*rz-dot*dot
        shadow = (dot<0) & (dist2 < radius**2)
        bands = bands*np.where(shadow, .24, 1.)
        rgb = bands[..., None]*np.array([240, 219, 184])
        self.paint(sl, mask, ring_z, rgb, .09+bands*.54)

    def sphere(self, p, t, world=None):
        if world is None:
            world = self.world(p.orbit, p.phase+t*p.speed)
        x, y, z, scale = self.project(world)
        radius = p.radius*scale
        light = normalize(-world + np.array([-65, -90, 160]))
        if p.name == "SATURNO":
            self.rings(x, y, z, radius, light)
        sl, dx, dy = self.patch(x, y, radius)
        nx, ny = dx/radius, dy/radius
        d = nx*nx+ny*ny
        nz = np.sqrt(np.maximum(0, 1-d))
        # Rotacao axial de coordenadas 3D, sem deslizar uma imagem sobre o disco.
        axial = -.16 if p.name != "URANO" else 1.18
        ax = nx*math.cos(axial)-ny*math.sin(axial)
        ay = nx*math.sin(axial)+ny*math.cos(axial)
        spin = t*p.spin
        tx, tz = ax*np.cos(spin)+nz*np.sin(spin), nz*np.cos(spin)-ax*np.sin(spin)
        field = waves(tx, ay, tz)
        base = np.empty((*d.shape, 3))
        base[:] = p.color
        texture = .82+.22*field
        if p.name == "TERRA":
            land = field + .16*np.sin(ay*7+tx*3) > .13
            base[land] = (70, 161, 105)
            desert = land & (np.abs(ay)<.30) & (field>.40)
            base[desert] = (181, 169, 105)
            ice = np.abs(ay)>.87
            base[ice] = (208, 232, 233)
            clouds = waves(tx*2+spin*.07, ay*2, tz*2)>.43
            base[clouds] = base[clouds]*.28 + np.array([213, 234, 246])*.72
        elif p.name in ("JUPITER", "SATURNO"):
            bands = np.sin(ay*33+field*2.8)+.3*np.sin(ay*76+tx*4)
            texture = .82+.16*bands+.10*field
            base[bands<-.45] *= np.array([.83, .66, .52])
            if p.name == "JUPITER":
                storm = ((tx-.37)/.26)**2+((ay-.28)/.13)**2 < 1
                base[storm & (tz>0)] = (197, 96, 63)
        elif p.name == "VENUS":
            texture = .84+.14*np.sin(ay*17+field*4)+.1*field
        elif p.name in ("URANO", "NETUNO"):
            texture = .85+.08*np.sin(ay*27+field*2)+field*.1
        elif p.name in ("MERCURIO", "LUA"):
            pits = np.maximum(0, np.sin(tx*35+ay*19)*np.cos(tz*31-ay*17))
            texture = .8+.2*field-.23*pits**5
        elif p.name == "MARTE":
            base[field<-.1] *= np.array([.62, .59, .56])
            base[ay<-.88] = (224, 204, 186)
        diffuse = np.maximum(0, nx*light[0]+ny*light[1]+nz*light[2])
        illumination = .33+.71*diffuse
        # Luz de preenchimento suave preserva o volume do hemisferio noturno.
        illumination += .24*nz
        rgb = base*texture[..., None]*illumination[..., None]*1.25
        if p.name in ("TERRA", "URANO", "NETUNO"):
            rim = np.maximum(0, 1-nz)**3 * (.3+.7*diffuse)
            rgb += rim[..., None]*np.array([18, 54, 80])
        rim = (1-nz)**2*(.33+.67*diffuse)
        rgb += rim[...,None]*np.array(p.color)*.46
        density = np.clip((.23+.68*illumination)*texture + field*.06, .04, 1)
        self.paint(sl, d<=1, z+nz*p.radius, rgb, density)
        if p.name != "LUA":
            self.positions.append((p.name, x, y, radius, p.color))
            self.label_surfaces[p.name] = (sl, d<=1, z+nz*p.radius)
        if p.name == "TERRA":
            ma = t*.48+.7
            moon_world = world+np.array([math.cos(ma)*64, math.sin(ma)*34, math.sin(ma)*45])
            self.sphere(Planet("LUA", 0, 9, 0, 0, (188, 191, 197), .12), t, moon_world)

    @lru_cache(maxsize=16384)
    def glyph(self, ch, color):
        return self.font.render(ch, True, color)

    def text(self, text, x, y, color=(130, 150, 170), font=None):
        font = font or self.font_small
        self.surface.blit(font.render(text, True, color), (round(x), round(y)))

    def draw_labels(self):
        sr = 112*self.zoom
        taken = [pygame.Rect(CX-sr, CY-sr, 2*sr, 2*sr)]
        for name, x, y, radius, color in self.positions:
            sl, mask, surface_depth = self.label_surfaces[name]
            visible = mask & np.isclose(self.depth[sl], surface_depth, atol=.01)
            if np.count_nonzero(visible) < max(1, np.count_nonzero(mask)*.22):
                continue
            tw, th = self.font_small.size(name)
            extra = radius*2.1 if name == "SATURNO" else radius
            candidates = [(x-tw/2, y+radius+17), (x-tw/2, y-radius-th-17),
                          (x+extra+12, y-th/2), (x-extra-tw-12, y-th/2)]
            for lx, ly in candidates:
                rect = pygame.Rect(lx-5, ly-3, tw+10, th+6)
                if rect.left<20 or rect.right>W-20 or rect.top<130 or rect.bottom>H-125:
                    continue
                if any(rect.colliderect(other) for other in taken):
                    continue
                if any(rect.colliderect(pygame.Rect(px-pr, py-pr, pr*2, pr*2))
                       for _, px, py, pr, _ in self.positions):
                    continue
                self.surface.fill(BG, rect)
                self.text(name, lx, ly, tuple(int(70+c*.71) for c in color))
                taken.append(rect)
                break

    def frame(self, t, paused=False, speed=1., fps=0.):
        self.chars, self.colors = (layer.copy() for layer in self.sky)
        self.depth = np.full((ROWS, COLS), -np.inf)
        self.positions = []
        self.label_surfaces = {}
        for r, c, phase, b in self.stars:
            b = int(b*(.76+.24*math.sin(t*1.35+phase)))
            self.chars[r, c] = "." if b<92 else ("+" if b<148 else "*")
            self.colors[r, c] = (b*.72, b*.82, b)
        if self.orbits:
            for p in PLANETS:
                self.orbit(p)
        self.asteroid_belt(t)
        self.sun(t)
        for p in PLANETS:
            self.sphere(p, t)
        self.surface.fill(BG)
        rows, cols = np.nonzero(self.chars != " ")
        colors = ((self.colors[rows, cols]//8)*8).tolist()
        chars = self.chars[rows, cols].tolist()
        blits = []
        for row, col, color, char in zip(rows.tolist(), cols.tolist(), colors, chars):
            glyph = self.glyph(char, tuple(color))
            blits.append((glyph, (col*CW, row*CH)))
        self.surface.blits(blits, doreturn=False)
        self.bloom()
        if self.labels:
            self.draw_labels()
        if self.hud:
            self.text("E S T U D O   O R B I T A L  /  0 2", 48, 43, (111, 142, 162))
            self.text("S I S T E M A   S O L A R", 48, 73, (224, 223, 209), self.font_title)
            self.text("ASCII PROCEDURAL   /   ESCALAS ARTISTICAS", 49, 115, (94, 113, 131))
            status = "PAUSADO" if paused else "AO VIVO"
            self.text(f"{status}   {speed:.2f}x   /   T + {t:07.2f}s", 48, H-112, (154, 171, 180))
            self.text("ESPACO pausa   +/- velocidade   R reinicia", 48, H-82)
            self.text("O orbitas  L nomes  G brilho  H painel  S captura", 48, H-59, (91, 112, 132))
            self.text("SETAS camera   roda zoom   F tela cheia   ESC sair", 48, H-36, (91, 112, 132))
        return self.surface


@dataclass
class Playback:
    t: float = 0.
    speed: float = 1.
    paused: bool = False

    def advance(self, dt):
        if not self.paused:
            self.t += min(max(dt, 0), .1)*self.speed

    def key(self, key, scene):
        if key == pygame.K_SPACE:
            self.paused = not self.paused
        elif key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
            self.speed = min(8., self.speed*1.25)
        elif key in (pygame.K_MINUS, pygame.K_KP_MINUS):
            self.speed = max(.125, self.speed/1.25)
        elif key == pygame.K_r:
            self.t, self.speed, self.paused = 0., 1., False
            scene.reset_view()
        elif key in (pygame.K_o, pygame.K_l, pygame.K_h, pygame.K_g):
            attr = {pygame.K_o:"orbits", pygame.K_l:"labels", pygame.K_h:"hud", pygame.K_g:"corona"}[key]
            setattr(scene, attr, not getattr(scene, attr))


def fit_size():
    info = pygame.display.Info()
    factor = min(1, info.current_w*.9/W, info.current_h*.86/H)
    return max(270, int(W*factor)), max(480, int(H*factor))


def present(window, frame):
    ww, wh = window.get_size()
    factor = min(ww/W, wh/H)
    size = (max(1, round(W*factor)), max(1, round(H*factor)))
    window.fill(BG)
    window.blit(pygame.transform.smoothscale(frame, size), ((ww-size[0])//2, (wh-size[1])//2))
    pygame.display.flip()


def live(args):
    pygame.display.init()
    window = pygame.display.set_mode(fit_size(), pygame.RESIZABLE)
    pygame.display.set_caption("Sistema Solar | ASCII procedural")
    scene, state, clock = Scene(), Playback(), pygame.time.Clock()
    fullscreen, running, count = False, True, 0
    started = time.perf_counter()
    while running:
        dt = clock.tick(args.fps)/1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEWHEEL:
                scene.zoom = float(np.clip(scene.zoom*1.05**event.y, .65, 1.4))
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_f:
                    fullscreen = not fullscreen
                    window = pygame.display.set_mode((0, 0) if fullscreen else fit_size(),
                                                      pygame.FULLSCREEN if fullscreen else pygame.RESIZABLE)
                elif event.key == pygame.K_s:
                    folder = ROOT / "capturas"
                    folder.mkdir(exist_ok=True)
                    dest = folder / f"solar_{time.time_ns()}.png"
                    pygame.image.save(scene.frame(state.t, state.paused, state.speed), str(dest))
                    print(f"Captura: {dest}")
                else:
                    state.key(event.key, scene)
        keys = pygame.key.get_pressed()
        scene.roll += (keys[pygame.K_RIGHT]-keys[pygame.K_LEFT])*dt*.4
        scene.tilt = float(np.clip(scene.tilt+(keys[pygame.K_UP]-keys[pygame.K_DOWN])*dt*.3, .2, .85))
        state.advance(dt)
        present(window, scene.frame(state.t, state.paused, state.speed, clock.get_fps()))
        count += 1
        if args.frames and count >= args.frames:
            running = False
    elapsed = time.perf_counter()-started
    print(f"Janela: {count} quadros / {elapsed:.2f}s / {count/max(elapsed,.001):.1f} fps / driver {pygame.display.get_driver()}")
    pygame.quit()


def export(args):
    """Exporta o mesmo renderizador ao vivo, com tempo fixo por quadro."""
    scene = Scene()
    scene.hud = not args.clean
    target = Path(args.export)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.suffix.lower() == ".png":
        pygame.image.save(scene.frame(args.time), str(target))
    elif target.suffix.lower() in (".mp4", ".gif"):
        count = max(1, round(args.seconds*args.fps))
        size = (args.width, args.width*16//9)
        if target.suffix.lower() == ".mp4":
            try:
                import imageio_ffmpeg
            except ImportError:
                raise SystemExit("Para exportar MP4: python -m pip install imageio-ffmpeg")
            writer = imageio_ffmpeg.write_frames(str(target), size, fps=args.fps,
                         codec="libx264", quality=None, macro_block_size=1,
                         output_params=["-movflags","+faststart","-preset","veryfast","-crf","16","-threads","5"])
            writer.send(None)
            try:
                for i in range(count):
                    frame = pygame.transform.smoothscale(scene.frame(args.time+i/args.fps), size)
                    writer.send(pygame.image.tobytes(frame, "RGB"))
                    if i % args.fps == 0:
                        print(f"Quadro {i}/{count}", flush=True)
            finally:
                writer.close()
        else:
            try:
                from PIL import Image
            except ImportError:
                raise SystemExit("Para exportar GIF: python -m pip install Pillow")
            frames = []
            for i in range(count):
                frame = pygame.transform.smoothscale(scene.frame(args.time+i/args.fps), size)
                frames.append(Image.frombytes("RGB", size, pygame.image.tobytes(frame, "RGB")))
            frames[0].save(target, save_all=True, append_images=frames[1:], duration=round(1000/args.fps), loop=0)
    else:
        raise SystemExit("Use .png, .mp4 ou .gif")
    print(f"Salvo: {target.resolve()}")
    pygame.quit()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", help="Saida .png, .mp4 ou .gif; sem esta opcao abre a janela")
    parser.add_argument("--seconds", type=float, default=12)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--width", type=int, default=1080, help="Largura do video/GIF, multiplo de 18")
    parser.add_argument("--time", type=float, default=0, help="Instante inicial da exportacao")
    parser.add_argument("--clean", action="store_true", help="Exporta sem cabecalho e painel")
    parser.add_argument("--frames", type=int, default=0, help="Fecha a janela apos N quadros; 0 = ilimitado")
    args = parser.parse_args()
    if args.fps<1 or args.fps>120 or args.seconds<=0 or args.width<180 or args.width%18:
        parser.error("fps: 1..120; seconds > 0; width >= 180 e multiplo de 18")
    if args.export:
        export(args)
    else:
        live(args)


if __name__ == "__main__":
    main()
