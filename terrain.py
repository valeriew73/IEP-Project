"""为两种固定视角生成静态地形。岸线来自 Natural Earth 1:110m 的简化陆地多边形。
绿色纹理和海水深浅均为程序生成。预制底图已随包提供。改 BOUNDS 后请重跑此文件。
"""
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from settings import ROOT, WIDTH as W, HEIGHT as H, BOUNDS

def project(lon, lat, box):
    west, south, east, north = box
    return (lon-west)*W/(east-west), (north-lat)*H/(north-south)

def noise(rng, h, w, scale):
    src = rng.standard_normal((max(2, round(h/scale)),max(2, round(w/scale)))).astype("f")
    return np.asarray(Image.fromarray(src).resize((w,h),Image.Resampling.BICUBIC))

def coast_mask(box):
    mask = Image.new("L",(W*3,H*3))
    pen = ImageDraw.Draw(mask)
    for ring in json.loads((ROOT/'coasts.json').read_text()):
        pen.polygon([(3*x,3*y) for x,y in (project(lon,lat,box) for lon,lat in ring)], fill=255)
    return mask.resize((W,H),Image.Resampling.LANCZOS)

def make(view):
    rng = np.random.default_rng(183)
    def n(s):
        return noise(rng,H,W,s)
    y,x=np.mgrid[0:H,0:W].astype('f')
    shape=coast_mask(BOUNDS[view])
    # 纹理浮雕：在不同尺寸叠加噪声，再从西北方向照明
    def blur(r):
        return np.asarray(shape.filter(ImageFilter.GaussianBlur(r))).astype('f')/255
    lift=n(116)*1.5+n(42)*.84+n(16)*.41+n(7)*.18+n(3)*.07
    ridged=np.abs(lift*.65+n(88)*.85)
    gy,gx=np.gradient(ridged)
    texture=n(26)*.077+n(4)*.085+n(2)*.066+n(1)*.062
    light=np.clip(.89+texture+1.5*gx+1.95*gy+.055*lift,.29,1.64)
    sun=np.clip(.43+.16*n(66)+.1*n(9)+.105*lift+.1*texture,0,1)
    def mix(a,b,v):
        return np.array(a,dtype='f')+(np.array(b,dtype='f')-a)*v[:,:,None]
    grass=mix([12,85,60],[145,200,73],sun)*light[:,:,None]
    grass+=(1-blur(7))[:,:,None]*[40,53,14]
    # 海底的噪声、等深线和微光仅用于空间层次
    d=blur(65)*.67+blur(20)*.7+blur(5)*.75
    tide=n(133)*.41+n(49)*.17+n(15)*.095+n(3)*.05
    water=mix([3,10,25],[7,39,60],np.clip(.46+tide*.3+d*.88,0,1))
    water+=np.clip(d,0,2)[:,:,None]*[2,44,46]
    contour=np.maximum(0,np.cos(d*57+tide*1.9))**32*np.minimum(1,d*11)
    water+=contour[:,:,None]*[4,16,18]
    water+=(blur(1)*np.clip(n(1)+1,0,4))[:,:,None]*[50,118,116]
    water+=n(1)[:,:,None]*1.7
    # 流动感的微细海流丝线
    fibers = Image.new("L",(W,H)); draw=ImageDraw.Draw(fibers)
    for a,b in rng.random((5300,2))*[W,H]:
        length=int(rng.uniform(8,62))
        alpha=int(rng.uniform(2,16))
        line=[]
        for k in range(0,length,3):
            line.append((a,b))
            angle=.18+.29*np.sin(a*.017+b*.018)+.35*np.sin(b*.044-a*.008)+.12*np.cos(a*.07)
            a+=3*np.cos(angle); b+=3*np.sin(angle)
        draw.line(line,fill=alpha)
    water+=np.asarray(fibers)[:,:,None]*[.24,.74,.8]
    edge=blur(1)
    land=np.asarray(shape).astype('f')/255
    result=grass*land[:,:,None]+water*(1-land[:,:,None])
    result+=(edge*(1-edge))[:,:,None]*[135,198,124]
    vignette=np.clip(1.09-.25*((x/W-.5)*2)**2-.24*((y/H-.5)*2)**2,.57,1)
    result*=vignette[:,:,None]
    Image.fromarray(np.clip(result,0,255).astype('uint8')).save(ROOT/(view+'.png'))
    shape.save(ROOT/(view+'_mask.png'))
if __name__=='__main__':
    for view in BOUNDS:
        make(view)
