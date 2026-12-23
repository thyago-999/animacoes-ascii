"""Noite de Natal em ASCII. Cena procedural em loop de trinta segundos."""
from __future__ import annotations

import argparse
from functools import lru_cache
import math
import os
from pathlib import Path
import random
import time

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import numpy as np
import pygame

COLS, ROWS = 135, 128
CELL_X, CELL_Y = 8, 15
WIDTH, HEIGHT = COLS*CELL_X, ROWS*CELL_Y
MID = COLS//2
DURATION = 30
TAU = math.tau
ROOT = Path(__file__).resolve().parent
BACKGROUND = (3, 7, 21)
PALETTE = [(255, 55, 90), (255, 196, 58), (74, 211, 255), (255, 89, 181),
           (255, 133, 43), (156, 127, 255)]
# Launch time denotes the instant of detonation. Negative ages show the ascent.
OPENING = [
    (-1.02, 30, 20, 30, (255, 65, 117)), (-.59, 103, 27, 29, (62, 205, 255)),
    (.48, 74, 13, 19, (255, 180, 66)), (1.31, 20, 42, 19, (161, 116, 255)),
    (1.94, 99, 17, 32, (255, 96, 156)), (2.95, 39, 23, 34, (55, 233, 208)),
    (3.68, 113, 40, 23, (255, 163, 51)), (4.56, 76, 17, 30, (159, 111, 255)),
    (5.12, 23, 31, 24, (255, 72, 82)), (5.96, 107, 24, 29, (58, 231, 222)),
    (6.65, 50, 16, 27, (255, 184, 62)), (7.39, 17, 39, 22, (100, 153, 255)),
    (7.92, 92, 20, 27, (224, 98, 255)),
]


# Alternate the launch positions, colors and timing across three movements.
SHOW = list(OPENING)
for index, (start, x, y, radius, color) in enumerate(OPENING):
    SHOW.append((start+10+.23*math.sin(index), COLS-1-x, y+3, radius, OPENING[(index+4)%13][4]))
    SHOW.append((start+20+.19*math.cos(index), x+round(4*math.sin(index)), y+1,
                 radius+2, OPENING[(index+8)%13][4]))


def scaled(color, strength):
    return tuple(min(255, round(c*strength)) for c in color)


def tint(base, target, amount):
    return tuple(round(a+(b-a)*amount) for a, b in zip(base, target))


class AsciiScene:
    def __init__(self,scale=1):
        self.rng = random.Random(1225)
        pygame.font.init()
        mono = pygame.font.match_font("consolas,dejavusansmono,couriernew")
        self.cell_x, self.cell_y = CELL_X*scale, CELL_Y*scale
        self.font = pygame.font.Font(mono, 14*scale)
        self.font.set_bold(True)
        self.flake_fonts = {}
        for mark, size in [(".",15),("+",17),("*",23),("o",17)]:
            font = pygame.font.Font(mono,size*scale)
            font.set_bold(True)
            self.flake_fonts[mark] = font
        self.surface = pygame.Surface((WIDTH*scale, HEIGHT*scale))
        self.snow = self.fireworks = True
        self.panel = False
        self.cells = np.full((ROWS, COLS), " ", dtype="<U1")
        self.colors = np.zeros((ROWS, COLS, 3), dtype=np.float32)
        self.solid = np.zeros((ROWS, COLS), dtype=bool)
        self.lights = []
        self.stars = []
        self.landscape()
        self.tree()
        self.presents()
        self.base = self.cells.copy(), self.colors.copy()
        self.flakes = []
        for depth, count in enumerate((236, 172, 102)):
            for _ in range(count):
                self.flakes.append((depth, self.rng.uniform(0, COLS), self.rng.random(),
                                    self.rng.random()*TAU, self.rng.random()))
        self.shells = []
        for i, (_, _, _, size, tone) in enumerate(SHOW):
            sparks = []
            willow = i%3==0
            for k in range(int(size*3.4)):
                # Rays with different line-of-sight components form a sphere in depth.
                angle = k*2.39996+self.rng.uniform(-.12,.12)
                z = self.rng.uniform(-1,1)
                projection = math.sqrt(1-z*z)
                speed = size*projection*self.rng.uniform(.84,1.11)
                vx, vy = speed*math.cos(angle),speed*math.sin(angle)*CELL_X/CELL_Y
                if willow:
                    vy = vy*.85-3
                life = self.rng.uniform(1.4,2.12)+(.36 if willow else 0)
                tint_factor = .08+.46*(1-projection)
                ink = tint(tone,(255,231,159),tint_factor)
                sparks.append((vx,vy,life,self.rng.random()*TAU,ink))
            self.shells.append(sparks)
        yy,xx = np.mgrid[:ROWS,:COLS]
        self.reflections = []
        for _,cx,cy,size,_ in SHOW:
            reflected = np.exp(-((xx-cx)/30)**2-((yy-105)/16)**2)
            reflected *= np.clip((yy-94)/12,0,1)
            reflected[self.tree_mask] = 0
            self.reflections.append(reflected.astype(np.float32))

    def put(self, x, y, char, color, solid=True):
        if 0 <= x < COLS and 0 <= y < ROWS:
            self.cells[y,x] = char
            self.colors[y,x] = color
            self.solid[y,x] = solid

    def landscape(self):
        rng = self.rng
        for y in range(93):
            for x in range(COLS):
                if rng.random() < .08+.52*(y/93)**2:
                    self.put(x, y, rng.choice("...,:"),
                             scaled((44, 72, 137), (.26+.67*y/93)*rng.uniform(.55,1)), False)
        for _ in range(142):
            self.stars.append((rng.randrange(COLS), rng.randrange(76), rng.random()*TAU))
        # Ridges of ice behind the village, with a brighter western slope.
        for level, peaks in enumerate(([71,59,67,53,70,65,57,66,62,53,66,58,70],
                                       [69,75,70,76,68,74,70,74,75,64,74,70,67])):
            for x in range(COLS):
                t = x*12/COLS
                i = int(t)
                h = round(peaks[i]+(t-i)*(peaks[i+1]-peaks[i])+rng.uniform(-.65,.65))
                for y in range(h,96):
                    frost = (y-h) < rng.uniform(1,5)
                    shade = (77, 114, 166) if frost else (31, 54, 99)
                    slope = "/" if peaks[i+1]<peaks[i] else "\\"
                    self.put(x, y, rng.choice(slope+"^v:") if frost else rng.choice(".,:;i"),
                             scaled(shade, rng.uniform(.55,1)-level*.13))
        for layer in range(2):
            for x in range(-2, COLS+5, 3+layer*2):
                base = rng.randrange(84,89)+layer*6
                height = rng.randrange(7,18)+layer*2
                for k in range(height):
                    half = int((k+1)*.29*(.66+.35*(k%4)/3))
                    for j in range(-half, half+1):
                        ch = "^" if k==0 else rng.choice("/iY\\v")
                        tone = (65, 116, 143) if layer==0 else (38, 83, 104)
                        if abs(j)==half and k%3==1:
                            tone = (125, 166, 191)
                        self.put(x+j, base-height+k, ch, scaled(tone,rng.uniform(.59,1.03)))
        for x in range(COLS):
            start = round(92+3*math.sin(x*.054))
            for y in range(start, ROWS):
                streak = math.sin(.23*x+2.4*y)+math.cos(.065*x-.87*y)
                strength = (.68+.14*streak)*rng.uniform(.63,1.23)
                strength *= .37+.63*min(1,(ROWS-y)/19)
                ch = rng.choice(".,:;-~_") if rng.random()<.68 else " "
                if y==start:
                    ch, strength = rng.choice("_~-=."), 1.05
                if ((x-MID)/52)**2+((y-106)/4.4)**2<1:
                    strength *= .33
                self.put(x,y,ch,scaled((108,166,218),strength))
        for x,y,w in [(3,91,6),(130,91,6),(17,95,10),(117,96,11)]:
            self.cottage(x,y,w)

        # Pools of lamplight on the snow below the windows.
        for cx,base in [(17,95),(117,96),(3,91),(130,91)]:
            self.glow(self.colors,cx,base-3,17,(255,128,42),.44)
            for y in range(base+1,ROWS):
                distance = y-base
                for x in range(max(0,cx-20),min(COLS,cx+21)):
                    reflection = math.exp(-((x-cx)/(5+distance*.32))**2-distance/9)
                    self.colors[y,x] += np.array((226,108,27))*reflection*rng.uniform(.44,1.2)
        for y in range(96,ROWS):
            for x in range(COLS):
                drift = math.sin(x*.078+.42*y)+.42*math.cos(x*.16-.8*y)
                illumination = math.exp(-((x-66)/48)**2-((y-112)/10)**2)
                self.colors[y,x] += np.array((115,110,76))*illumination
                if drift>.64 and self.cells[y,x] not in ("H","#","|"):
                    self.cells[y,x] = rng.choice("~-=+i")
                    self.colors[y,x] *= 1.33

    def cottage(self, cx, base, width):
        roof = base-width//2-2
        for y in range(roof,base+1):
            for x in range(-width+1,width):
                char, tone = self.rng.choice("=|-+"), (118,75,74)
                if 2<=abs(x)<=4 and roof+1<=y<base-1:
                    char, tone = ("#" if abs(x)==3 else "H"), (255,184,75)
                if abs(x)<=1 and y>roof+1:
                    char, tone = "|", (75,54,61)
                self.put(cx+x,y,char,tone)
        for k in range(width//2+2):
            for x in range(-2*k,2*k+1):
                edge = 2*k-abs(x)
                ch = "/" if x<0 else "\\"
                self.put(cx+x,roof-width//2-1+k, ch if edge<2 else self.rng.choice("~=+"),
                         (190,223,246) if edge<2 else (85,118,167))
        for dx in range(-width-1,width+2):
            self.put(cx+dx,roof,"=", (200,226,255))

    def tree(self):
        rng = self.rng
        self.tree_mask = np.zeros_like(self.solid)
        for y in range(95,109):
            for x in range(-4,5):
                self.put(MID+x,y,rng.choice("||#MW"),scaled((135,77,40),rng.uniform(.38,1)))

        # Project whorls of branches around the trunk, sorting back to front.
        # The tips lift slightly. Snow catches on the upper face of each spray.
        branches = []
        for tier in range(17):
            radius = 3.7+2.58*tier
            origin = 39+3.15*tier
            for j in range(13):
                angle = (j+tier*.41+rng.uniform(-.23,.23))*TAU/13
                span = radius*rng.uniform(.84,1.10)
                branches.append((math.sin(angle)*span,math.cos(angle)*span,
                                 origin+rng.uniform(-.9,.9),radius,rng.random()*TAU))
        for depth, reach, origin, radius, offset in sorted(branches):
            drop = 3.1+.15*radius+.095*depth
            length = max(10,round(abs(reach)*1.6))
            for k in range(length+1):
                u = k/length
                x = round(MID+reach*u+1.55*math.sin(u*5+offset)*u)
                y = origin+drop*(1-(1-u)**1.75)-1.25*u**5
                y += .64*math.sin(8*u+offset)+.25*math.sin(x*1.17)
                breadth = (1-u**3)*min(3.6,1.2+.08*radius)+.42
                for j in range(-round(breadth),round(breadth)+1):
                    xx, yy = x, round(y+j)
                    if abs(reach)<radius*.51:
                        xx += round(j*1.43)
                        yy = round(y+.5*abs(j))
                    if not (39<=yy<=105 and 0<=xx<COLS) or abs(xx-MID)>(yy-39)*.94+1:
                        continue
                    self.tree_mask[yy,xx] = True
                    ridge = .5+.5*math.sin(offset+xx*.69-yy*1.46)
                    light = (.37+.46*u+.16*ridge+.13*depth/radius)*rng.uniform(.74,1.16)
                    ch = rng.choice("vYwxX#W" + ("///" if reach<0 else "\\\\\\"))
                    hue = (30,161,92) if j<=0 else (13,101,70)
                    if j==-round(breadth) and u>.37 and ridge>.42 and rng.random()<.80:
                        hue = (143,200,197)
                        ch = rng.choice("~vY+*")
                    self.put(xx,yy,ch,scaled(hue,light))
        # A dark inner canopy closes gaps between boughs without filling the silhouette.
        for y in range(40,102):
            half = round((y-39)*.55)
            for dx in range(-half,half+1):
                x = MID+dx
                if not self.tree_mask[y,x]:
                    self.tree_mask[y,x] = True
                    self.put(x,y,rng.choice("Yvx%"),(12,72,54))
        occupied = set()
        for i,(y0,width) in enumerate([(46,5),(52,9),(58,13),(65,17),(72,23),
                                        (79,27),(86,33),(93,38)]):
            for dx in range(-width,width+1):
                u = dx/width
                y = round(y0+(1-u*u)*(2+i*.38)+(-1)**i*1.36*u)
                x = MID+dx
                if not self.tree_mask[y,x]:
                    continue
                self.put(x,y,rng.choice("~.:+"),(134,90,37))
                occupied.add((x,y))
                if (dx+width)%3==0:
                    bulb = (dx+width)//3
                    circuit = (bulb//2+i)%4
                    hue = [(255,174,47),(255,78,42),(255,203,87),(98,196,255)][(bulb+2*i)%4]
                    self.lights.append((x,y,circuit,hue))
        for y in range(45,101):
            for x in range(MID-45,MID+46):
                if not self.tree_mask[y,x] or rng.random()>.113:
                    continue
                if any((x+j,y+k) in occupied for j in range(-2,3) for k in range(-1,2)):
                    continue
                tone = rng.choice(PALETTE)
                if self.tree_mask[y,x-1] and self.tree_mask[y,x+1] and y>59:
                    self.put(x-1,y,"(",tint(tone,(255,244,189),.48))
                    self.put(x+1,y,")",scaled(tone,.56))
                self.put(x,y,"@",tone)
                occupied.add((x,y))
                self.glow(self.colors,x,y,3.1,tone,.18)
        # Cache the irradiance of each electrical circuit separately.
        self.circuits = np.zeros((4,ROWS,COLS,3),dtype=np.float32)
        self.halos = np.zeros((4,480,270,3),dtype=np.float32)
        for x,y,circuit,tone in self.lights:
            self.glow(self.circuits[circuit],x,y,5.6,tone,1.28)
            self.glow(self.circuits[circuit],x,y,10,tone,.22)
            # Store only the light scattered around a lit character, in screen proportions.
            cx, cy = (x+.5)*2, (y+.5)*480/ROWS
            left, top = int(cx)-13, int(cy)-13
            yy, xx = np.mgrid[top:top+27,left:left+27]
            distance = (xx+.5-cx)**2+(yy+.5-cy)**2
            light = .55*np.exp(-distance/6.4)+.19*np.exp(-distance/37)
            self.halos[circuit,top:top+27,left:left+27] += light[...,None]*np.array(tone)

    @staticmethod
    def blink(t, circuit):
        # Eight rounds per loop, with a dark interval and a short filament fade.
        wave = math.cos(TAU*(t*.8-circuit*.25))
        ramp = min(1.,max(0.,(wave+.34)/.53))
        return ramp*ramp*(3-2*ramp)

    def illuminate(self,cells,colors,t):
        levels = [self.blink(t,i) for i in range(4)]
        for level,field in zip(levels,self.circuits):
            if level:
                colors += level*field
        for x,y,circuit,hue in self.lights:
            level = levels[circuit]
            cells[y,x] = "@" if level>.78 else ("o" if level>.12 else ".")
            colors[y,x] = tint((48,52,39),tint(hue,(255,255,240),.91),level)
            if level>.55:
                for dx in (-1,1):
                    cells[y,x+dx] = "+"
                    colors[y,x+dx] = tint(hue,(255,249,186),level*.46)
                if level>.91:
                    for dy in (-1,1):
                        if cells[y+dy,x] not in ("@", "(", ")"):
                            cells[y+dy,x] = "*"
                            colors[y+dy,x] = tint(hue,(255,242,178),.30)

    def presents(self):
        for cx, y, w, h, paper, ribbon in [
            (44,108,13,6,(199,35,68),(255,214,106)), (89,108,11,7,(62,109,217),(253,198,63)),
            (55,111,10,5,(211,145,39),(255,245,164)), (77,111,15,6,(216,37,67),(254,183,60)),
            (34,110,7,4,(47,160,140),(224,235,255)), (98,110,8,4,(150,71,190),(255,186,219))]:
            for k in range(h):
                for j in range(w):
                    ch = "=" if k==0 or k==h-1 else self.rng.choice("X#%")
                    tone = scaled(paper, .72 if j>w*.7 else 1)
                    if j==w//2 or k==1:
                        ch, tone = ("|" if j==w//2 else "="), ribbon
                    self.put(cx+j-w//2,y-h+k,ch,tone)
            for j,ch in enumerate("()x()"):
                self.put(cx+j-2,y-h-1,ch,ribbon)

    @staticmethod
    def glow(colors, x, y, radius, tone, power):
        # Only the ink of the characters receives light.
        left, right = max(0,int(x-radius)), min(COLS,int(x+radius+1))
        top, bottom = max(0,int(y-radius*.6)), min(ROWS,int(y+radius*.6+1))
        yy, xx = np.ogrid[top:bottom,left:right]
        weights = np.maximum(0,1-((xx-x)**2+((yy-y)*CELL_Y/CELL_X)**2)/radius**2)**3
        colors[top:bottom,left:right] += weights[...,None]*np.asarray(tone)*power

    def topper(self, cells, colors, phase):
        glow = .5+.5*math.sin(phase*3+.75)
        self.glow(colors,MID,35,17,(255,150,34),.42+.3*glow)
        for dx,dy,symbol,length in [(0,-1,"|",9),(1,0,"-",15),(-1,0,"-",15),
                                    (-1,-1,"\\",6),(1,-1,"/",6),(-1,1,"/",6),(1,1,"\\",6)]:
            for j in range(3,length+1):
                power = (1-j/(length+1))*(.5+.53*glow)
                x, y = MID+dx*j, 35+dy*j
                if power>.09 and not self.solid[y,x]:
                    cells[y,x] = symbol if power>.22 else "."
                    colors[y,x] = scaled((255,188,66),power)
        pattern = ("       ^       ",
                   "      /#\\      ",
                   "     /%@%\\     ",
                   "<====@@@@@====>",
                   "  'x#@@@@@#x'  ",
                   "    /@@#@@\\    ",
                   "   /%x' 'x%\\   ",
                   "  /'       '\\  ")
        for i, line in enumerate(pattern):
            for j, char in enumerate(line):
                if char!=" ":
                    cells[i+32,MID+j-7] = char
                    colors[i+32,MID+j-7] = (255,244,174+70*glow) if char=="@" else (255,177+50*glow,43+48*glow)

    def sky_show(self, t, colors):
        particles = []
        for i,(time0, cx, cy, size, tone) in enumerate(SHOW):
            age = (t-time0+1.2)%DURATION-1.2
            if age>2.5:
                continue
            if age<0:
                for j in range(13):
                    u = -(age-j*.014)/1.2
                    if u>1:
                        break
                    x = cx+(-1)**i*12*u+math.sin(u*6)
                    y = cy+(87-cy)*u**1.6
                    if self.solid[round(y),round(x)]:
                        continue
                    particles.append((x,y,"*" if not j else ":",scaled((255,202,116),1-j/13)))
                continue
            flash = .68*math.exp(-age*1.55)+.32*math.exp(-age*8)
            self.glow(colors,cx,cy,size*1.65,tone,.82*flash)
            colors += self.reflections[i][...,None]*np.asarray(tone)*flash*.68
            if age<.26:
                particles.append((cx,cy,"@",(255,254,218)))
            for vx,vy,life,offset,color in self.shells[i]:
                if age>life:
                    continue
                head = (1-(age/life)**3)**.8
                spark = (.9+.1*math.sin(15*age+offset))*head
                willow = i%3==0
                # Exponential drag slows the spark while gravity bends its trail.
                for j in range(9,-1,-1):
                    u = age-j*(.02+.029*age)* (1.37 if willow else 1)
                    if u<0:
                        continue
                    spread = 1-math.exp(-1.67*u)
                    x = cx+vx*spread+1.07*u*u+.38*u*math.sin(offset+u*4)
                    y = cy+vy*spread+(3.76 if willow else 2.35)*u*u
                    if not (0<=x<COLS-1 and 0<=y<ROWS-1) or self.solid[round(y),round(x)]:
                        continue
                    if j==0:
                        mark = "*" if spark>.67 else "+"
                        ink = tint(color,(255,246,220),.49 if spark>.83 else .16)
                    else:
                        mark = "." if j>5 else (":" if j>2 else "+")
                        ink = tint(color,(247,158,54),min(.74,j*age*.07)) if willow else color
                    particles.append((x,y,mark,scaled(ink,1.23*spark*(1-j/10)**.93)))
        return particles

    def compose(self, t):
        t %= DURATION
        phase = t*TAU/10
        cells, colors = (a.copy() for a in self.base)
        for x,y,a in self.stars:
            if not self.solid[y,x]:
                flash = (.5+.5*math.sin(phase*2+a))**5
                cells[y,x] = "+" if flash>.91 else "."
                colors[y,x] = scaled((171,201,255),.37+.58*flash)
        behind = self.sky_show(t,colors) if self.fireworks else []
        self.illuminate(cells,colors,t)
        self.topper(cells,colors,phase)
        foreground = []
        if self.snow:
            for depth,x0,y0,a,b in self.flakes:
                # Integer travel distances keep the same snowfall across the loop seam.
                progress = y0+(2+depth*2+int(b*2))*t/DURATION
                y = (progress*132+1.3*math.sin(phase*2+a)+.55*math.sin(phase*5+a))%132-2
                gust = 4.2*math.sin(phase*2-y*.034)+2.1*math.sin(phase*3-y*.043)
                x = (x0+(1.8+depth)*math.sin(phase+a)+1.42*math.sin(phase*3+a)
                     +(depth+1)*.65*gust+1.4*math.cos(a+phase*4)+6*math.sin(TAU*t/DURATION+a))%COLS
                if not (0<=y<ROWS-.5 and x<COLS-.5):
                    continue
                if depth==0 and self.solid[round(y),round(x)]:
                    continue
                mark = "." if depth==0 else ("+" if b>.28 else ".")
                if depth==2:
                    mark = "*" if b>.18 else "o"
                strength = (.67+.16*depth+.11*b)*(.95+.05*math.sin(a+4*phase))
                foreground.append((x,y,mark,scaled((223,244,255),strength)))
        return cells, np.clip(colors,0,255).astype(np.uint8), behind, foreground

    def text_frame(self,t):
        cells, _, behind, front = self.compose(t)
        for x,y,mark,_ in behind:
            if 0<=round(y)<ROWS and 0<=round(x)<COLS and not self.solid[round(y),round(x)]:
                cells[round(y),round(x)] = mark
        self.topper(cells,np.zeros_like(self.colors),t*TAU/10)
        for x,y,mark,_ in front:
            cells[round(y),round(x)] = mark
        return "\n".join("".join(row) for row in cells)+"\n"

    @lru_cache(maxsize=24576)
    def glyph(self, char, color):
        return self.font.render(char, True, color)

    @lru_cache(maxsize=512)
    def flake(self,char,color):
        glyph = self.flake_fonts[char].render(char,True,color)
        return glyph.subsurface(glyph.get_bounding_rect())

    def paint_particles(self, particles, snow=False):
        blits = []
        for x,y,char,color in particles:
            ink = tuple(min(255,(v+6)//12*12) for v in color)
            px,py = round(x*self.cell_x),round(y*self.cell_y)
            if snow:
                glyph = self.flake(char,ink)
                pos = glyph.get_rect(center=(px+self.cell_x//2,py+self.cell_y//2))
                blits.append((glyph,pos))
            else:
                blits.append((self.glyph(char,ink),(px,py)))
        self.surface.blits(blits,doreturn=False)

    def bloom(self,t):
        # Light scattering comes entirely from the rendered ASCII glyphs.
        ink = pygame.transform.smoothscale(self.surface,(270,480))
        ink.fill((26,27,33),special_flags=pygame.BLEND_RGB_SUB)
        combined = pygame.Surface(ink.get_size())
        for size, strength in [((135,240),.91),((36,64),1.29)]:
            blur = pygame.transform.smoothscale(ink,size)
            if strength>1:
                extra = blur.copy()
                extra.fill((int(255*(strength-1)),)*3,special_flags=pygame.BLEND_RGB_MULT)
                blur.blit(extra,(0,0),special_flags=pygame.BLEND_RGB_ADD)
            else:
                blur.fill((int(255*strength),)*3,special_flags=pygame.BLEND_RGB_MULT)
            combined.blit(pygame.transform.smoothscale(blur,ink.get_size()),(0,0),
                          special_flags=pygame.BLEND_RGB_ADD)
        halo = np.zeros_like(self.halos[0])
        for circuit, field in enumerate(self.halos):
            level = self.blink(t,circuit)
            if level:
                halo += field*level
        scatter = pygame.image.frombuffer(np.clip(halo,0,255).astype(np.uint8).tobytes(),ink.get_size(),"RGB")
        combined.blit(scatter,(0,0),special_flags=pygame.BLEND_RGB_ADD)
        self.surface.blit(pygame.transform.smoothscale(combined,self.surface.get_size()),(0,0),
                          special_flags=pygame.BLEND_RGB_ADD)

    def frame(self,t,*,ui=False,paused=False,speed=1.0):
        cells, colors, behind, front = self.compose(t)
        self.surface.fill(BACKGROUND)
        self.paint_particles(behind)
        rows,cols = np.nonzero(cells!=" ")
        shades = np.minimum(255,np.rint(colors[rows,cols].astype(float)/10)*10).astype(np.uint8)
        self.surface.blits(
            [(self.glyph(char,tuple(shade)),(x*self.cell_x,y*self.cell_y))
             for x,y,char,shade in zip(cols.tolist(),rows.tolist(),cells[rows,cols].tolist(),shades.tolist())],
            doreturn=False)
        self.paint_particles(front,snow=True)
        self.bloom(t)
        if ui and self.panel:
            status = "PAUSADO" if paused else f"{speed:.2f}x"
            message = f"{status}   ESPACO pausa   +/- velocidade   N neve   F fogos   S captura   R reinicia   H painel   ESC fecha"
            label = self.font.render(message,True,(227,232,255),BACKGROUND)
            self.surface.blit(label,((WIDTH-label.get_width())//2,HEIGHT-41))
        return self.surface


def present(window,image):
    w,h = window.get_size()
    k = min(w/WIDTH,h/HEIGHT)
    size = max(1,round(WIDTH*k)),max(1,round(HEIGHT*k))
    window.fill(BACKGROUND)
    window.blit(pygame.transform.smoothscale(image,size),((w-size[0])//2,(h-size[1])//2))
    pygame.display.flip()


def live(args):
    pygame.display.init()
    display = pygame.display.Info()
    k = min(display.current_w*.9/WIDTH,display.current_h*.86/HEIGHT,1)
    window = pygame.display.set_mode((max(270,round(WIDTH*k)),max(480,round(HEIGHT*k))),pygame.RESIZABLE)
    pygame.display.set_caption("Noite de Natal | ASCII   -   H controles")
    scene,clock = AsciiScene(),pygame.time.Clock()
    t,speed,paused,count = 0.,1.,False,0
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
            elif key in (pygame.K_EQUALS,pygame.K_PLUS,pygame.K_KP_PLUS):
                speed = min(4,speed*1.25)
            elif key in (pygame.K_MINUS,pygame.K_KP_MINUS):
                speed = max(.25,speed/1.25)
            elif key==pygame.K_n:
                scene.snow = not scene.snow
            elif key==pygame.K_f:
                scene.fireworks = not scene.fireworks
            elif key==pygame.K_h:
                scene.panel = not scene.panel
            elif key==pygame.K_r:
                t,speed,paused = 0.,1.,False
            elif key==pygame.K_s:
                folder = ROOT/"capturas"
                folder.mkdir(exist_ok=True)
                target = folder/f"natal_{time.time_ns()}.png"
                pygame.image.save(scene.frame(t),str(target))
                print(target)
        if not paused:
            t = (t+dt*speed)%DURATION
        present(window,scene.frame(t,ui=True,paused=paused,speed=speed))
        count += 1
        if args.frames and count>=args.frames:
            fps = count/(time.perf_counter()-started)
            print(f"{count} frames, {fps:.1f} fps, driver {pygame.display.get_driver()}")
            pygame.quit()
            return


def export(args):
    scene = AsciiScene(scale=2)
    target = args.export
    ext = target.suffix.lower()
    if ext==".png":
        pygame.image.save(scene.frame(args.time),str(target))
        return
    if ext==".txt":
        target.write_text(scene.text_frame(args.time),encoding="ascii")
        return
    if ext!=".mp4":
        raise SystemExit("Escolha uma extensão .png, .txt ou .mp4.")
    try:
        import imageio_ffmpeg
    except ImportError:
        raise SystemExit("Para exportar MP4, instale imageio-ffmpeg.") from None
    writer = imageio_ffmpeg.write_frames(str(target),scene.surface.get_size(),fps=args.fps,codec="libx264",
        quality=None,macro_block_size=1,output_params=["-movflags","+faststart","-preset","veryfast","-crf","16","-threads","6"])
    writer.send(None)
    try:
        for i in range(DURATION*args.fps):
            if i%90==0:
                print(f'{i}/{DURATION*args.fps}',flush=True)
            frame = scene.frame(args.time+i/args.fps)
            writer.send(pygame.image.tobytes(frame,"RGB"))
    finally:
        writer.close()
    print(f"Salvo: {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export",type=Path)
    parser.add_argument("--time",type=float,default=0.)
    parser.add_argument("--fps",type=int,default=30)
    parser.add_argument("--frames",type=int,default=0)
    args = parser.parse_args()
    if not 1<=args.fps<=60 or args.frames<0:
        parser.error("Escolha 1 a 60 fps e um total de quadros não negativo.")
    (export if args.export else live)(args)


if __name__=="__main__":
    main()
