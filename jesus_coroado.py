"""Animação procedural original: vestes ao vento, coroa dourada e névoa."""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

DESIGN_W, DESIGN_H = 720, 1280
DURATION = 8
TAU = math.tau


def smooth(a, b, x):
    u = np.clip((x-a)/(b-a), 0, 1)
    return u*u*(3-2*u)


def gauss(v):
    return np.exp(-np.square(v))


def curve(y, levels, values):
    slopes = np.gradient(values, levels)
    n = np.clip(np.searchsorted(levels, y, side="right")-1, 0, len(levels)-2)
    dt = levels[n+1]-levels[n]
    f = np.clip((y-levels[n])/dt, 0, 1)
    return ((2*f**3-3*f*f+1)*values[n]+(f**3-2*f*f+f)*slopes[n]*dt
            +(-2*f**3+3*f*f)*values[n+1]+(f**3-f*f)*slopes[n+1]*dt)


def composite(canvas, shade, mask):
    canvas += (shade-canvas)*np.clip(mask,0,1)[...,None]


def rgb(rgb_value):
    return np.asarray(rgb_value,dtype=np.float32)


class Scene:
    def __init__(self,width=576,*,height=None,paint_crown=True,gust_strength=0.):
        self.width = width
        self.height = width*16//9 if height is None else height
        self.scale = width/DESIGN_W
        self.scale_y = self.height/DESIGN_H
        self.gust_strength = gust_strength
        self.rng = np.random.default_rng(943)
        self.x,self.y = np.meshgrid((np.arange(width,dtype=np.float32)+.5)/self.scale,
                                   (np.arange(self.height,dtype=np.float32)+.5)/self.scale_y)
        self.grain = self.rng.normal(0,1,self.x.shape).astype(np.float32)
        self.mist = self.make_noise(self.width,self.height)
        self.ground = self.build_ground()
        self.wall = self.build_wall()
        self.particles = self.rng.random((66,6))
        self.subject_slice = (slice(int(442*self.scale_y),int(1050*self.scale_y)),
                              slice(int(110*self.scale),int(623*self.scale)))
        self.sx, self.sy = self.x[self.subject_slice], self.y[self.subject_slice]
        self.fabric_grain = self.grain[self.subject_slice]
        self.crown = self.make_crown() if paint_crown else None

    def make_noise(self,width,height):
        field = np.zeros((height,width),dtype=np.float32)
        for w,h,weight in [(5,8,.46),(12,18,.26),(26,44,.16),(59,83,.085),(103,158,.035)]:
            raw = self.rng.integers(0,256,(h,w),dtype=np.uint8)
            layer = Image.fromarray(raw).resize((width,height),Image.Resampling.BICUBIC)
            field += (np.asarray(layer,dtype=np.float32)/255-.5)*weight
        return field

    def build_wall(self):
        x,y = self.x,self.y
        wall = np.zeros((*x.shape,3),np.float32)
        wall[:] = rgb((4.2,5.2,7.8))
        # A distant ruined apse and side piers, lit just enough to read in the fog.
        rx = np.abs(x-360)
        vault = np.hypot(rx,(y-702)*.68)
        for rad,tint in ((147,6.),(163,9.),(205,7.5),(228,6.)):
            ring = gauss((vault-rad)/3.8)*smooth(756,650,y)
            wall += ring[...,None]*rgb((1.08,1.03,.94))*tint
        for pos in (109,150,570,615):
            pier = gauss((x-pos)/13)*smooth(351,515,y)*smooth(1035,905,y)
            lip = gauss((x-pos+7)/2.4)
            wall += (pier*6.5+pier*lip*3.4)[...,None]*rgb((1.12,1.04,.93))
        mortar = gauss(np.sin(y*.059+self.mist*2.8)*5.2)
        plate = gauss((x-360)/268)*gauss((y-714)/390)
        wall += (plate*(4.0+10*self.mist-mortar*1.2))[...,None]*rgb((1.04,.99,1.0))
        return wall

    def build_ground(self):
        x,y = self.x,self.y
        distance = np.maximum(y-878,15)
        u = (x-360)*178/distance
        v = 38500/distance
        bands = np.floor(v/29)
        s1 = np.abs(np.sin(v*np.pi/29+self.mist*.28))
        s2 = np.abs(np.sin((u+np.mod(bands,2)*40)*np.pi/80+self.mist*.22))
        seams = np.clip(gauss(s1*6)+gauss(s2*8)*.63,0,1)
        pit = .5+.5*np.sin(u*.12+np.sin(v*.22))*np.cos(v*.13)
        light = gauss((x-374)/173)*gauss((y-1012)/106)
        floor = (2.9+light*(29+9*self.mist+7*pit))*(1-.43*seams)
        floor *= smooth(931,1006,y)*smooth(1256,1110,y)
        grain = np.clip(self.grain*.8+1,0,3)*light
        base = (floor+grain)[...,None]*rgb((1.55,1.16,.77))
        return base

    def backdrop(self,p):
        x,y = self.x,self.y
        x0,y0 = 360,443
        halo = gauss((x-x0)/123)*gauss((y-y0)/137)
        chest = gauss((x-367)/165)*gauss((y-691)/307)
        shimmer = .93+.064*math.cos(2*p)+.045*math.sin(3*p)
        canvas = self.wall+self.ground
        canvas += (halo*21*shimmer+chest*7.7)[...,None]*rgb((1.45,.94,.47))
        n = np.roll(self.mist,(int(13*math.sin(p)),int(17*math.cos(p))),axis=(0,1))
        thin = np.roll(self.mist,(int(-12*math.sin(2*p)),int(23*math.sin(p))),axis=(0,1))
        mist = np.maximum(0,.26+1.46*n+.45*thin)**1.5
        fog = (mist*(gauss((y-(923+28*np.sin(x*.009+p)))/93)*61
                     +gauss((y-706)/230)*17)*gauss((x-365)/240))
        canvas += fog[...,None]*rgb((1.22,.99,.77))
        bx,by = x-x0,y-y0
        angle = np.arctan2(by,bx)
        radius = np.hypot(bx,by)
        rays = np.maximum(0,np.sin(angle*9+.2*math.sin(p)))**43
        rays *= gauss(radius/172)*(1-gauss(radius/17))
        canvas += rays[...,None]*rgb((9.8,6.0,2.8))*shimmer
        # Contact shadow on the illuminated flagstones.
        shadow = gauss((x-358)/127)*gauss((y-1004)/16)
        canvas *= (1-shadow*.61)[...,None]
        vignette = 1-.63*np.minimum(1,((x-360)/525)**2+((y-715)/830)**2)
        canvas *= vignette[...,None]
        return canvas

    def fabric(self,canvas,p,levels,left,right,*,seed,wind=0.8,tone=(242,245,252),
               folds=8,trim=0.,bottom=None,sleeve=False):
        x,y = self.sx,self.sy
        levels,left,right = (np.asarray(v,dtype=np.float32) for v in (levels,left,right))
        depth = smooth(levels[0]+6,levels[-1],y)
        grip = smooth(levels[0],levels[0]+105,y)
        billow = wind*grip*(depth*.68+.32)*(
            19*np.sin(p-.009*(y-levels[0])+seed)+8*np.sin(2*p-y*.026+seed*.6))
        warp_y = y+wind*depth*(5.2*np.sin(2*p+x*.024+seed)+2.8*np.sin(p+x*.075))
        gust = self.gust_strength*wind*grip*depth
        if sleeve:
            # The cuff catches at the wrist while the fabric above it balloons.
            gust = gust*(1-.93*smooth(.78,1.,depth))
        wave = 2*p-.012*(y-levels[0])+.35*seed
        billow += gust*(29*np.sin(wave)+11*np.sin(p-.008*y+seed))
        warp_y += gust*(8*np.sin(wave+x*.023)+4*np.sin(3*p+x*.032))
        lo = curve(warp_y,levels,left)+billow
        hi = curve(warp_y,levels,right)+billow
        spread = gust*(6+5*np.cos(wave))
        lo -= spread
        hi += spread
        if bottom is not None:
            warp_y += bottom*np.square(depth)*np.sin(x*.047+seed+.22*np.sin(p))
        span = np.maximum(hi-lo,1)
        u = (x-lo)/span
        v = np.clip((warp_y-levels[0])/(levels[-1]-levels[0]),0,1)
        sdf = np.minimum.reduce((x-lo,hi-x,warp_y-levels[0],levels[-1]-warp_y))
        mask = smooth(-1.35,1.25,sdf)
        if not mask.any():
            return
        uu = np.clip(u,-.1,1.1)
        irregular = uu+.035*np.sin(uu*18+v*7+seed)+.028*np.sin(uu*29-v*9+seed)
        phase = (irregular*folds+.29*np.sin(v*6.4+seed+uu*4)
                 +.22*v*np.sin(uu*6+seed+v*10-p)
                 +.13*wind*grip*np.sin(p*2-v*10+uu*15)
                 +.18*gust*np.sin(wave+uu*5))*TAU
        # Normals from a folded height field; narrow valleys and diffuse highlights.
        slope = np.cos(phase)
        variations = .57+.43*(.5+.5*np.sin(uu*15+v*9+seed))
        broad = .74-.154*slope*variations
        valley = .119*np.maximum(0,np.sin(phase-.19))**6*variations
        satin = .064*np.maximum(0,-np.sin(phase+.46))**7
        fine = .012*np.sin(phase*2.06+v*19)+.011*np.sin(phase*3.03-v*43)
        weave = .006*np.sin(x*1.87+y*1.12)*np.cos(y*2.14)
        light = broad-valley+satin+fine+weave
        glow = gauss((y-566)/279)*.119+gauss((y-983)/88)*.14
        rim = (gauss((u-.018)/.030)*.63 + gauss((u-.982)/.033)*.57)*(.78+.22*np.cos(phase*.3))
        edges = smooth(0.,.15,u)*smooth(1.,.85,u)
        shade = (light+glow+.041*edges)[...,None]*rgb(tone) + rim[...,None]*rgb((115,104,84))
        shade += (shade*.011*self.fabric_grain[...,None])
        if trim:
            hem_edge = np.minimum(np.abs(u-.052),np.abs(u-.948))
            stitch = .64+.26*np.sin(x*.72+y*.62)+.1*np.cos(phase)
            border = gauss(hem_edge/.014)*smooth(6,37,sdf)
            shade += (border*trim*stitch)[...,None]*rgb((40,34,24))
        composite(canvas,shade,mask)

    def robed_figure(self,canvas,p):
        cloth = canvas[self.subject_slice]
        x,y = self.sx,self.sy
        # The underskirt carries the figure's weight and sits on the stone.
        self.fabric(cloth,p,[537,554,580,673,751,851,943,998,1011],
                    [339,321,295,297,306,287,269,242,280],[383,401,427,426,427,447,453,478,453],
                    seed=.38,wind=.40,tone=(219,223,231),folds=8.5,trim=.24,bottom=4)

        # Fingers below each sleeve are shadowed against the back light.
        for hx,hy,sign in ((267,753,-1),(475,751,1)):
            yy = y-hy
            xx = x-hx-sign*.18*yy
            palm = gauss(xx/7.7)*gauss(yy/17.8)
            finger = .89+.11*np.cos(xx*1.08+yy*.25)
            hand = rgb((149,95,62))+rgb((92,82,62))*(gauss((xx-3*sign)/4.2)*finger)[...,None]
            composite(cloth,hand,smooth(.19,.42,palm))

        # Sleeves open independently; the shoulder points stay pinned.
        self.fabric(cloth,p,[549,570,620,669,713,742,750],
                    [329,301,281,264,248,252,265],[346,341,327,320,307,282,275],
                    seed=1.04,wind=.63,tone=(227,232,240),folds=4.7,trim=.47,sleeve=True)
        self.fabric(cloth,p,[547,571,615,671,711,743,752],
                    [386,391,396,408,430,451,466],[397,422,439,463,482,485,474],
                    seed=5.36,wind=.51,tone=(230,232,238),folds=4.8,trim=.49,sleeve=True)
        # A broad hanging mantle billows to the right but remains fixed at the collar.
        self.fabric(cloth,p,[552,581,650,731,819,895,972,999],
                    [379,382,389,389,390,401,425,435],[396,419,439,452,472,494,489,466],
                    seed=2.08,wind=1.62,tone=(237,242,250),folds=4.5,trim=.58,bottom=7)
        # A diagonal outer drape passes over the back, with its loose end in the wind.
        self.fabric(cloth,p,[552,576,615,659,718,785,835,882,914],
                    [380,367,346,327,291,265,238,231,249],[396,400,392,379,354,333,304,270,249],
                    seed=1.8,wind=1.35,tone=(249,251,255),folds=4.1,trim=.58,bottom=5)
        # The lower fold crosses the standing leg and pools at the hem.
        self.fabric(cloth,p,[744,779,849,915,979,1005],
                    [417,388,346,313,276,263],[417,421,410,378,359,319],
                    seed=3.46,wind=.68,tone=(231,236,243),folds=4.2,trim=.30,bottom=3)
        self.hair(cloth,p)

    def hair(self,canvas,p):
        x,y = self.sx,self.sy
        yy = (y-467)/116
        u = x-360-2.4*np.sin(p)*smooth(508,579,y)
        dist = np.sqrt((u/(33+4*gauss((y-536)/30)))**2+((y-511)/52)**2)
        base = 1-dist+.095*np.sin(u*.31+y*.12+np.sin(y*.15))+.037*np.sin(u*.65-y*.21)
        hair = smooth(-.03,.028,base)*smooth(460,468,y)
        rim = gauss((dist-.97)/.10)
        waves = u+.021*(y-490)**2*np.sign(u)*.23 + 2.9*np.sin(y*.126+u*.078)+1.7*np.sin(y*.21+u*.15)
        strands = (.5+.5*np.sin(waves*.67+yy*11))**2.2
        strand_fine = (.5+.5*np.sin(waves*2.1+yy*28))**4
        w = (.24+strand_fine*.12+strands*.16+rim*.87)*(.91+.17*gauss((y-521)/42))
        color = rgb((32,25,19))+w[...,None]*rgb((153,119,80))
        color += (gauss((y-479)/15)*.34)[...,None]*rgb((87,64,31))
        composite(canvas,color,hair)

    def figure_bloom(self,canvas,p):
        y = self.y
        lum = canvas@rgb((.2126,.7152,.0722))
        exposed = np.clip((lum-69)*1.5,0,255)*smooth(1042,1005,y)
        emission = Image.fromarray(exposed.astype(np.uint8))
        tight = np.asarray(emission.filter(ImageFilter.GaussianBlur(4*self.scale)),dtype=np.float32)
        aura = np.asarray(emission.filter(ImageFilter.GaussianBlur(26*self.scale)),dtype=np.float32)
        flare = (.92+.075*math.sin(p*2+.3))*(tight*.10+aura*.197)
        canvas += flare[...,None]*rgb((1.11,1.07,1.00))

    def make_crown(self):
        # A small high-res drawing of the original crown: curled prongs, jewels, and double band.
        sx,sy = 308,407
        span_x,span_y = 106,77
        sub = 4
        img = Image.new("RGBA",(span_x*sub,span_y*sub))
        d = ImageDraw.Draw(img)

        def xy(x,y):
            return (round((x-sx)*sub),round((y-sy)*sub))

        def poly(points,fill):
            d.polygon([xy(*q) for q in points],fill=fill)

        def line(points,fill,w=1.):
            d.line([xy(*q) for q in points],fill=fill,width=max(1,round(w*sub)),joint="curve")

        def jewel(x,y,rx,ry,fill):
            d.ellipse([xy(x-rx,y-ry),xy(x+rx,y+ry)],fill=fill)

        gold_dark = (113,67,25,255)
        gold_mid = (183,109,39,255)
        gold = (235,165,68,255)
        fine = (255,219,136,255)
        prongs = [(330,443),(342,433),(358,420),(374,431),(390,439)]
        for i,(px,py) in enumerate(prongs):
            inner = 360+(px-358)*.81
            left = [(inner-7,460),(px-5,451),(px-5,py+7),(px,py),(px+4,py+8),
                    (px+5,450),(inner+7,460)]
            poly(left,gold_dark)
            line(left,gold,1.32)
            line([(inner-2,459),(px-1,447),(px,py+3)],fine,.9)
            jewel(px,py,2.1 if i==2 else 1.6,2.6,(255,218,130,255))
            jewel(px-.35,py-.7,.75,1,(255,248,202,255))
        for j in range(4):
            x1,y1 = prongs[j]
            x2,y2 = prongs[j+1]
            a = (x1+x2)/2
            line([(x1,448),(a-2,452),(a,447),(a+2,445),(a+5,450),(x2,446)],gold,1.5)
            jewel(a,449,1.38,1.52,fine)
        upper = [(331,455),(341,455),(349,453),(359,453),(369,453),(379,454),(387,454)]
        lower = [(385,468),(376,468),(367,467),(358,467),(349,468),(341,469),(333,470)]
        poly(upper+lower,gold_dark)
        for k in range(12):
            f = k/11
            col = tuple(int(v) for v in (153+72*gauss((f-.28)/.24),
                                        82+78*gauss((f-.27)/.31),28+37*gauss((f-.24)/.28),255))
            line([(331+f*2,456+k),(348,454+k),(363,453+k),(385,455+k)],col,1.2)
        line(upper,fine,1.45)
        line(lower,gold,1.55)
        line([(334,469),(349,467),(366,466),(383,467)],fine,.66)
        for px,py in ((337,462),(347,460.8),(359,459.7),(372,460),(382,461)):
            jewel(px,py,2.05,2.1,(99,55,22,255))
            jewel(px-.28,py-.28,1.45,1.5,(250,188,77,255))
            jewel(px-.7,py-.85,.66,.65,(255,244,190,255))
        size = round(span_x*self.scale),round(span_y*self.scale_y)
        arr = np.asarray(img.resize(size,Image.Resampling.LANCZOS),dtype=np.float32)
        return (slice(round(sy*self.scale_y),round(sy*self.scale_y)+size[1]),
                slice(round(sx*self.scale),round(sx*self.scale)+size[0])),arr

    def crown_light(self,canvas,p):
        if self.crown is not None:
            sl,art = self.crown
            gain = .97+.10*math.sin(p*2+.3)
            composite(canvas[sl],art[...,:3]*gain,art[...,3]/255)
        c = self.x-358.3
        y = self.y-420.6
        pulse = .39+.62*max(0,math.cos(p-.52))**13+.37*max(0,math.cos(p-3.45))**24
        core = gauss(c/3.5)*gauss(y/3.4)*112
        halo = gauss(c/22)*gauss(y/24)*27+gauss(c/59)*gauss(y/67)*13
        vertical = gauss(c/(.92+1.14*gauss(y/20)))*gauss(y/(26+37*pulse))*54
        horizontal = gauss(y/(.91+1.05*gauss(c/20)))*gauss(c/(20+28*pulse))*45
        diag = gauss((c-y)*.71/1.4)*gauss((c+y)*.71/25)
        diag += gauss((c+y)*.71/1.4)*gauss((c-y)*.71/25)
        canvas += (pulse*(core+halo+vertical+horizontal+diag*10))[...,None]*rgb((1.58,1.19,.59))
        for cx,cy,off in ((330,442,1.7),(390,439,3.4),(373,431.5,4.6)):
            q = max(0,math.cos(2*p+off))**16
            if q>.015:
                dx,dy = self.x-cx,self.y-cy
                v = gauss(dx/1.3)*gauss(dy/10)+gauss(dy/1.4)*gauss(dx/13)
                canvas += (v*q*81)[...,None]*rgb((1.4,1.,.56))

    def finish(self,canvas,p):
        x,y = self.x,self.y
        noise = np.roll(self.mist,(int(13*math.sin(p+.8)),int(22*math.cos(p+.3))),axis=(0,1))
        hz = (1002+15*np.sin(x*.014+p)+16*np.cos(x*.007-2*p))
        front = np.maximum(0,(noise+.20)*36)*gauss((y-hz)/45)*gauss((x-337)/209)
        canvas += front[...,None]*rgb((1.4,1.12,.81))
        # Compress the brightest fabric values to keep texture inside the white.
        lum = canvas@rgb((.2126,.7152,.0722))
        rolloff = 195 + 60*(1-np.exp(-np.maximum(lum-195,0)/60))
        canvas *= np.where(lum>195,rolloff/np.maximum(lum,1),1)[...,None]
        img = Image.fromarray(np.clip(canvas+self.grain[...,None]*.83,0,255).astype(np.uint8))
        draw = ImageDraw.Draw(img,"RGBA")
        for a,b,c,d,e,f in self.particles:
            life = (a+b*.37+p/TAU*(1+int(c*2)))%1
            xx = 360+(b-.5)*(264+125*life)+math.sin(p*2+e*TAU)*15
            yy = 994-d*508-life*(41+e*76)
            alpha = int((.27+.58*c)*math.sin(math.pi*life)**1.7*153)
            xx,yy = xx*self.scale,yy*self.scale
            rad = (.43+f*.93)*self.scale
            draw.ellipse((xx-rad,yy-rad,xx+rad,yy+rad),fill=(230,170,93,alpha))
        return img

    def frame(self,t):
        p = (t%DURATION)*TAU/DURATION
        canvas = self.backdrop(p)
        self.robed_figure(canvas,p)
        self.figure_bloom(canvas,p)
        self.crown_light(canvas,p)
        return self.finish(canvas,p)


def export(target,width=576,fps=30,offset=0):
    scene = Scene(width)
    if target.suffix.lower()==".png":
        scene.frame(offset).save(target)
        return
    if target.suffix.lower()!=".mp4":
        raise ValueError("Use uma extensão .png ou .mp4.")
    import imageio_ffmpeg

    video = imageio_ffmpeg.write_frames(str(target),(scene.width,scene.height),fps=fps,
        codec="libx264",quality=8,macro_block_size=1,
        output_params=["-vf","scale=720:1280:flags=lanczos","-movflags","+faststart","-preset","fast"])
    video.send(None)
    try:
        for i in range(DURATION*fps):
            video.send(scene.frame(offset+i/fps).tobytes())
            if i%fps==0:
                print(f"Quadro {i}/{DURATION*fps}",flush=True)
    finally:
        video.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export",type=Path,default=Path("jesus_coroado.mp4"))
    parser.add_argument("--width",type=int,default=576,help="Largura interna, múltiplo de 18.")
    parser.add_argument("--fps",type=int,default=30)
    parser.add_argument("--time",type=float,default=0.)
    args = parser.parse_args()
    if args.width<180 or args.width%18 or not 1<=args.fps<=60:
        parser.error("Use largura interna múltipla de 18 e de 1 a 60 fps.")
    export(args.export,args.width,args.fps,args.time)


if __name__=="__main__":
    main()
