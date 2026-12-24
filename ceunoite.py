"""Cenário, personagens e movimento em caracteres ASCII."""
from functools import lru_cache
from math import sin, cos, pi, tau, exp, hypot
from random import Random

from painel import pg, np, char, glow, tint, ease, Editor, reproduzir, W, H

DX, DY = 13.0, 17.0
RED = (242, 57, 68)
VELVET = (173, 39, 66)
GOLD = (254, 196, 77)
GLOW = (255, 234, 159)
SNOW = (219, 238, 255)
BROWN = (205, 124, 66)
FUR = (247, 180, 98)
HOOVES = (131, 99, 95)
TEAL = (107, 218, 191)


def symbol(tela, ch, x, y, col, size=24):
    char(tela, ch, DX*x, DY*y, col, size)


def polygon(x, y, points):
    inside = False
    a, b = points[-1]
    for c, d in points:
        if (b > y) != (d > y) and x < (c-a)*(y-b)/(d-b)+a:
            inside = not inside
        a, b = c, d
    return inside


@lru_cache(maxsize=None)
def pattern(points, ink, letters):
    rng = Random(41)
    left, right = int(min(x for x,y in points))-1, int(max(x for x,y in points))+2
    top, bottom = int(min(y for x,y in points))-1, int(max(y for x,y in points))+2
    glyphs = []
    for j in range(top,bottom):
        for i in range(left,right):
            if not polygon(i,j,points):
                continue
            shade = 1.06-.40*((j-top)/(bottom-top)) + .07*sin(.55*i+j*.25)
            shade *= rng.choice((.89,.96,1,1.08,1.15))
            glyphs.append((i,j,rng.choice(letters),tint(ink,shade)))
    return glyphs


def fill(tela, x, y, points, ink, letters="M%X#&", size=23):
    for i,j,ch,col in pattern(tuple(points),ink,letters):
        left=round((x+i)*DX-DX/2)
        top=round((y+j)*DY-DY/2)
        tela.fill((49,52,63),(left,top,13,17),special_flags=pg.BLEND_RGB_MULT)
        symbol(tela,ch,x+i,y+j,col,size)


def path(tela, x, y, points, col, marks=None, size=24, step=.85):
    for a,b in zip(points,points[1:]):
        u,v=b[0]-a[0],b[1]-a[1]
        n=max(1,round(hypot(u,v)/step))
        ch=marks or ("-" if abs(v)<abs(u)*.34 else "|" if abs(u)<abs(v)*.3 else "/" if u*v<0 else "\\")
        for i in range(n):
            f=i/n
            symbol(tela,ch,x+a[0]+f*u,y+a[1]+f*v,col,size)


def oval(tela,x,y,rx,ry,col,chars="oO@8",size=24):
    pts=tuple((rx*cos(tau*i/24),ry*sin(tau*i/24)) for i in range(24))
    fill(tela,x,y,pts,col,chars,size)


def box(tela,x,y,k,scale=1.0):
    palette=((205,48,76), (50,171,140), (124,119,224), (225,126,52))
    col=palette[k%4]
    for i,row in enumerate((" +*+ ","%#|#%","=-+-=","##|##","88|88")):
        for j,ch in enumerate(row):
            if ch==" ": continue
            ink = GLOW if "|*+-=".find(ch)>=0 else tint(col,1.14-.1*(i+j%2))
            symbol(tela,ch,x+(j-2)*scale,y+(i-2)*scale,ink,round(23*scale))


class Noite:
    def __init__(self):
        self.tela = pg.Surface((W,H))
        self.painel = Editor()
        rng = Random(481)
        self.stars = [(rng.uniform(10,1070),rng.uniform(20,910),
                       rng.randrange(6,33),rng.random()*tau,rng.choice("....+*"))
                      for _ in range(234)]
        self.flakes = [(rng.uniform(0,W),rng.uniform(0,1100),rng.uniform(20,91),
                        rng.random()*tau,rng.choice("....+*"))
                       for _ in range(154)]
        x=np.arange(W)[:,None]
        y=np.arange(1080)[None,:]
        fog=np.exp(-(((y-805)/230)**2 + ((x-490)/660)**2))
        wave=330+63*np.sin((x-19)*.0038)+34*np.sin(x*.008)
        aurora=np.exp(-((y-wave)/105)**2)*np.exp(-((x-562)/480)**2)
        fade=np.clip((1080-y)/90,0,1)
        data=([3,6,14]+fog[:,:,None]*[7,13,26]+aurora[:,:,None]*[3,12,16])*fade[:,:,None]
        self.sky=pg.surfarray.make_surface(data.astype("uint8"))
        self.launches = [(12.8,70,13),(14.4,13,19),(16.3,66,27),(17.1,30,14)]
        self.drops = [(5.7,0),(8.25,1),(11.45,2),(14.6,3)]

    def ceu(self,t):
        self.tela.fill((0,0,0))
        self.tela.blit(self.sky,(0,0))
        for x,y,v,p,ch in self.stars:
            b=(.29+.18*sin(1.5*t+p))*v*.05
            char(self.tela,ch,x,y,tint((174,209,248),b),14+(v>27)*4)
        return self.tela

    def lua(self,tela,t):
        x,y=41.5,10.1
        glow(tela,x*DX,y*DY,166,(115,158,247),.25)
        for j in range(-6,7):
            for i in range(-8,9):
                z=(i/7.7)**2+(j/5.75)**2
                if z>1: continue
                cratera=.29*exp(-(((i+2.6)/1.7)**2+((j+.9)/1.2)**2))
                cratera+=.26*exp(-(((i-2.5)/2.4)**2+((j-1.9)/1.1)**2))
                cratera+=.19*exp(-(((i+2.9)/1.4)**2+((j-3.1)/.8)**2))
                shade=.53+.47*(1-z)**.34-.19*i/7.7-cratera
                char_index=max(0,min(5,round(shade*5)))
                symbol(tela,":oO#%@"[char_index],x+i,y+j,tint((224,232,255),shade),23)

    def montanhas(self,tela,t):
        for layer in range(2):
            base=48+6*layer
            for i in range(86):
                j=i+t*(.47+layer*.75)
                r=round(base-4*abs(sin(j*.122+.6*layer))**8 -
                        3*abs(cos(j*.177-.4*layer))**5 + .7*sin(j*.47))
                for k in range(r,62):
                    if layer and k<r+2:
                        col=(83,108,152)
                    elif k==r:
                        col=(66,95,138)
                    else:
                        col=tint((40,62,97),max(.19,.84-(k-r)*.082))
                    symbol(tela,("^/\\:" if k==r else ".,:;v")[(i*17+k*13)%(4 if k==r else 5)],
                           i+.5,k+.3,col,19)
        for i in range(0,85,4):
            x=(i-t*.87)%88
            h=3+(i*7%5)
            for j in range(h):
                for k in range(-j//3,j//3+1):
                    symbol(tela,"^" if j<2 else "v",x+k,55+j*.76,
                           tint((68,118,145),.51+(1-j/h)*.29),19)

    def vila(self,tela,t):
        for i,(x,y,h) in enumerate(((11,57,3),(30,59,4),(44,57,3),(58,58,4),(75,57,3))):
            x=(x-t*1.0+4)%90-2
            path(tela,x,y,[(-3,0),(0,-h),(3,0)],(114,152,191),size=20)
            for row in range(3):
                for c in range(-2,3):
                    symbol(tela,"#" if c%2==0 or row==2 else "o",x+c,y+row,
                           (75,94,132) if c%2==0 or row==2 else tint(GOLD,.75+.11*sin(t+i)),18)
            glow(tela,x*DX,(y+1)*DY,35,(255,132,43),.12)

    @staticmethod
    def distancia(t):
        return -25+53*ease(t/2.6)+3.6*sin(.72*t)-1.7*ease((t-8)/5)+104*ease((t-17)/3)

    def passagem(self,tela,x,y,t):
        # Suave luz refletida nas duas silhuetas.
        if -20<x<103:
            glow(tela,DX*(x+6),DY*(y+2),192,(227,98,46),.075)

    def rastro(self,tela,t):
        for i in range(147):
            age=i*.015
            if t<age: continue
            x=self.distancia(t-age)-20-age*12+1.8*sin(14*i)
            y=33+1.6*sin((t-age)*pi/2)+7.5+age*2.2 + (1+age*1.85)*cos(i*13.77)
            b=(1-age/2.21)**1.34*(.47+.53*cos(i*31+2*t)**2)
            symbol(tela,".*+:'"[i%5],x,y,tint(GLOW,b),13+i%10)

    def presentes(self,tela,t):
        for birth,k in self.drops:
            age=t-birth
            if not 0<=age<2.4: continue
            x=self.distancia(birth)-15-age*8
            y=34+age*5+age**2*4.7
            if y<56:
                box(tela,x+.6*sin(7*age),y,k,.78)
            for i in range(16):
                a=i*tau/16
                u=age-.17*i/16
                if .0<u<2.1:
                    r=1.2 if y<56 else 1.2+(min(y,79)-56)*.19
                    yy=min(y,56)+sin(a)*r*.61
                    symbol(tela,"+" if i%3 else "*",x+cos(a)*r,yy,
                           tint(GLOW,.65*(1-min(u/2.1,1))**.7),18)

    def fogos(self,tela,t):
        for k,(birth,x,y) in enumerate(self.launches):
            dt=t-birth
            if not -1<dt<1.8: continue
            c=(TEAL,GOLD,(242,109,171),(141,165,255))[k]
            if dt<0:
                for j in range(5):
                    symbol(tela,"*" if j==0 else ".",x+.6*sin(t*11),y+32*(-dt)**2+j,
                           tint(GLOW,1-.18*j),23)
                continue
            z=ease(dt/1.65)
            glow(tela,x*DX,y*DY,105,c,.24*exp(-4*dt))
            for j in range(48):
                a=j*2.39996
                r=(6+(j%7)*.9)*z
                b=(1-dt/1.8)**.73*(.6+.4*cos(j*6.2+7*t)**2)
                if j%5==0:
                    symbol(tela,".",x+.89*r*cos(a),y+.62*r*sin(a)+dt*dt*.83,
                           tint(c,b*.67),16)
                symbol(tela,("+.*x")[j%4],x+r*cos(a),y+.72*r*sin(a)+dt*dt*.83,
                       tint(c,b),19+j%5)

    def perna(self,tela,x,y,phase,traseira,distante):
        """Dobra o joelho ou o jarrete durante a recuperação da passada."""
        swing = sin(phase)
        tuck = (.5+.5*cos(phase))**2
        if traseira:
            root = (-5.8,1.9)
            angles = (.58+.53*swing, -.60+.82*swing-.45*tuck, .12+.94*swing+.52*tuck)
            lengths = (2.45,2.7,2.75)
            width = 1.14
        else:
            root = (4.25,1.55)
            angles = (.14+.84*swing, .32+.91*swing, .38+.87*swing-1.75*tuck)
            lengths = (2.45,2.54,3.05)
            width = .86
        shade = .66 if distante else 1.
        offset = 1.25 if distante else 0.
        points=[(root[0]+offset,root[1]+(.05 if distante else 0))]
        for a,length in zip(angles,lengths):
            u,v=points[-1]
            points.append((u+sin(a)*length*DY/DX,v+cos(a)*length))
        hip,knee,joint,hoof=points
        oval(tela,x+hip[0],y+hip[1]+.42,width+.58,1.75,
             tint(BROWN,1.19*shade),"M%8",23)
        path(tela,x,y,[hip,knee],tint(FUR,shade),"X",24,.84)
        path(tela,x+.57,y-.08,[hip,knee],tint(BROWN,shade),"v",18,.9)
        path(tela,x,y,[knee,joint],tint(BROWN,1.24*shade),"v",23,.81)
        symbol(tela,"o",x+knee[0],y+knee[1],tint(FUR,shade),22)
        path(tela,x,y,[joint,hoof],tint(FUR,.91*shade),size=23,step=.7)
        symbol(tela,"+",x+joint[0],y+joint[1],tint((240,198,151),shade),19)
        hx,hy=x+hoof[0],y+hoof[1]
        symbol(tela,"W",hx-.36,hy,tint(HOOVES,1.42*shade),25)
        symbol(tela,"#",hx+.63,hy-.08,tint((160,137,138),shade),21)

    def rena(self,tela,x,y,passo,t):
        x+=34
        y-=9+.7*sin(t*pi)
        self.perna(tela,x,y,passo-1.06,True,True)
        self.perna(tela,x,y,passo+.98,False,True)
        self.perna(tela,x,y,passo+.46,True,False)
        self.perna(tela,x,y,passo+2.69,False,False)
        fill(tela,x,y,[(-11,-2),(-9,-4),(-6,-4),(-7,-1),(-9,0)],SNOW,"v%+")
        fill(tela,x,y,[(-10,-1),(-8,-4),(-2,-4),(4,-3),(8,-1),(6,3),(1,4),(-6,4),(-9,2)],
             BROWN,"XM8#mw&")
        fill(tela,x,y,[(-8,1),(-5,2),(1,2),(6,0),(5,3),(0,4),(-6,4)],
             (244,208,154),"m%ooX")
        fill(tela,x,y,[(2,2),(3,-3),(4,-6),(6,-9),(9,-9),(11,-6),(8,-5),(6,2)],
             FUR,"8wm%#")
        fill(tela,x,y,[(6,-9),(8,-11),(11,-10),(14,-9),(15,-8),(13,-7),(8,-7)],
             (234,158,101),"wM8%")
        fill(tela,x,y,[(8,-8),(13,-8),(14,-7),(12,-6),(9,-7)],(252,206,153),"o%#")
        path(tela,x,y,[(7,-9),(5,-12),(3,-13),(5,-11),(7,-10)],(205,140,96),"v",22)
        for ox,col in ((-1.5,(152,127,108)),(0,GLOW)):
            horn=[(7+ox,-10),(6+ox,-13),(5+ox,-16)]
            path(tela,x,y,horn,col,size=21)
            path(tela,x,y,[(5+ox,-15),(2.9+ox,-15.1),(2.2+ox,-17)],col,size=21)
            path(tela,x,y,[(6+ox,-13),(8.5+ox,-14.7),(8.7+ox,-16)],col,size=21)
        path(tela,x,y,[(3,-5),(5,-4),(7,-3)],RED,"x",22)
        symbol(tela,"*",x+5.4,y-3.7,GLOW,24)
        pg.draw.circle(tela,(5,5,10),(round((x+10)*DX),round((y-9.3)*DY)),8)
        symbol(tela,".",x+10,y-9.45,SNOW,20)
        b=.83+.26*sin(t*9)
        glow(tela,(x+14.5)*DX,(y-8.1)*DY,61,(255,32,32),b*.82)
        symbol(tela,"@",x+14.5,y-8.1,tint((255,111,91),b),26)

    def redeas(self,tela,x,y,t):
        # As rédeas ligam a luva ao arreio da rena.
        sx,sy=4.3,-5.8
        cx,cy=39.4,-12.7-.7*sin(t*pi)
        for offset,col in ((.7,(151,62,80)),(0,(248,132,112))):
            points=[]
            for i in range(31):
                f=i/30
                points.append((sx+(cx-sx)*f,sy+(cy-sy)*f+sin(f*pi)*1.65+offset))
            path(tela,x,y,points,col,size=19,step=1.05)

    def treno(self,tela,x,y,t):
        # Dois patins paralelos. O desenho usa a própria direção dos símbolos.
        rail=[(-19,11),(-13,11),(9,8),(17,6),(20,3),(20,-1),(18,-2),(16,-1),(16.4,1),(18,1.5)]
        for d,col in ((-1.2,(123,95,55)),(.8,GOLD)):
            path(tela,x+1.4*d,y+d,rail,col,size=24)
        for i,j in ((-12,7),(-3,6),(6,5),(13,3)):
            path(tela,x,y,[(i,j),(i+.4,j+3.7)],(219,159,65),size=23)
        fill(tela,x,y,[(-17,-5),(-14,-4),(-8,-.2),(-1,.1),(8,-1),
                      (13,-3),(16,-5),(17,-3),(16,2),(13,5),(6,7),(-5,8),
                      (-14,9),(-17,6),(-18,0)],VELVET,"W%M#&")
        fill(tela,x,y,[(-16,-3),(-11,-1),(-5,1),(3,1),(10,-1),(16,-4),
                      (15,2),(12,5),(6,6),(-5,7),(-14,8),(-16,5)],RED,"#X&MW")
        path(tela,x,y,[(-16,6),(-14,8),(-6,7.8),(6,6.6),(13,4.7),(16,1)],GOLD,"=",size=23)
        path(tela,x,y,[(-17,-5),(-14,-4),(-10,-1.3),(-5,.5),(1,.8),(7,-.1),(12,-2.3),(16,-5)],GLOW,"+",size=21)
        for i in range(-12,13,4):
            if i%8==0:
                glow(tela,(x+i)*DX,(y+4-.075*(i+3)-.009*(i+3)**2)*DY,44,GOLD,.20+.17*sin(2.7*t+.6*i))
            symbol(tela,"*" if i%8 else "+",x+i,y+4-.075*(i+3)-.009*(i+3)**2,
                   tint(GLOW,.8+.2*sin(t*3+.6*i)),22)
        fill(tela,x,y,[(-17,-4),(-17,-9),(-15,-12),(-11,-12),(-8,-9),(-8,-5),(-10,-1),(-15,-1)],
              (183,119,70),"M#&88")
        box(tela,x-13,y-10,1,.76)
        box(tela,x-10.5,y-8.3,0,.76)
        path(tela,x,y,[(-17,-8),(-16,-6),(-15,-3),(-14,-1)],(227,172,90),size=22)

    def noel(self,tela,x,y):
        fill(tela,x,y,[(-8,-2),(-8,-8),(-6,-12),(-1,-12),(2,-10),
                      (4,-6),(5,-3),(2,-1),(-4,.3)],RED,"WM%88#")
        path(tela,x,y,[(-7,-2),(-2,-1.5),(3,-2.4)],(73,58,79),"=",24)
        symbol(tela,"O",x-.6,y-1.8,GOLD,25)
        fill(tela,x,y,[(-7,-17),(-5,-19),(-1,-18),(1,-15),(2,-14),
                      (1,-13),(-1,-13),(-3,-10),(-6,-12),(-8,-14)],(255,186,132),"Owo8")
        fill(tela,x,y,[(-8,-17),(-6,-16),(-4,-16),(-3,-14),(-1,-14),(2,-13.5),
                      (.5,-11),(-1,-8.5),(-4,-8.4),(-6,-10),(-8,-13)],
             SNOW,"o%@88#")
        path(tela,x,y,[(-2.8,-14),(-1.4,-14.4),(.5,-13.5)],(249,246,237),"o",22)
        symbol(tela,"'",x-.35,y-15.5,(115,64,79),24)
        symbol(tela,"o",x+.95,y-14.7,(255,158,132),21)
        fill(tela,x,y,[(-9,-16),(-9,-20),(-10,-22),(-11,-22),
                      (-9,-24),(-6,-23),(-4,-21),(-2,-19),(1,-17),(-5,-16)],
             RED,"WM%&&")
        path(tela,x,y,[(-9,-17.4),(-6,-16.8),(-3,-16.8),(.2,-17.6)],SNOW,"#",25)
        oval(tela,x-10.1,y-21.5,1.3,1.02,SNOW,"*+@",22)
        path(tela,x,y,[(-3,-7),(1,-6),(4,-5.8)],RED,"M",28)
        oval(tela,x+4.5,y-5.8,1.45,1.2,SNOW,"O@#")

    def neve(self,tela,t):
        for x,y,v,a,ch in self.flakes:
            yy=(y+v*t)%1115-13
            xx=(x+t*v*.56+15*sin(t+a))%W
            if yy>1054: continue
            b=(.38+.18*sin(t*1.7+a))*(.49+.55*v/91)*ease((1060-yy)/65)
            char(tela,ch,xx,yy,tint(SNOW,b),round(12+v/8))

    def saudacao(self,tela,t):
        if t<17.8: return
        word="FELIZ NATAL"
        for i,ch in enumerate(word):
            p=ease((t-17.8-i*.065)/.45)
            if p<=0 or ch==" ": continue
            x=540+(i-5)*55
            glow(tela,x,620,57,GOLD,p*.29)
            char(tela,ch,x,620,tint(GLOW,p),61)

    def editor(self,tela,t):
        self.painel.draw(tela,t)
