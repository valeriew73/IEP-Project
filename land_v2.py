"""The Land Remembers II | Place this script beside cma_typhoons.py.
Run python land_v2.py --help for playback, export and ZIP options.
"""
import argparse
import base64
import math
import time
import zipfile
from pathlib import Path
from functools import lru_cache
from datetime import datetime, timezone

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import cma_typhoons as cma

ROOT = Path(__file__).resolve().parent
W,H = 1280,720
FPS = 48
GAP_SECONDS = .18
HALF_LIFE = 210.0  # days on the historical clock
RIPPLE = .84       # seconds on the screen
SCENES = {
    "1": (cma.START,cma.END,232.0),
    "2": ("2016-09-10","2016-10-06",26.0),
    "3": ("2024-09-01","2024-09-13",20.0),
    "4": ("2024-11-03","2024-11-22",22.0)
}
COLORS = [(124,185,211),(108,214,203),(201,235,213),
          (250,222,166),(251,161,105),(246,98,83)]
# Natural Earth public-domain 1:110m land, clipped from world-atlas v2.
# Big-endian uint16: ring length followed by (lon*200, (lat+5)*200).
COAST = """
AARkDQGQZBsBr2UTAbhlqAGQAAV2MwGQdbUBxHXsAfR2WAG8dpwBkAAYaM0DAmkFAb5pVQGQag0BkGp6AhtrYAKTbBIC
lGy9Ak5tUgIGbigB4G7xAZBnVgGQZx4BtGf1AfxohAH4aHMCLWdOAi1m/wKkZkwCyWX4Ay1nBgNdZ2wDnmitA0xozQMC
AB9h2AUEYTcEPWChBBdf4QQ+XpMENF3kBBhdyAOAXnsCzl7nAylgXANtYEwDEV/1Ay5fngK4Xu0Ca1+PAZBefQGQXoMB
2l39AZ5d/gGQXNsBkFzJAbhdHAI7XTkC2V2dBAddxwRZXnEE7l8OBLNgCgSXYO8EoGG1BTFh2AUEAA1kigTLZH8EHGQY
BC9j+gO2ZEwDTGQUAzRjwwOzY4gEsmOwBVJj8wWbZAEFLmR3BRxkigTLAB1PXQGQTzgBuE7VAk5OPANmTYwEDU1SBLlN
CAVVTFQF00vsBn5LVQbuSoQHykpzCDBK8wgoTCkIAUzaBz5NdQa2TeMGY06gBYxPbAWJUBQFAFCIBFhRIAP9UNADWlFC
AxRRigMPUawChFHyAhRShQICUtwBkAAqXBcFVVz3BJ1cCwSFW8gD/FvQA0dbEAK/WwsB91rxAZBXRQGQV0UBkVc5AZBW
ewGQVh0BnVX+AqpVmgLhVToDjFUfBDtVNgT1VawFeVY/BTVW2QVaVwIGA1dXBilYRwZVWNcG81k5B3FZiAe8WjIIKVrM
CLVbMQlRW4IJUlvpCOxb8giVXHYIXl0cCCJdDgfTXIgHyVysB2dcGAcjW6cGb1w5BbFcFwVVABtiuwp7YtAJ9mLbCYZi
lwjPYk4Jm2HwCTViMQiiYfgIRGEMCLhg1AlJYREJqGCSCgdgUwm0X/UJvF9hCUxfQAmGX48KL2ANCmdgeQqzYMAKWGFZ
Co9heQroYgYK7WH7C4hinQspYq0KxWK7CnsACj90CL8+xQiSPmYJMT5DClA+nguVPygLJj+FCpk/5QnIP8cI+D90CL8A
DGDdC/BglQuuYFYLMGAXCvRfnAt/X8ULtF/4C+xgDQxoYHsMdGBcC+5g7wyuYN0L8AAJXJULL1uLCnFb7Qr+XH0LeVz1
DANdXgzKXYIMJ1z+C7lclQsvAAlfOQ0yX7AM9WAwDPVgLAyhX88MTF9RDBBfSQxtX1gM0185DTIADmINDWliRQyJYasM
vmGuDHth3wwAYYAL02F4DGBhPAxqYR0M42GSDNNhjw0fYRYNuGHVDbNiDQ1pAAZe8g4eXrwNcV5nDdVeAA5tXqwOZl7y
Dh4AIV7JEl1fRBIkX4ESWF+UEiVfcxHSX7cRQ1+CEJ1fDBBaXu0PuV8aDxpfhA8EX9wPG2DWDqxgww5AYQQOEGDvDbNg
VA4WYAoOf1/XDjVfVw6tXqEOkF4+DrxeSA8OXoYPQV5LD29eMQ8nXc4Pml2xD/FdqRCxXfkQb14OEaheTxJdXskSXQAK
VjQSgFWHEh9U4xJdVN0TClVAE2RWGxOcVo0TmFa6E0tWYhLzVjQSgAAJXqsVtl5VFRJd7BW7XdUWT15LFxRe6xerX0cX
cF8jFvdeqxW2AAxpMB6WaUkeUWjZHdhohx4YaCAd6mfrHXVnaR2uZ2oeDWfZHoRoSx5taJ0ewWkwHpYAJW4jIOxt2CBN
bfsf6G2SH1xskx7+azMe8WoWHg1pkB5aaYge72gsHsNnPx5lZlUeYWcgHc5mmhx6ZhkcJmW4HHRl6h0oZWsdYmUaHetl
1x4pZkAep2cJHw5nmx+XaSkf0mn/H6lq0SENa1YgrWx8IXZs7iHDbWsiuG1JI5ltnSQXbnIkPG7fIyZu2SKEbiAhu24j
IOwAEHBuJmtw+iZAcYgmlXG1JbRwjCV+b9wkt26jJUBuNSRlbVckYm07JSltnyXDbnQlzm6uJuJu6id+b9UmrnBuJmsA
FnA5K41xAyorb9sqbW9gKUxwIyh/cB0n9G+FKGxvAifRbt4oeW70KTxu3SoUbwsqq28UK7Zunyx7brAtjW9pLehvQS4Y
b5AuGG+nLd1v7C0cb+csV3A5K40A7X01Lhh9BS15e9otSHueLH16fivCejQsTHneLXB5tC4YaysuGGsuLhRr8S3nbDAu
GG1+LhhubS1ibnQsuG3YK/BtxysBbWwpwWw/KKBr/CgVauwnLWnfJkZpXiXQaFQlWmfWJVhnWCW5ZkslJ2YsJORl4CTw
ZYkkrGVOJGhlVSPZZO4jrWTKI4lkfyNOY/ojLWOjIvdjnCKhY4Uii2PVImpkRiITZPMhJ2UkIKVlJh++ZNofUGQlHypj
hR7XYtEexmK7HzNi4B/JYoggmWMcILtikyFmYjIhjGIZIWZh3yFWYdghfGGkIY5hbiGuYaYiBmHUIh1hwiJCYfUirmHp
Is5hcyLkYRUjGl/9IuBfayKCXpMiS179Iqhe0yL2X3IjfF8II+VeWiOfXXgjFFz9IpNcOSKJW9IiLFw8IaRc4CGDXOYh
Kl2FIO9eZSF+XxYhMF+XIStfuCDCXp0gil4/IB5dfR+6XRYfLl3uHsBePB37XrYdRF8+HKpfOhwWXr0b317tG3VfYxs2
X0QalF8RGfVeoRnjXg8ZC11tGARcsxcWW6AWXVqKFbRZqRWdWS4VRVjpFYZYeBUiV2EUvlaNFKBWSRPMVdoTwVWlFFJV
1RSfVMgU31RqFL5TXxQTUrgTV1KNEsxTJRH5U+AQ9FSWEHhVEA/XVWsOZVVQDQVUqQyCU8QMAVMhC1pSKAqgUd8LIFIX
C6hRgwwZUNsMN1CKDJ9QJQ1tT3INyU7GDcVO5A5iTjMOYU4kDYVNuAxhTXcLsU2ECyBOBwsaTlgKY058CbZO7AlDT2UJ
LE/MCMRP+giyUHEIOVDEB7NQ0AcsULsG0VDOBoxQ3QYWUSMF31FyBS5RbgTrUOAE3VAjBXFPNgYQTx8Gdk6rBvxOkAeh
TkgIDk5dCKBOMQj1TeIJQk3ACaVNVgoWTPQKdEzUCf9MrgpuTMQK60z/C6tM6ww/TSkM2EzlDU9M9g4pTKUOkExkD4BM
QBB8S+kRIktlEL1KghAvShIQQUmWEHBJ2xFnSbESI0kUEwlJLRNRSLcTa0gqFA5H8RR3R+UU3Ue/FT1HbBWxRrMVuUbF
FWdGhxT3RjIVIEYUFPtF3BURRY4VI0VyFNpE6hTdQ/MUs0P/FB1DlBOmQnQTIEGUEjRA/hG2QDcRNEA2ENc/0xCmPx8Q
Xj7BEFQ+hQ+7Pq4Otz65DhE+ZA1TPmQL/z38C/Y9oQtdPd4LGz0nCuM85QpbPJQKITvXCtw7egv0Oy0MvjrnDRw6mA2s
OpguGAARn7wS0Z+eEq+fbRLMn3ITBJ9RE02fWxNjn34ThJ9wE6uffBO9n4sTup/YE5if+xOHoBsTbKBPEyagShMbn/wS
8J+8EtEACZ9QFAmfDRP6nusUJZ7UFDWe0hRBnuUUUp8sFD+fYRQhn1AUCQAFnsgUc57CFF6eVxRknmYUfJ7IFHMACZ4V
FJCeChSFnf0UiJ23FI+dnhS8nZYUxJ3LFOCd2xTTnhUUkAAHnMMVFJyrFQGcaBUlnHIVNJyRFUecvxVDnMMVFAAL2GgV
gdgFFTrXshU315YVBtcyFPDW3RUD10YVQddyFYnXzBW12DMV3dhoFeMAELjCKc64XimytxUqDbbZKlS2JiqatgIq07U0
Kve05ytktPkrkrXKK2a2RStItwErM7dFKu63qCqPuHAqPbjCKc4ACbJMLhiyFi1NssQsrLJ0LKyx/C0IsbItZLFNLaKx
KC36sS4uGAEc2GguGNhoGrPX2htL14wbatbCGw/WnxsZ1j0bd9XAG6jU3huP1CwbpdOUG5fTPxt702YbQ9NiGvLTjBrK
02YasNMcGs3S0Rqo0kAartGrGxjQ/Br/0GsbLc/uGx/PRhrwzpAaXM3JGgXNXBmmzS4ZTM0sGMLNNhhizVwYHs1cGB7N
XBgdzQ8Xb8zrFt7M3RXTzMoVcczsFQTNKhSizVIUB83XE3LOBhMAzlQSns8oEmnPexIV0CoSTdDDEmHRWRKF0dcSp9JV
EvnShhNu0pUUFdK4FFDTPxSE1BMUs9TEFKzVPhS91W0UktVnFDLU/BO71MwTQdTxEx7U0xLI1KESLNRuEl/URBJc1EUS
P9RrEj7UZxIH1EcRsdRYEZLUQxFK1FARN9Q5ENLUEhCd0+4Ql9PGEFHUBxAt1BgQS9RTEDLUaBAq1JQQTdTNEFDU4BA/
1P8QSdVbEDfVuBA91fgQU9YPEGnWTxBf1n8QUda0EFbW2xBn1zcQS9dWEEfXkxAi180P9dgWD9bYSg+f2DkPjNgvD1/Y
RA8W2BYO0tgADoLX+g4p2AUN9tgKDZzX6w2I19gNMtfmDP7XvQzL18YMldflDHTYFwwH2GULt9hoC7TYaApY2AIKgdfa
CqvX8QrO1+kK+teyCyrXYwtR1x8La9cRC6bW3QvJ1uoLj9bCC1/WlAuX1lQLq9Y4C9PWOgwQ1lQMT9YcDGvWSgyS1gUM
0dWnDSHVew1l1ScNpNTCDf7U2A4d1PkN/9UJDg3U5g5L1KoOXdSTDi7UHw4x09cORNOFDmzTFg540t0Oo9J2DsbR+Q7K
0Z4O8dEyD0TQUBAbz+kQXM9GEJDO1hCCzjUQNs3QECPNQxBXzK0QfcvyENnLXBD1ynoRUsnTEbLJoBHnyTER88hkEjLI
ERKOxzkS/8bVE33GphPfxukT8sbUFCvHAhRfxwMUpMbAFP7GrhVOxmoVs8W6FnnE8RcWxJAXksPkF+TDvxgVw94YkcN3
GL/DARkhwtAZrMJkGbzB8BomwZIah8GJGsXBHhtcwNcb9cDbHELAShySwAccib+UHMC/dRxvv5YcD7+pG3i/7hsmwIIa
nMCjGm3AwRpfwNwaGsD/Gh3BKBmcwWUZacGPGSLCDRi9wk8YA8KLF6vCwhdNws0W5MMtFt3DfhaCw8YWKcPCFgXDbRW8
w0oVvcMVFjbCkhaowgIXCcGbFzzBohfOwYQYOsElGHjAmxjSwIEYuMBOGOy/0xkcv10Zkb9rGZ+/vhmUwAgZ38APGjm/
dRrIvwAa/763G3y+bBv/vhAcn72+HVO9nR25vRseLLy+HkS8qB5+vDgeiLvwHr67Nh7SuwQe8rrrH1+6KSAouYMhPrmK
IW25MSGvuJYiVrh7Ivm4ESNnuDwkDLg1JLi39SVRuEQmDrh0J3m4UCiFuBEpMLfXKY237ym0uRApcLl7KLO5rCjouYwp
jLlIKjC5LSowt6oq9bcbK0u1sSuetUEsT7VeLMq0Xi0ftDstwLOpLhg=
"""

def project(x,y):
    # Keep the coast near 119 E centered. Compress only the distant Pacific.
    dx = np.maximum(x-135.,0.)
    return 640+15.5*(x-119.-dx+6.3*np.arcsinh(dx/6.3)),(52.-y)*13.6

@lru_cache(maxsize=1)
def terrain():
    data = np.frombuffer(base64.b64decode(COAST),dtype='>u2')
    mask = Image.new('L',(3*W,3*H))
    pen = ImageDraw.Draw(mask)
    i=0
    while i<len(data):
        n=int(data[i])
        xy=data[i+1:i+1+2*n].reshape(-1,2)/200.
        x,y=project(xy[:,0],xy[:,1]-5)
        pen.polygon(list(zip((3*x).tolist(),(3*y).tolist())),fill=255)
        i+=1+2*n
    mask=mask.resize((W,H),Image.Resampling.LANCZOS)
    land=np.asarray(mask)>127
    rng=np.random.default_rng(2025)
    def noise(scale):
        src=rng.standard_normal((round(H/scale),round(W/scale))).astype('f')
        return np.asarray(Image.fromarray(src).resize((W,H),Image.Resampling.BICUBIC))
    n=noise(78)*.56+noise(30)*.29+noise(9)*.16+noise(3)*.08
    fine=noise(1)*.045+noise(3)*.07
    gy,gx=np.gradient(np.abs(n))
    shade=np.clip(.9+.14*n+fine+1.65*gx+1.7*gy,.32,1.45)
    def blur(r):
        return np.asarray(mask.filter(ImageFilter.GaussianBlur(r)),dtype='f')/255
    rim=blur(4)+blur(14)+blur(54)
    grass=(np.array([46,104,88])+np.clip(n,-.7,1.3)[:,:,None]*[32,23,4])*shade[:,:,None]
    grass+=(1-blur(4))[:,:,None]*[63,70,39]
    water=np.array([6,21,36])+rim[:,:,None]*[7,36,43]+(n+fine)[:,:,None]*[3,6,9]
    water+=(np.maximum(0,np.cos(38*rim+1.9*n))**28*np.minimum(rim*6,1))[:,:,None]*[9,21,20]
    rgb=np.where(land[:,:,None],grass,water).clip(0,255).astype('uint8')
    field=.105*noise(15)+.058*noise(6)+.033*noise(2)
    return rgb,land,shade.ravel(),field

DAY = 86400.
ORIGIN = cma.utc(cma.START)

def day(t):
    return (cma.utc(t)-ORIGIN)/DAY

def stamp(d):
    return datetime.fromtimestamp(ORIGIN+d*DAY, timezone.utc)

def split_tracks():
    """Keep contiguous tropical stages. Never connect across a missing stage."""
    for tr in cma.TRACKS.values():
        segment=[]
        for t,p in zip(tr['times'],tr['points']):
            if 1<=p['grade']<=6:
                segment.append((day(t),p['lon'],p['lat'],p['grade'],p['wind_ms']))
            elif segment:
                yield tr, np.array(segment)
                segment=[]
        if segment:
            yield tr,np.array(segment)

class Clock:
    def __init__(self,key,tracks):
        start,end,duration=SCENES[key]
        self.lo,self.hi=day(start),day(end)
        self.duration=duration
        intervals=[]
        for _,a in tracks:
            x,y=max(a[0,0],self.lo),min(a[-1,0],self.hi)
            if x<y:
                intervals.append((x,y))
        merged=[]
        for x,y in sorted(intervals):
            if merged and x<=merged[-1][1]:
                merged[-1][1]=max(y,merged[-1][1])
            else:
                merged.append([x,y])
        self.ranges=merged
        dates=[self.lo]
        busy=[]
        for x,y in merged:
            if x>dates[-1]:
                dates.append(x)
                busy.append(False)
            dates.append(y)
            busy.append(True)
        if dates[-1]<self.hi:
            dates.append(self.hi)
            busy.append(False)
        self.dates=np.asarray(dates)
        self.active=np.asarray(busy,dtype=bool)
        lengths=np.diff(self.dates)
        if key=='1' and self.active.any():
            # All busy intervals share one speed. Overlapping storms share real dates.
            # A short tail after calm begins gives the last impact time to settle.
            gaps=np.where(self.active,np.inf,GAP_SECONDS)
            gaps[0]=max(gaps[0],.55)
            gaps[-1]=max(gaps[-1],1.35)
            low,high=0.,duration/lengths[self.active].sum()
            for _ in range(42):
                mid=(low+high)/2
                if np.minimum(lengths*mid,gaps).sum()<duration: low=mid
                else: high=mid
            secs=np.minimum(lengths*high,gaps)
        else:
            secs=lengths*duration/lengths.sum()
        self.times=np.r_[0.,np.cumsum(secs)]
        self.times[-1]=duration
    def at(self,seconds):
        return np.interp(seconds,self.times,self.dates)
    def when(self,date):
        return np.interp(date,self.dates,self.times)
    def skipping(self,t):
        i=max(0,min(len(self.active)-1,np.searchsorted(self.times,t,'right')-1))
        return (not self.active[i]) and (self.dates[i+1]-self.dates[i])>2 and self.times[i+1]-self.times[i]<1.4



def smooth(t,values,q):
    """Shape-preserving cubic interpolation through every observation."""
    dt=np.diff(t)
    slope=np.diff(values)/dt
    m=np.zeros_like(values)
    m[0],m[-1]=slope[0],slope[-1]
    a,b=slope[:-1],slope[1:]
    ok=(a*b)>0
    m[1:-1][ok]=2*a[ok]*b[ok]/(a[ok]+b[ok])
    i=(np.searchsorted(t,q,'right')-1).clip(0,len(dt)-1)
    u=((q-t[i])/dt[i]).clip(0,1)
    return (values[i]+(values[i+1]-values[i])*u*u*(3-2*u)
            +dt[i]*u*(1-u)*((1-u)*m[i]-u*m[i+1]))

class Track:
    def __init__(self,tr,a,clock):
        self.name=tr['name'].upper()
        self.key=tr['id']
        self.seed=sum((j+5)*ord(c) for j,c in enumerate(self.key))
        t,lon,lat,level,wind=a.T
        lo=max(clock.lo,t[0])
        hi=min(clock.hi,t[-1])
        start,stop=clock.when([lo,hi])
        self.start=start
        self.stop=stop
        # Extra samples also catch short island crossings between display frames.
        self.sec=np.unique(np.r_[np.linspace(start,stop,max(3,math.ceil((stop-start)*FPS*5)+1)),
                                 clock.when(t[(t>=lo)&(t<=hi)])])
        d=clock.at(self.sec)
        self.x,self.y=project(smooth(t,lon,d),smooth(t,lat,d))
        self.g=level[(np.searchsorted(t,d+1e-8,'right')-1).clip(0,len(t)-1)].astype(int)
        self.strength=smooth(t,level,d).clip(1,6)
        self.wind=smooth(t,wind,d)
        self.days = d
        self.last_day = hi
        self.prior = (lo-t[0])*(stop-start)/max(hi-lo,1e-6)
        # Faster choreography for the overview, the same data clock throughout.
        pace = 1.55 if clock.duration > 200 else 1.
        self.phase = np.r_[0.,np.cumsum(np.diff(self.sec)*pace*(.54+.119*self.strength[1:]))]
        self.phase += (self.seed % 360)*math.pi/180.
        strong = np.flatnonzero(self.strength>=3)
        self.gather = max(.055,self.sec[strong[0]]-start) if strong.size else 3.

    def pos(self,t):
        return float(np.interp(t,self.sec,self.x)),float(np.interp(t,self.sec,self.y))

class Surface:
    def __init__(self,tracks,clock):
        self.base,land,self.light,field=terrain()
        self.waves=[]
        self.hits=[]
        groups={}
        for tr in tracks:
            last=None
            for t,x,y,w,g in zip(tr.sec,tr.x,tr.y,tr.wind,tr.g):
                xx,yy=round(float(x)),round(float(y))
                if not (0<=xx<W and 0<=yy<H and land[yy,xx]):
                    last=None
                    continue
                if last and math.dist(last,(x,y))<18:
                    continue
                k=(g-1)/5
                if last is None:
                    self.hits.append((t,x,y,k))
                last=(x,y)
                radius=31+42*k+.45*w
                side=int(radius*1.55)+1
                l,b=max(0,xx-side),max(0,yy-side)
                v,u=np.nonzero(land[b:yy+side+1,l:xx+side+1])
                v+=b
                u+=l
                a=np.arctan2(v-y,u-x)
                r=np.hypot(u-x,v-y)/radius
                edge=1+field[v,u]+.062*np.sin(7*a+r*4)+.031*np.sin(19*a-5*r)
                z=r/edge.clip(.55,1.5)
                keep=z<1
                z=z[keep]
                idx=(v[keep]*W+u[keep]).astype('i')
                arrival=(t+RIPPLE*z**.88).astype('f')
                power=((.36+.51*k)*(1-.38*z)*np.minimum(1,(1-z)*4)).astype('f')
                groups.setdefault(tr.key,[]).append((idx,arrival,power))
        for waves in groups.values():
            ix,at,amp=[np.concatenate(c) for c in zip(*waves)]
            # One impact per storm per pixel. Distinct storms accumulate.
            order=np.lexsort((at,ix))
            take=order[np.r_[True,np.diff(ix[order])!=0]]
            at=at[take]
            self.waves.append((at.min(),at.max(),ix[take],at,amp[take],clock.at(at).astype('f')))
        self.waves.sort(key=lambda wave:wave[0])
        self.damage=np.zeros(W*H,'f')
        self.glow=np.zeros(W*H,'f')
        stops=[0,.18,.37,.58,.82,1.12,1.6]
        shades=[(171,159,98),(188,140,80),(163,96,56),(126,63,43),
                (91,45,37),(60,32,31),(35,22,26)]
        self.palette=np.array([np.interp(np.arange(161)*.01,stops,s) for s in zip(*shades)],'f').T

    def render(self,t,d):
        power=self.damage
        heat=self.glow
        power.fill(0)
        heat.fill(0)
        for lo,hi,ix,at,amp,when in self.waves:
            if lo>t:
                break
            if d-when.max()>8*HALF_LIFE:
                continue
            fade=np.exp2(-np.maximum(d-when,0)/HALF_LIFE)
            if t-hi>.30:
                power[ix]+=amp*fade
            else:
                age=t-at
                power[ix]+=amp*fade*(age*15).clip(0,1)
                front=(1-np.abs(age-.035)/.052).clip(0,1)**2
                tail=(1-np.abs(age-.074)/.18).clip(0,1)**2
                heat[ix]+=(front+.7*tail)*(age>=0)*np.minimum(1,amp*7)
        rgb=self.base.reshape(-1,3).copy()
        j=np.flatnonzero(power>.005)
        a=power[j]
        paint=self.palette[np.minimum(160,(100*a).astype('i'))]*self.light[j,None]
        mix=np.minimum(a*3.9,1)[:,None]
        rgb[j]=np.minimum(255,rgb[j]*(1-mix)+paint*mix)
        j=np.flatnonzero(heat>.005)
        glow=heat[j,None]
        rgb[j]=np.minimum(255,rgb[j]+glow*[278,116,49]+glow**3*[8,40,38])
        # An atmospheric shock ring may cross water. Scars stay on land.
        for at,x,y,k in self.hits:
            age=t-at
            if not 0<=age<.92:
                continue
            u=age/.92
            radius=(54+70*k)*(1-(1-u)**2)
            b=150
            x0,y0=max(0,int(x)-b),max(0,int(y)-b)
            x1,y1=min(W,int(x)+b),min(H,int(y)+b)
            yy,xx=np.ogrid[y0:y1,x0:x1]
            dist=np.hypot(xx-x,yy-y)
            burst=np.exp(-dist**2/(2*(16+24*k)**2))*math.exp(-10*u)
            ring=np.exp(-((dist-radius)/(1.7+3*u))**2)
            aura=np.exp(-((dist-radius)/14)**2)
            light=(1-u)**1.5*(.65+.55*k)*(2*burst+.64*ring+.36*aura)
            region=rgb.reshape(H,W,3)[y0:y1,x0:x1]
            region[:]=np.minimum(255,region+light[:,:,None]*[214,121,69])
        return Image.fromarray(rgb.reshape(H,W,3))


@lru_cache(maxsize=16)
def font(size):
    for name in ('consolab.ttf','DejaVuSansMono-Bold.ttf','Menlo.ttc'):
        try:
            return ImageFont.truetype(name,size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)

# Style controls. These change the gesture of the particles, never the track.
BREATH = 0.105           # local variation in cloud-band radius
DRIFT = 1.0              # dispersion of the outer dust
TRAIL_DAYS = 17.0        # historical days, including compressed gaps
CLOUD_LIGHT = 1.0        # brightness of the particle layer
PARTICLES = 10500        # per mature storm, generated lazily
SIZES = np.array([44.,54.,66.,80.,96.,113.])
TINTS = np.array(COLORS, dtype='f')


def ease(x):
    u = np.clip(x, 0., 1.)
    return u*u*(3.-2.*u)


def tint(g):
    """Linear transition between the six Jade colours."""
    k = np.clip(g-1., 0., 5.)
    i = np.minimum(4, np.asarray(k, dtype='i'))
    return TINTS[i] + np.expand_dims(k-i, -1)*(TINTS[i+1]-TINTS[i])


def add_patch(im, light, x0, y0):
    """Clip the light layer at the viewport, including storms near the date line."""
    x1, y1 = x0+light.width, y0+light.height
    box = max(0,x0), max(0,y0), min(W,x1), min(H,y1)
    if box[2] <= box[0] or box[3] <= box[1]:
        return
    if box != (x0,y0,x1,y1):
        light = light.crop((box[0]-x0,box[1]-y0,box[2]-x0,box[3]-y0))
    im.paste(ImageChops.add(im.crop(box), light), box)


def scatter(x, y, side):
    """Subpixel weights prevent slow-moving particles from jumping between pixels."""
    ix, iy = x.astype('i'), y.astype('i')
    u, v = x-ix, y-iy
    p = iy*side+ix
    return (np.concatenate((p,p+1,p+side,p+side+1)),
            np.concatenate(((1-u)*(1-v),u*(1-v),(1-u)*v,u*v)))


@lru_cache(maxsize=10)
def particles(seed):
    """Persistent particle identities make pausing, replay and seeking deterministic."""
    rng = np.random.default_rng(seed)
    n = PARTICLES
    def rand():
        return rng.random(n, dtype='f')
    def normal():
        return rng.standard_normal(n, dtype='f')

    arm = rng.choice(5, n, p=[.30,.17,.23,.18,.12]).astype('f')
    layer = rand()
    dust = (layer > .72).astype('f')
    core = layer < .053
    r = (.078+.97*rng.beta(1.37,1.81,n)).astype('f')
    r[core] = .093+.045*rand()[core]
    # Broken strands inside each band, with a scattering of loose satellites.
    strand = np.sign(normal())*(.05+.07*r)
    offset = strand+normal()*(.032+.083*r+DRIFT*.55*dust)
    offset[core] = 6.283*rand()[core]
    angle = arm*1.256637+4.65*np.log1p(2.36*r)+offset
    energy = (.29+2.2*rand()**5)*(1.-.47*r)*(1.-.15*dust)
    return arm,r,angle,normal(),normal(),rand()*6.283,rand(),energy,dust


def swirl(im, tr, t, day_now, inland):
    """Render independent bands around a centre on the interpolated CMA track."""
    end = min(t, tr.stop)
    x,y = tr.pos(end)
    index = max(0, np.searchsorted(tr.sec,end,'right')-1)
    grade = int(tr.g[index])
    g = float(np.interp(end,tr.sec,tr.strength))
    age = t-tr.start
    life = tr.stop-tr.start
    # Formation runs while the centre is moving. No pause or new track samples.
    gather = min(2.05, .28*life, tr.gather)
    opening = (age+tr.prior)/max(gather,.015)
    release = max(0.,t-tr.stop)
    dying = float(ease(max(release/.97, (day_now-tr.last_day)/1.36)))
    if dying >= 1:
        return x,y,grade,0
    phase = float(np.interp(end,tr.sec,tr.phase)) + release*.58
    arm,r,angle,sx,sy,f,rank,energy,dust = particles(tr.seed)
    formed = ease((opening-.23*r)/.86)
    order = formed*(1.-dying)
    # Pulse phases differ by band, distance and time. Inward flow turns into
    # differential rotation and a travelling radial wave, not a global zoom.
    beat = arm*2.19+tr.seed*.017
    pulse = (.61*np.sin(2.55*age-5.2*r+beat)
             +.34*np.sin(1.61*age+3.6*r+arm)
             +.22*np.cos(.96*age+2.1*beat))
    radius = float(np.interp(g,np.arange(1,7),SIZES))
    local = r + .024*np.sin(1.82*age+f)*(.34+r) + .018*dust*np.cos(f+age)
    radial = radius*local*(1+BREATH*pulse+.045*np.sin(f+age*1.47))
    # Screen y grows down. Decreasing polar angle gives counterclockwise spin.
    theta = (angle-phase+.24*np.sin(.71*phase+beat+4.1*r)
             +.13*np.sin(9*r+arm*3.1+.95*age)
             +.075*np.sin(19*r+beat-1.04*age)
             +.18*(r-.4)*np.sin(phase*.45+arm)
             +.12*np.sin(f+2.21*age)+.52*dust*np.sin(f+.84*age))
    theta -= (1-r)**3*(.18*phase+.19*np.sin(1.3*age+f))
    # Loose particles orbit at different rates, then join and leave the arms.
    free = (1-order)*(34.+19.*r)*DRIFT + (1-ease((g-1)/1.9))*2.6
    phi = (.72+.14*np.cos(f))*age+formed*.59
    cp,sp = np.cos(phi), np.sin(phi)
    dx = radial*np.cos(theta)+free*(sx*cp+sy*sp)
    dy = radial*np.sin(theta)+free*(-sx*sp+sy*cp)
    visibility = float(np.interp(g,[1,2,3,4,5,6],[.17,.26,.4,.59,.79,1.]))
    density = ease((visibility+(1-formed)*.54-rank)*22)
    twinkle = .78+.24*np.cos(f+2.93*age)
    ragged = .83+.17*np.cos(15*r+beat-1.31*age)
    w = energy*density*twinkle*ragged*(.7+.44*order)
    w *= (.22+.78*ease(opening*2.9))*(1-dying)**1.4*CLOUD_LIGHT
    w *= .88+.12*np.sin(beat-1.84*age+2*r)
    # Thin out the cloud canopy on land to reveal the spreading ember front.
    w *= 1.-.56*inland[int(y),int(x)]
    side = int(max(radius*1.32,122-56*float(ease(opening))+69*dying))+5
    left,top = int(x)-side, int(y)-side
    width = 2*side
    near = np.maximum(np.abs(dx),np.abs(dy))
    w *= ease((side-3-near)/16)
    ok = w > .001
    ind, frac = scatter(dx[ok]+(x-left), .965*dy[ok]+(y-top), width)
    mass = np.bincount(ind,frac*np.tile(w[ok],4),minlength=width**2)
    mass = mass.reshape(width,width).astype('f')
    dots = Image.fromarray((255*(1.-np.exp(-mass*1.44))).astype('uint8'))
    soft = dots.filter(ImageFilter.GaussianBlur(1.8))
    fog = dots.filter(ImageFilter.GaussianBlur(8.5))
    # Keep single bright flecks against dimmer, transparent vapour.
    lum = (np.asarray(dots,dtype='f')*1.03 + np.asarray(soft,dtype='f')*.66
           + np.asarray(fog,dtype='f')*.97)
    eye = ease((g-2.4)/1.5)*ease(opening)*(1.-dying)
    if eye>0:
        m = int(.13*radius)+2
        yy,xx = np.ogrid[-m:m+1,-m:m+1]
        dist = np.hypot(yy+(top+side-y),xx+(left+side-x))
        lum[side-m:side+m+1,side-m:side+m+1] *= 1.-eye*(1-ease((dist/radius-.046)/.039))
    # Roll off bright highlights to avoid a solid white disc in small systems.
    lum = np.minimum(255, lum*.73).astype('uint8')
    scale = np.arange(256,dtype='f')[:,None]/255.
    hue = tint(g)
    table = (scale*1.35*hue + scale**3*.50*(270-hue*.76)).clip(0,255)
    layer = Image.fromarray(lum)
    layer.putpalette(table.astype('uint8').tobytes())
    add_patch(im,layer.convert('RGB'),left,top)
    return x,y,grade,radius


@lru_cache(maxsize=12)
def ribbon(tr):
    """Sample by arc length so fast paths remain continuous and slow bends stay fine."""
    rng = np.random.default_rng(tr.seed+928)
    arc = np.r_[0.,np.cumsum(np.hypot(np.diff(tr.x),np.diff(tr.y)))]
    q = np.linspace(0,arc[-1],max(4,int(arc[-1]*3.4)+2))
    x,y,days,g = [np.interp(q,arc,z) for z in (tr.x,tr.y,tr.days,tr.strength)]
    angle = np.arctan2(np.gradient(y),np.gradient(x))
    return (x,y,days,tint(g),-np.sin(angle),np.cos(angle),
            rng.normal(0.,1.,len(q)).clip(-3,3),rng.random(len(q))**4,q)


def wake(im, tr, day_now, sea):
    """An ocean-only light thread plus dust. Its clock is in historical days."""
    x,y,days,colors,nx,ny,dust,shine,arc = ribbon(tr)
    a,b = np.searchsorted(days,[day_now-TRAIL_DAYS,day_now],side='right')
    if b-a < 2:
        return
    x,y,days,colors,nx,ny,dust,shine,arc = [
        z[a:b] for z in (x,y,days,colors,nx,ny,dust,shine,arc)]
    age = day_now-days
    fade = (1-ease(age/TRAIL_DAYS))**1.45*np.exp(-age/15.5)*ease(age/.32)
    if fade.max()<.008:
        return
    left,top = max(0,int(x.min())-31),max(0,int(y.min())-31)
    right,bottom = min(W,int(x.max())+32),min(H,int(y.max())+32)
    width,height = right-left,bottom-top
    drift = np.sin(arc*.057+age*1.33)
    gap = (1.6+age*.42)*(.95+.36*drift)
    scatter_d = dust*(1.9+age*.67)+drift*2.
    off = np.concatenate((np.zeros_like(x),gap,-gap,scatter_d))
    w = np.concatenate((fade*.34,fade*.067,fade*.049,fade*shine*.68))
    xx = np.tile(x-left,4)+np.tile(nx,4)*off
    yy = np.tile(y-top,4)+np.tile(ny,4)*off
    valid = (xx>=0)&(xx<width-1)&(yy>=0)&(yy<height-1)
    inds,fractions = scatter(xx[valid],yy[valid],width)
    values = (np.tile(colors,(4,1))*w[:,None])[valid]
    channels = [np.bincount(inds, fractions*np.tile(c,4),minlength=width*height)
                for c in values.T]
    rgb = np.empty((height,width,3),'uint8')
    for channel, values in enumerate(channels):
        rgb[:,:,channel] = np.minimum(values.reshape(height,width),220)
    streak = Image.fromarray(rgb)
    halo = streak.reduce(2).filter(ImageFilter.GaussianBlur(1.55))
    halo = halo.resize(streak.size,Image.Resampling.BILINEAR)
    light = ImageChops.add(streak,ImageChops.add(halo,halo,1.18))
    light = ImageChops.multiply(light,sea.crop((left,top,right,bottom)))
    add_patch(im,light,left,top)


def shore_light(im, hits, t, rim):
    """Short local amber reflection before contact, then a fading afterglow."""
    for at,x,y,k in hits:
        dt = t-at
        if not -.67 < dt < 1.22:
            continue
        l,u = max(0,int(x)-108),max(0,int(y)-108)
        r,b = min(W,int(x)+109),min(H,int(y)+109)
        yy,xx = np.ogrid[u:b,l:r]
        falloff = np.exp(-((xx-x)**2+(yy-y)**2)/(2*(23+21*k)**2))
        power = ease(1+dt/.67)*(1-ease(dt/1.22))*(.48+.66*k)
        light = rim[u:b,l:r]*falloff*power*(.83+.17*math.cos(12*dt))
        glow = np.minimum(255, light[:,:,None]*[251,136,48]).astype('uint8')
        add_patch(im, Image.fromarray(glow),l,u)



def sparks(im,hits,t):
    draw=ImageDraw.Draw(im,'RGBA')
    for at,x,y,k in hits:
        u=(t-at)/.78
        if not 0<=u<1:
            continue
        count=int(24+53*k)
        for i in range(count):
            angle=i*2.39996+at+.21*u
            d=(18+(i*43%79))*(1-(1-u)**2)*(.67+.6*k)
            cx,cy=math.cos(angle),math.sin(angle)
            tip=x+d*cx,y+d*cy+11*u*u
            tint=(255,173+(17*i)%74,114,round(244*(1-u)**1.6))
            draw.line((tip[0]-cx*6*(1-u),tip[1]-cy*6*(1-u),*tip),fill=tint,width=1)

class Scene:
    def __init__(self,key="1"):
        raw=list(split_tracks())
        self.clock=Clock(key,raw)
        self.tracks=[Track(tr,a,self.clock) for tr,a in raw
                     if len(a)>1 and a[0,0]<self.clock.hi and a[-1,0]>self.clock.lo]
        self.surface=Surface(self.tracks,self.clock)
        self.length=self.clock.duration
        coast=Image.fromarray(terrain()[1].astype('uint8')*255)
        self.sea=ImageChops.invert(coast).convert('RGB')
        self.inland=np.asarray(coast.filter(ImageFilter.GaussianBlur(14)),dtype='f')/255
        self.rim=np.abs(np.asarray(coast,dtype='f')-
                        np.asarray(coast.filter(ImageFilter.GaussianBlur(2)),dtype='f'))/120.
        self.shade=Image.new('RGBA',(W,102))
        pen=ImageDraw.Draw(self.shade)
        for i in range(102):
            pen.line((0,i,W,i),fill=(1,9,22,int(222*math.sin(i/102*1.57)**2)))
        if key=="1":
            assert {tr.key for tr in self.tracks}==set(cma.TRACKS)

    def frame(self,t,labels=True):
        t=min(max(0.,float(t)),self.length)
        d=min(self.clock.at(t),self.clock.hi-1/DAY)
        im=self.surface.render(t,d)
        visible = [tr for tr in self.tracks
                   if tr.start <= t and d-tr.last_day < TRAIL_DAYS]
        for tr in visible:
            wake(im,tr,d,self.sea)
        shore_light(im,self.surface.hits,t,self.rim)
        tags=[]
        for tr in visible:
            if t > tr.stop+.97 or d-tr.last_day > 1.36:
                continue
            x,y,g,r=swirl(im,tr,t,d,self.inland)
            if t <= tr.stop:
                tags.append((x,y,g,r,tr.name))
        sparks(im,self.surface.hits,t)
        draw=ImageDraw.Draw(im,'RGBA')
        if labels:
            blocks=[]
            for x,y,g,r,name in tags:
                text=f'{name}  {g}'
                w=round(draw.textlength(text,font=font(13)))+22
                l=min(max(8,int(x+r*.65)),W-w-8)
                top=min(max(8,int(y-.68*r-27)),H-132)
                for _ in range(7):
                    if not any(abs(top-z)<25 and a<l+w and l<b for a,b,z in blocks):
                        break
                    top=top+26 if top<H-158 else max(8,top-80)
                blocks.append((l,l+w,top))
                draw.rounded_rectangle((l,top,l+w,top+22),radius=4,fill=(2,11,24,192))
                draw.text((l+11,top+11),text,anchor='lm',fill=COLORS[g-1],font=font(13))
        im.paste(self.shade,(0,H-102),self.shade)
        draw=ImageDraw.Draw(im,'RGBA')
        date=stamp(d).strftime('%Y.%m.%d')
        draw.text((32,H-50),date,font=font(30),anchor='lm',fill='#f2fcfa')
        draw.text((226,H-48),'UTC',font=font(14),anchor='lm',fill='#a3cacc')
        if self.clock.skipping(t):
            draw.text((268,H-48),'>>',font=font(15),anchor='lm',fill='#f5c58b')
        if labels:
            draw.text((W/2,H-48),'T H E   L A N D   R E M E M B E R S',anchor='mm',
                      font=font(15),fill='#e2f1ef')
            draw.text((W-303,H-48),'CMA',anchor='lm',font=font(15),fill='#c1e0e5')
            for i,c in enumerate(COLORS):
                x=W-244+38*i
                draw.ellipse((x-5,H-53,x+5,H-43),fill=c)
                draw.text((x+9,H-48),str(i+1),font=font(14),anchor='lm',fill='#e8f6f4')
        draw.line((32,H-20,W-32,H-20),fill=(132,180,191,88),width=2)
        draw.line((32,H-20,32+(W-64)*t/self.length,H-20),fill='#a1d4c9',width=2)
        return im


def play(scene,labels,start_paused=False):
    import tkinter as tk
    from PIL import ImageTk
    root=tk.Tk()
    root.title("The Land Remembers II")
    root.configure(bg="black")
    scale=min(1,root.winfo_screenwidth()*.92/W,root.winfo_screenheight()*.84/H)
    root.geometry(f"{round(W*scale)}x{round(H*scale)}")
    view=tk.Label(root,bg="black",bd=0,highlightthickness=0)
    view.pack(fill="both",expand=True)
    t=0.
    paused=start_paused
    full=False
    last=None
    previous=None
    def press(event):
        nonlocal scene,paused,t,labels,last,full,previous
        k=event.keysym.lower()
        if k in SCENES:
            scene=Scene(k)
            t=0.
            paused=False
        elif k=="r":
            t=0.
            paused=False
        elif k=="space":
            if t>=scene.length:
                t=0.
                paused=False
            else:
                paused=not paused
        elif k=="h":
            labels=not labels
        elif k=="f":
            full=not full
            root.attributes("-fullscreen",full)
            root.configure(cursor="none" if full else "")
        elif k in ("left","right"):
            t=np.clip(t+(1 if k=="right" else -1),0,scene.length)
        elif k=="escape":
            root.destroy()
            return
        previous=None
        last=None
    def draw():
        nonlocal t,last,paused,previous
        start=time.perf_counter()
        if last is not None and not paused:
            t=min(scene.length,t+start-last)
        if t>=scene.length:
            paused=True
        last=start
        scale=min(view.winfo_width()/W,view.winfo_height()/H)
        size=max(1,round(W*scale)),max(1,round(H*scale))
        if previous!=(t,size,labels):
            frame=scene.frame(t,labels)
            if size!=frame.size:
                frame=frame.resize(size,Image.Resampling.BILINEAR)
            view.photo=ImageTk.PhotoImage(frame)
            view.configure(image=view.photo)
            previous=t,size,labels
        root.after(max(1,round(1000*(1/30-time.perf_counter()+start))),draw)
    root.bind('<KeyPress>',press)
    root.after(60,draw)
    root.mainloop()

def render(scene,path,labels):
    import imageio_ffmpeg as ff
    count=round(scene.length*FPS)
    stream=ff.write_frames(str(path),(W,H),fps=FPS,codec='libx264',
                           pix_fmt_in='rgb24',pix_fmt_out='yuv420p',
                           quality=None,macro_block_size=1,output_params=['-crf','16','-preset','fast',
                                                       '-movflags','+faststart'])
    stream.send(None)
    try:
        for i in range(count):
            if i%(5*FPS)==0:
                print(f"Rendering {i}/{count}",flush=True)
            stream.send(scene.frame(i/FPS,labels).tobytes())
    finally:
        stream.close()
    if ff.count_frames_and_secs(str(path))[0] != count:
        raise RuntimeError("Incomplete MP4. Check disk space and the FFmpeg output.")
    print(f"Saved {count} frames at {FPS} fps to {path}")

def package():
    path=ROOT/'Jade_Undertow.zip'
    with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name in ('land_v2.py','cma_typhoons.py','Play.cmd','Export.cmd','Music.cmd',
                     'play.py','typhoon_music.py','music_player.py','score_cache.py',
                     'requirements.txt','README.txt'):
            z.write(ROOT/name, 'Jade_Undertow/'+name)
        for file in (ROOT/'ready').glob('*'):
            if file.is_file() and file.suffix in ('.flac','.json','.csv'):
                z.write(file,'Jade_Undertow/ready/'+file.name)
    print('Created',path)

def check(scene):
    ids=set()
    for tr in scene.tracks:
        assert np.all(np.diff(tr.sec)>0)
        assert np.all((tr.x>=0)&(tr.x<W)&(tr.y>=0)&(tr.y<H))
        if math.ceil(tr.start*FPS)<=math.floor(tr.stop*FPS):
            ids.add(tr.key)
    assert len(ids)==len(set(tr.key for tr in scene.tracks))
    times=[0.,scene.length-.001,scene.tracks[0].start+.15]
    if scene.surface.hits:
        times.append(scene.surface.hits[0][0]+.12)
    for t in times:
        assert scene.frame(t).size==(W,H)
    print(len(ids),'storms;',len(scene.surface.hits),'map contacts;',
          round(scene.length*FPS),'frames;',scene.length,'seconds')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description='The Land Remembers II')
    cli.add_argument('--scene',choices=list(SCENES),default='1')
    cli.add_argument('--clean',action='store_true')
    cli.add_argument('--paused',action='store_true', help='Wait for Space before playing')
    modes=cli.add_mutually_exclusive_group()
    modes.add_argument('--export',type=Path,metavar='OUTPUT.mp4')
    modes.add_argument('--check',action='store_true')
    modes.add_argument('--zip',action='store_true')
    args=cli.parse_args()
    if args.zip:
        package()
    else:
        scene=Scene(args.scene)
        if args.check:
            check(scene)
        elif args.export:
            if args.export.exists() or args.export.suffix.lower()!='.mp4':
                cli.error('Choose a new .mp4 output path.')
            render(scene,args.export,not args.clean)
        else:
            play(scene,not args.clean,args.paused)
