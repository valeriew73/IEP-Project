"""画面合成。Scene.frame(day) 接受从片段起点算起的天数，返回 PIL RGB 图像。"""
from datetime import datetime, timezone
from functools import lru_cache
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import cma_super_typhoons_2015_2025 as cma
from settings import (WIDTH as W, HEIGHT as H, SCENES, ROOT, BOUNDS,
                      TRAIL_DAYS, PARTICLES)
from terrain import project
from impact import Memory, DAY

@lru_cache(None)
def font(size, bold=False):
    for name in (('consolab.ttf','DejaVuSansMono-Bold.ttf','Menlo.ttc') if bold
                 else ('consola.ttf','DejaVuSansMono.ttf','Menlo.ttc')):
        try:
            return ImageFont.truetype(name,size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)

@lru_cache(maxsize=12)
def cloud(seed):
    """弯曲的雨带由独立粒子绘制，分为密集眼墙、主臂和外侧碎云。"""
    rng = np.random.default_rng(seed)
    n = PARTICLES
    r = .108 + .87*rng.beta(1.04,2.0,n)
    arm = rng.choice([0,1,2,3,4],n,p=[.32,.18,.29,.14,.07])
    theta = arm*1.2566 + 4.8*r**.79 + .12*np.sin(arm*6+r*10)
    theta += rng.normal(0,.15+.08*r,n)
    r += rng.normal(0,.012+.019*r,n)
    wall = n//9
    theta[:wall] = rng.uniform(0,2*math.pi,wall)
    r[:wall] = rng.normal(.115,.018,wall)
    x = (140+137*r*np.cos(theta)).astype(int).clip(0,280)
    y = (140+130*r*np.sin(theta)).astype(int).clip(0,280)
    density = np.bincount(y*281+x,weights=rng.uniform(.35,1,n)*(1-.8*r),
                          minlength=281**2).reshape(281,281)
    points = Image.fromarray((244*(1-np.exp(-1.25*density))).astype('uint8'))
    mist = points.filter(ImageFilter.GaussianBlur(3))
    halo = points.filter(ImageFilter.GaussianBlur(10))
    return ImageChops.add(points,ImageChops.add(mist,halo,1.34))

def vortex(im,x,y,p,clock,scale):
    seed = int(p['id'].replace('CMA-','').replace('-',''))
    power = min(1.,(p['wind_ms'] or 0)/66)
    rad = max(20,round(scale*(1.36+2.15*power)))
    angle = (seed*137 + clock*(37+power*39))%360
    a = cloud(seed).rotate(angle,resample=Image.Resampling.BILINEAR)
    a = a.resize((2*rad,2*rad),Image.Resampling.LANCZOS)
    a = a.point(lambda v: int(min(255,v*(.70+power*.43))))
    color = (255,242,216) if p['grade']>=5 else (212,248,255)
    im.paste(color,(x-rad,y-rad,x+rad,y+rad),a)
    d = ImageDraw.Draw(im)
    eye = max(2,round(.062*rad))
    d.ellipse((x-eye,y-eye,x+eye,y+eye),fill='#052235',
              outline='#ffbf75' if p['grade']>=5 else '#beeeff',width=1)

class Scene:
    def __init__(self,key):
        s,e,self.speed,view = SCENES[key]
        self.start,self.end = cma.utc(s), cma.utc(e)
        self.days = (self.end-self.start)/DAY
        self.key = key
        self.box = BOUNDS[view]
        self.scale = W/(self.box[2]-self.box[0])
        self.base = Image.open(ROOT/(view+'.png')).convert('RGB')
        self.memory = Memory(view,self.box,self.start,self.end,self.base)
        self.footer = Image.new('RGBA',(W,124))
        draw = ImageDraw.Draw(self.footer)
        for y in range(124):
            draw.line((0,y,W,y),fill=(2,10,22,int(222*(math.sin(y/124*1.57)**2))))

    def trails(self, im, t):
        d = ImageDraw.Draw(im,'RGBA')
        for tr in cma.TRACKS.values():
            last = tr['times'][-1]
            fade = max(0, (t-last)/DAY/TRAIL_DAYS)
            if fade>=1 or t<tr['times'][0] or last<self.start:
                continue
            active = last>=t
            color = (175,233,240,161) if active else (159,211,231,round(87*(1-fade)))
            for path in cma.trail(tr['id'],t):
                if len(path)<2:
                    continue
                pts = [project(x,y,self.box) for x,y in path]
                d.line(pts,fill=(*color[:3],color[3]//6),width=5)
                d.line(pts,fill=color,width=1)
                if active:
                    for x,y in pts[::4]:
                        d.ellipse((x-1,y-1,x+1,y+1),fill=(225,249,249,155))

    def labels(self,im,t,day,visible):
        im.paste(self.footer,(0,H-124),self.footer)
        d = ImageDraw.Draw(im,'RGBA')
        date = datetime.fromtimestamp(t,timezone.utc)
        ink = '#eefaf7'
        cyan = '#9bcbd3'
        occupied = []
        for x,y,p in visible:
            label = '{}   {:02.0f} m/s'.format(p['name'].upper(),p['wind_ms'] or 0)
            size = int(d.textlength(label,font=font(14)))+20
            left = max(10,min(x+30,W-size-10))
            top = max(10,min(y-52,H-128))
            while any(abs(top-b)<29 and a<left+size and left<a+w for a,b,w in occupied):
                top += 30
            occupied.append((left,top,size))
            d.rounded_rectangle((left,top,left+size,top+24),radius=3,fill=(2,17,29,191))
            d.text((left+10,top+12),label,font=font(14),anchor='lm',fill=ink)
        d.text((34,H-66),date.strftime('%Y.%m.%d'),font=font(30,True),fill=ink,anchor='lm')
        d.text((225,H-63),date.strftime('%H:%M UTC'),font=font(15),fill=cyan,anchor='lm')
        d.text((W//2,H-64),'T H E   L A N D   R E M E M B E R S',
               font=font(15),anchor='mm',fill=ink)
        d.text((W-34,H-64),f'{len(visible):02}  IN VIEW    /    CMA  2015–2025',
               font=font(15),fill=cyan,anchor='rm')
        u = 35+int((W-70)*day/self.days)
        d.line((35,H-29,W-35,H-29),fill=(141,185,200,99),width=2)
        d.line((35,H-29,u,H-29),fill='#9ad6ce',width=2)
        for year in range(2016,2026):
            v = (cma.utc(f'{year}-01-01')-self.start)/DAY/self.days
            if 0<v<1:
                a = 35+int((W-70)*v)
                d.line((a,H-33,a,H-25),fill=cyan)
        d.ellipse((u-3,H-32,u+3,H-26),fill='#ffbf73')

    def frame(self,day,hud=True):
        day = max(0,min(day,self.days-1/DAY))
        t = self.start + day*DAY
        im = self.memory.paint(day)
        self.trails(im,t)
        visible = []
        for p in cma.at(t):
            x,y = [round(v) for v in project(p['lon'],p['lat'],self.box)]
            if 0<=x<W and 0<=y<H:
                visible.append((x,y,p))
            if -170<x<W+170 and -170<y<H+170:
                vortex(im,x,y,p,day/self.speed,max(24,self.scale))
        if hud:
            self.labels(im,t,day,visible)
        return im
