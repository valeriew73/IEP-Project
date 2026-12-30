"""把真实轨迹转为可重复渲染的艺术冲击。每次采样只使用当前及过去的事件。"""
import math
import numpy as np
from PIL import Image
import cma_super_typhoons_2015_2025 as cma
from terrain import project, noise
from settings import (ROOT, WIDTH as W, HEIGHT as H, RECOVERY_DAYS, SPREAD_DAYS,
                      RADIUS_SCALE, DAMAGE_GAIN)

DAY = 86400

def contacts(track, box, mask, start, end):
    """沿相邻有效观测点细分采样。碰触简化陆地时起波，长距离过陆时补充波源。"""
    scale = W / (box[2] - box[0])
    prev = last = None
    for t, p in zip(track['times'], track['points']):
        if not 1 <= p['grade'] <= 6:
            prev = last = None
            continue
        x,y = project(p['lon'], p['lat'], box)
        wind = p['wind_ms'] or 0.
        x0,y0,w0,t0 = prev or (x,y,wind,t)
        steps = max(1, math.ceil(math.hypot(x-x0,y-y0)/2))
        for i in range(1,steps+1):
            q = i/steps
            xx, yy = round(x0+(x-x0)*q), round(y0+(y-y0)*q)
            ww, tt = w0+(wind-w0)*q, t0+(t-t0)*q
            if not (start <= tt < end and 0 <= xx < W and 0 <= yy < H
                    and ww >= 15 and mask[yy,xx]):
                last = None
                continue
            if last is None or math.dist(last,(xx,yy)) >= scale*1.05:
                yield xx, yy, ww, (tt-start)/DAY, math.atan2(y-y0,x-x0)
                last = xx, yy
        prev = x,y,wind,t

class Memory:
    def __init__(self, view, box, start, end, base):
        self.mask = np.array(Image.open(ROOT/(view+'_mask.png'))) >= 128
        self.green = np.asarray(base).reshape(-1,3)
        self.light = np.clip(.43+self.green[:,1].astype('f')*.0047,.55,1.6)
        rng = np.random.default_rng(740)
        scale = W/(box[2]-box[0])
        field = sum(amp*noise(rng,H,W,scale*size) for amp,size in
                    ((.103,.79),(.065,.36),(.041,.16),(.023,.064),(.012,.036)))
        self.events = []
        for tr in cma.TRACKS.values():
            if tr['times'][-1]<start or tr['times'][0]>=end:
                continue
            waves = []
            for x,y,w,d,a in contacts(tr,box,self.mask,start,end):
                radius = (1.48+.045*w)*RADIUS_SCALE*scale
                size = int(1.65*radius)+1
                left, top = max(0,x-size), max(0,y-size)
                yy,xx = np.nonzero(self.mask[top:y+size+1,left:x+size+1])
                xx += left
                yy += top
                angle = np.arctan2(yy-y,xx-x)
                r = np.hypot(yy-y,xx-x)/radius
                # 受传播方向、连续噪声和分叉扰动影响的波前
                offset = (.14*np.cos(angle-a) + .055*np.sin(7*angle+4*r+a)
                          + .03*np.sin(17*angle-r*6) + field[yy,xx])
                dist = r/np.clip(1+offset,.50,1.56)
                keep = dist<1
                u = dist[keep]
                idx = (yy[keep]*W+xx[keep]).astype('i')
                arrival = (d+SPREAD_DAYS*u**.94).astype('f')
                amount = ((.295+.0082*w)*DAMAGE_GAIN*(1-.42*u)
                          *np.clip((1-u)*3.8,0,1)).astype('f')
                waves.append((idx,arrival,amount))
            if waves:
                # 同场台风同一像素仅保留最早抵达的一次冲击，避免按帧重复叠色
                idx,arrival,amount = [np.concatenate(v) for v in zip(*waves)]
                order = np.lexsort((arrival,idx))
                keep = order[np.r_[True,np.diff(idx[order])!=0]]
                self.events.append((tr['name'],idx[keep],arrival[keep],amount[keep]))
        self.events.sort(key=lambda ev: ev[2].min())
        self.damage = np.zeros(W*H,'f')
        self.flame = np.zeros(W*H,'f')
        self.last_day = None
        # 轻微泛黄、枯草、锈棕、深栗、炭黑
        stops = [.0,.16,.32,.5,.68,.94,1.26,1.65]
        shades = [(157,154,54),(187,146,55),(188,113,42),(148,75,32),
                  (116,54,28),(81,34,25),(48,21,22),(28,17,20)]
        self.lut = np.array([np.interp(np.arange(166)*.01,stops,c)
                             for c in zip(*shades)],'f').T

    def sample(self, day):
        """以历史天数计算，暂停、倒带、掉帧都不会改变同一时刻的结果。"""
        if day == self.last_day:
            return
        self.last_day = day
        self.flame.fill(0)
        self.damage.fill(0)
        for name,idx,arrival,amount in self.events:
            if day < arrival.min():
                break
            if day-arrival.max() > 9*RECOVERY_DAYS:
                continue
            age = day-arrival
            self.damage[idx] += amount*np.clip(age*5,0,1)*np.exp2(-np.maximum(0,age)/RECOVERY_DAYS)
            if age.min()<1.5:
                front = np.clip(1-np.abs(age-.12)/.37,0,1)**3
                tail = np.clip(1-np.abs(age-.32)/1.02,0,1)**2
                flicker = .84+.16*np.sin(idx.astype('f')*.044+day*7)
                self.flame[idx] += (front+tail*.57)*flicker*np.minimum(1,amount*6)*(age>=0)

    def paint(self, day):
        self.sample(day)
        rgb = self.green.copy()
        idx = np.flatnonzero(self.damage>.003)
        amt = self.damage[idx]
        brown = self.lut[np.minimum(165,(amt*100).astype('i'))]*self.light[idx,None]
        alpha = np.minimum(1, amt*3.7)[:,None]
        rgb[idx] = np.minimum(255,rgb[idx]*(1-alpha)+brown*alpha)
        hot = np.flatnonzero(self.flame>.01)
        fire = self.flame[hot,None]
        rgb[hot] = np.minimum(255,rgb[hot]+fire*[315,85,6]+fire**3*[14,55,68])
        return Image.fromarray(rgb.reshape(H,W,3))
