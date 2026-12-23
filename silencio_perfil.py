"""O silencio das cinzas: sculpted bone, glowing eyes and a skeletal hand."""
import caveiras as original
from caveiras import Scene, WORK, OUT, RAMP, TAU, H, W, COLS, gauss, glyphs, rotation
from caveiras import np, math, pygame, imageio_ffmpeg
import sys

PERIOD = 8
FPS = 60
original.PERIOD = PERIOD


def smooth(start,end,t):
    u = min(1,max(0,(t-start)/(end-start)))
    return u*u*(3-2*u)


class Silence(Scene):
    def __init__(self):
        super().__init__(1)

    def compose(self,t):
        t %= PERIOD
        p = t*TAU/PERIOD
        style = 1
        face = smooth(1.27,2.91,t)*(1-smooth(5.74,6.93,t))
        amount = smooth(1.64,3.24,t)*(1-smooth(5.64,6.95,t))
        yaw = -.56*math.sin(p)*(1-face)+.015*math.sin(2*p)
        pitch = -.145*(1-face)+.014*math.sin(3*p)
        roll = -.084*math.sin(p)*(1-face)
        scale = 301+21*face
        lift = -133+11*math.cos(2*p)
        rot = rotation(yaw,pitch,roll)
        cells,colors = self.atmosphere(p)
        ids,(x,y,z),normals,height = self.trace(rot,scale,lift)
        nx,ny,nz = normals
        ax = np.abs(x)
        key = np.array([-.52+.35*math.sin(p),-.72,.56],np.float32)
        sun = np.maximum(0,key@normals)
        rim = (1-np.maximum(0,nz))**2.3
        noise = (np.sin(x*14+y*8+np.sin(z*16))+np.sin(x*29-y*21+z*9)
                 +.7*np.sin(x*57+z*76-y*49)+.53*np.cos(y*137+x*78))
        sockets = ((ax-.42)/.332)**2+((y-.018+.22*(ax-.42))/.26)**2
        recess = (sockets<1.14)&(z<.795)
        nasal = (ax<.017+.36*y)&(y>.15)&(y<.52-.045*gauss(x/.041))&(z<.864)
        depth = np.clip((z+.39)*.88,.05,1)
        shadow = np.where(recess|nasal,.055,1)
        light = (.08+.75*sun+.17*rim+.061*noise)*depth*shadow
        light += .44*rim*np.clip(.49+.6*nx,0,1)*shadow
        light *= 1-.85*gauss((ax-.61)/.23)*gauss((y-.611)/.215)
        light *= 1-.48*gauss((y-.611)/.072)
        light *= 1-.51*gauss((y-1.079)/.084)
        bite = y-.852+.39*x*x
        teeth = (np.abs(bite)<.207)&(ax<.55)&(z>.606-.84*x*x)
        nearest = np.full_like(x,10)
        for center,width in ((.062,.059),(.18,.053),(.282,.047),(.369,.041),(.445,.033),(.508,.029)):
            nearest = np.minimum(nearest,abs(ax-center)/width)
        enamel = np.clip((.92-nearest)*3.5,0,1)
        enamel *= np.clip((abs(bite)-.021)*25,0,1)*np.clip((.209-abs(bite))*21,0,1)
        light[teeth] = ((.31+.43*sun+.1*nz)*enamel)[teeth]
        light *= 1-.9*gauss((ax-.52)/.082)*gauss(bite/.158)
        light *= .84+.14*np.cos(3*x+p)
        # Fine, forked sutures follow the surface when the skull turns.
        for cx,slope,top,end in [(-.24,-.23,-1.45,-.63),(.52,.20,-1.04,-.32),
                                 (-.206,.53,-1.03,-.79),(-.74,.09,.25,.46),(.18,-.32,1.11,1.38)]:
            crack = np.abs(x-cx-(y-top)*slope-.019*np.sin(39*y)-.012*np.sin(102*y))
            line = (y>=top)&(y<end)&(z>.07)
            light[line] *= 1-.85*gauss(crack[line]/.014)
        lum = np.clip(light,0,1)
        color = self.low+(self.mid-self.low)*np.clip(lum*2.1,0,1)[:,None]
        color += (self.high-self.mid)*np.clip(2.12*lum-.78,0,1)[:,None]
        if style==1:
            fire = gauss((np.sin(7*x+2*y+p)+.41*np.sin(19*x-9*y+z))/.087)
            fire *= np.clip(.6+.46*np.sin(y*5-2*p),0,1)*shadow
            color += fire[:,None]*np.array([235,140,36])
            lum += fire*.54
        chars = glyphs(RAMP,.06+lum*.97)
        chars[recess|nasal|(teeth&(enamel<.13))] = " "
        cells.flat[ids] = chars
        colors.reshape(-1,3)[ids] = color
        self.eyes(cells,colors,rot,scale,lift,p)
        self.ashes(cells,colors,p)
        self.hand(cells,colors,p,rot,scale,lift,amount)
        return cells,colors

    def atmosphere(self,p):
        # Rising eddies, illuminated from below by the embers.
        x,y = self.x/340,self.y/340
        q = 3.6*y+2*p
        flow = x+.16*np.sin(q+1.4*np.sin(2*x+p))+.07*np.cos(1.8*y-4*x+p)
        eddy = 5.4*flow+1.35*np.sin(2.7*y+p+flow*3)
        mist = .45+.25*np.sin(eddy+np.sin(2*eddy-q))+.18*np.cos(2*eddy+q+.7*np.sin(q))
        mist += .1*np.sin(4.3*eddy+2*q)+.06*np.cos(8*eddy+.54*y+3*p)
        cloud = np.maximum(0,mist)**1.7*gauss((abs(x)-.93)/.64)
        cloud *= .5+.5*gauss((y-.27)/1.34)
        ribbon = gauss((np.abs(flow)-.98-.14*np.sin(q+eddy*.46))/.102)
        cloud += .21*ribbon*(.52+.48*np.cos(q+flow*2))
        intensity = cloud*(.97+.53*self.rng_grid)
        chars = glyphs(np.array(list("   ..,:;!i+=xvuX")),intensity*1.38+.06*self.rng_grid)
        cool = np.array([138,128,144],np.float32)
        warm = np.array([218,112,66],np.float32)
        hot = gauss((y-.92)/.95)
        colors = intensity[...,None]*(cool+(warm-cool)*hot[...,None])
        return chars,colors

    def eyes(self,cells,colors,rot,scale,lift,p):
        # Looking down the camera axis ignites two continuous cores.
        lock = math.exp(-((rot[0,2]/.145)**2+(rot[1,2]/.148)**2))
        power = lock*(.89+.085*math.cos(7*p)+.035*math.sin(19*p))
        for sign in (-1,1):
            center = rot@np.array([sign*.403,.032,.668])
            dx = self.x/scale-center[0]
            dy = (self.y-lift)/scale-center[1]+dx*(sign*.17-rot[1,0])
            radius = np.hypot(dx/(.072+.056*power),dy/(.054+.043*power))
            ember = gauss(radius*.83)
            eye = (radius<1.36)&(dy>-.093+.023*(dx/.15)**2)
            heat = np.clip((1.6-radius)*(.44+.76*power),0,1)
            cells[eye] = glyphs(RAMP,.19+.81*heat[eye])
            colors[eye] = (np.array([255,90,14])*(.38+.62*power)
                           +heat[eye,None]*np.array([68,180,233])*(.33+.67*power))
            # Soft radial falloff only. No beam crosses the sockets.
            aura = gauss(radius*.34)*(.075+.48*power)
            colors += aura[...,None]*np.array([254,72,4])
            colors += ember[...,None]*np.array([104,71,42])*power
            embers = (radius>1.32)&(radius<1.94)&(self.rng_grid<.16*power)
            cells[embers] = "."
        self.lock = lock

    def ashes(self,cells,colors,p):
        # A gust breaks the bone into individual embers, then draws it together.
        rise = (.5+.5*math.cos(p))**4.2
        threshold = (self.y+661)/1020+.10*np.sin(self.x*.031+p)+.19*(self.rng_grid-.5)
        progress = np.clip((rise*1.14-threshold)*2.5,0,1)
        r,c = np.nonzero((progress>0)&(cells!=" "))
        weight = progress[r,c]
        dx = (weight*(18*np.sin(r*.19+p)+72*(self.rng_grid[r,c]-.5))).astype(int)
        dy = (weight*(21+65*self.rng_grid[r,c])).astype(int)
        rr,cc = r-dy,c+dx
        valid = (rr>=0)&(cc>=0)&(cc<COLS)
        ink = colors[r,c].copy()
        char = cells[r,c].copy()
        cells[r,c] = " "
        cells[rr[valid],cc[valid]] = char[valid]
        colors[rr[valid],cc[valid]] = ink[valid]+weight[valid,None]*self.neon*.4


    def hand(self,cells,colors,p,rot,scale,lift,amount):
        # Anchor the extended fingertip below the nasal cavity, and pivot at the wrist.
        if amount<=0:
            return
        target = rot@np.array([0,.536,.97])
        wrist_angle = .55*(1-amount)+.025*math.cos(2*p)
        distance = (1-amount)*975
        ux = self.x-target[0]*scale-distance*.42
        uy = self.y-lift-target[1]*scale-distance
        u = ux*math.cos(wrist_angle)+uy*math.sin(wrist_angle)
        v = uy*math.cos(wrist_angle)-ux*math.sin(wrist_angle)
        onstage = (u>-172)&(u<401)&(v>-35)
        if not onstage.any():
            return
        x,y = u[onstage],v[onstage]
        height = np.full_like(x,-1000)
        ink = np.zeros_like(x)
        outline = np.zeros_like(x)
        # Rotate the whole hand about the axis through the tip of the index.
        turn = math.radians(99+5*(1-amount)+2*math.cos(p))
        cosine,sine = math.cos(turn),math.sin(turn)
        def profile(point):
            px,py,pz = point
            reach = max(0.,py-353)
            lateral = .14*reach+.27*max(0.,py-565)
            return (-px*cosine-(pz-79)*sine+lateral,py,
                    -px*sine+(pz-79)*cosine+80)

        def bone(a,b,radius,tone=1.,tip=False):
            # Project tapered phalanges. Condyles flare out on both sides of each joint.
            ax,ay,az = profile(a)
            bx,by,bz = profile(b)
            length = math.hypot(bx-ax,by-ay)
            vx,vy = (bx-ax)/length,(by-ay)/length
            along = (x-ax)*vx+(y-ay)*vy
            f = np.clip(along/length,0,1)
            across = (x-ax)*vy-(y-ay)*vx+radius*.13*np.sin(f*math.pi)
            end = np.maximum(-along,along-length)
            joint = gauss((f-.08)/.155)+gauss((f-.93)/.16)
            half = radius*(.64+.39*joint+.05*np.sin(6*f))
            if tip:
                half *= 1-.19*f
            outside = np.maximum(end+radius*.48,0)
            radius2 = (across/half)**2+(outside/(.74*half))**2
            nz = np.sqrt(np.maximum(0,1-radius2))
            surf = az+(bz-az)*f+half*nz
            inside = (radius2<1)&(surf>height)
            height[inside] = surf[inside]
            outline[:] = np.maximum(outline,gauss(np.sqrt(radius2)/1.48))
            side = -across/half
            groove = gauss(across/(.24*half))*joint*.32
            light = .21+.51*nz+.35*side*vy-.30*side*vx+.07*np.cos(across*.51+f*7)
            light -= .24*gauss((f-.87)/.037)+groove
            light += .14*gauss((f-.16)/.11)
            light *= .51+.49*np.clip((az+(bz-az)*f+150)/214,0,1)
            ink[inside] = np.clip(light[inside]*tone,.065,1)
        # Radius, ulna and carpal cluster.
        bone((96,605,9),(180,928,24),41,.9)
        bone((194,615,-50),(291,935,-69),32,.76)
        for i in range(4):
            bone((57+41*i,548-6*(i%2),12-20*i),(74+43*i,607,8-19*i),26,.82)
        # Dorsal metacarpals spread out from the wrist.
        for i,end in enumerate([(17,355,66),(102,368,57),(177,390,43),(246,423,19)]):
            bone((59+44*i,555,16-19*i),end,32-i*1.55,.92)
        # Three flexed fingers wrap behind the knuckles.
        for i,(root,pip,dip,tip) in enumerate([
            ((102,368,57),(111,266,-32),(103,304,-109),(97,369,-116)),
            ((177,390,43),(185,302,-59),(181,353,-130),(164,412,-115)),
            ((246,423,19),(253,376,-76),(248,418,-122),(236,463,-93))]):
            radius = 34-i*2.5
            bone(dip,tip,radius*.72,.72,True)
            bone(pip,dip,radius*.84,.92)
            bone(root,pip,radius)
        # Opposed thumb at the base of the index.
        bone((61,546,8),(-58,442,-75),33,.93)
        bone((-62,437,-75),(-49,366,-67),29)
        bone((-46,360,-66),(-20,318,-26),24,.94,True)
        # The index is a chain of three bones, with short, shaded joint gaps.
        bone((17,354,49),(-2,193,75),33,1.06)
        bone((-2,184,76),(-5,81,82),29,1.08)
        bone((-5,71,82),(0,5,79),26,1.07,True)
        # Cast a narrow shadow where a nearer phalanx crosses a folded finger.
        zmap = np.full_like(u,-1000)
        zmap[onstage] = height
        upstream = np.maximum.reduce([np.roll(zmap,(dy,dx),axis=(0,1))
                                      for dy,dx in ((1,0),(0,1),(1,1),(1,2))])
        occlusion = np.clip((upstream[onstage]-height-24)/66,0,1)
        ink *= 1-.86*occlusion
        mask = height>-999
        # Cast the finger's contact shadow across the incisors.
        shadow = np.maximum(outline,gauss((x-14)/56)*gauss((y-108)/144))
        region = colors[onstage].copy()
        chars = cells[onstage].copy()
        region *= (1-.94*np.clip(shadow*1.49,0,1))[:,None]
        intensity = ink*(1-.41*np.clip((y-430)/360,0,1))
        shade = np.array([100,28,8])+np.minimum(1,intensity*1.58)[:,None]*np.array([156,102,21])
        shade += np.clip(intensity*2-.80,0,1)[:,None]*np.array([5,117,157])
        region[mask] = shade[mask]*(1-.62*occlusion[mask,None])
        chars[mask] = glyphs(RAMP,.13+.87*intensity[mask])
        cells[onstage] = chars
        colors[onstage] = region

def render(k):
    scene = Silence()
    writer = imageio_ffmpeg.write_frames(str(WORK/f"perfil_{k}.mp4"),(W,H),fps=FPS,
        codec="libx264",quality=None,macro_block_size=1,
        output_params=["-threads","2","-preset","veryfast","-crf","15"])
    writer.send(None)
    try:
        for i in range(k*160,(k+1)*160):
            frame = scene.frame(i/FPS)
            writer.send(pygame.image.tobytes(frame,"RGB"))
    finally:
        writer.close()


if __name__=="__main__":
    if not (WORK/"bone_field.npy").exists():
        original.build()
    if "--render" in sys.argv:
        from concurrent.futures import ProcessPoolExecutor
        import subprocess
        with ProcessPoolExecutor(max_workers=3) as pool:
            list(pool.map(render,range(3)))
        (WORK/"perfil.txt").write_text("".join(f"file 'perfil_{k}.mp4'\n" for k in range(3)),encoding="ascii")
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-y","-v","error","-f","concat","-safe","1",
                        "-i",str(WORK/"perfil.txt"),"-c","copy","-movflags","+faststart",
                        str(OUT/"silencio_mao_de_perfil.mp4")],check=True)
    else:
        scene = Silence()
        sheet = pygame.Surface((432*3,768))
        for i,t in enumerate((1.77,2.95,4.06)):
            f = scene.frame(t)
            sheet.blit(pygame.transform.smoothscale(f,(432,768)),(432*i,0))
        pygame.image.save(sheet,str(WORK/"perfil_teste.png"))
        pygame.image.save(f,str(WORK/"perfil_detalhe.png"))
