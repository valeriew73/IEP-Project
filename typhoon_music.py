"""Jade Breath | score derived from the same CMA data and clock as land_v2.
Use --help for the player, WAV, cue sheet and export options.
No audio samples, preset sequences, external music, or network access.
"""
import argparse
import csv
import math
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
import land_v2 as film

# Musical choices. The observations control the notes, onset times and dynamics.
SR = 48000                       # 1,000 audio samples per 48 fps video frame
AIR = .91                        # glass grains
CLOUD = 0.82                     # sustained, moving overtones
LOW = 1.0                        # pressure bass
PULSE = 1.0                      # track-speed percussion
IMPACT = .87                     # grade 4 / peak wind / optional shoreline
MEMORY_DAYS = 17.0               # match the visual wake
PAN_WIDTH = 0.82
DRIVE = 1.60                     # fixed across all four scenes
ROOT_HZ = 73.4162                # D2
SCALE = np.array([0, 2, 3, 5, 7, 10, 12, 14, 15, 17, 19, 22, 24])
TAU = math.tau
NAMES = ('cloud', 'pulse', 'grains', 'impact')


def ramp(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3.-2.*x)


def stereo(buf, sample, sound, pan):
    """Equal power pan. Clip a note at a scene boundary without moving it."""
    left = max(0, -sample)
    right = min(len(sound), len(buf)-sample)
    if right <= left:
        return
    a = (np.clip(pan, -1, 1)+1.)*math.pi/4.
    if np.ndim(a):
        a = a[left:right]
    y = sound[left:right]
    out = buf[sample+left:sample+right]
    out[:,0] += y*np.cos(a)
    out[:,1] += y*np.sin(a)


def elapsed(n):
    return np.arange(n,dtype='f')/SR


def phasor(freq):
    return np.cumsum(freq, dtype='d')*(TAU/SR)


def controls(tr):
    """Use actual UTC intervals, including changes in observation spacing."""
    raw = film.cma.TRACKS[tr.key]
    days = (np.asarray(raw['times'])-film.ORIGIN)/film.DAY
    def read(name):
        return np.interp(tr.days, days, [p[name] for p in raw['points']])
    lat,lon,pressure = read('lat'),read('lon'),read('pressure_hpa')
    # Translation speed, in km/h. Compute between observations, not display frames.
    xy = np.radians([[p['lat'], p['lon']] for p in raw['points']])
    a,b = np.diff(xy,axis=0).T
    h = np.sin(a/2)**2+np.cos(xy[:-1,0])*np.cos(xy[1:,0])*np.sin(b/2)**2
    km = 12742*np.arcsin(np.sqrt(h.clip(0,1)))
    speed = np.interp(tr.days,(days[1:]+days[:-1])/2,km/(24*np.diff(days)))
    wind = ((tr.wind-13.)/62.).clip(0.,1.)
    depth = ((1008.-pressure)/118.).clip(0.,1.)
    # Intensification over the last 24 historical hours, even during a fast scene.
    before = np.interp(tr.days-1, days, [p['wind_ms'] for p in raw['points']])
    rise = ((tr.wind-before)/29.).clip(0.,1.)
    pan = PAN_WIDTH*np.tanh((lon-129.)/19.)
    pace = np.clip(speed/52., 0., 1.)
    grade = (tr.strength-1.)/5.
    # A storm's initial latitude and longitude select its register and timbre.
    origin = raw['points'][0]
    index = np.clip(np.floor((lat-3.)/3.6)+int(origin['lon']*10)%3,0,len(SCALE)-1).astype(int)
    notes = ROOT_HZ*2**(SCALE[index]/12)
    return lat,lon,pressure,speed,wind,depth,rise,pan,pace,grade,notes


def voice(scene, tr, parts, marks, contacts):
    lat,lon,pressure,speed,wind,depth,rise,pan,pace,grade,notes = controls(tr)
    first = int(round(tr.start*SR))
    stop = int(round(tr.stop*SR))
    # Time-domain envelope lengths are capped for human hearing. Decay itself
    # follows the historical clock, so old storms vanish in a compressed gap.
    last = min(len(parts['cloud']),stop+int(3.2*SR),
               round(scene.clock.when(tr.last_day+MEMORY_DAYS)*SR))
    n = last-first
    if n<=0:
        return
    t = elapsed(n)
    sec = tr.sec-tr.start
    length = tr.stop-tr.start
    def smooth(z):
        return np.interp(t,sec,z).astype('f')
    gap = scene.clock.at(t.astype('d')+tr.start)-tr.last_day
    memory = (1-ramp(gap/MEMORY_DAYS)).astype('f')
    def decay_after(end):
        return memory*(1-ramp((t-length)/end))
    # A repeatable seed for microtexture only. No free-running backing track.
    seed = int(film.cma.TRACKS[tr.key]['times'][0]) ^ int(lon[0]*1000) ^ int(lat[0]*10000)
    rng = np.random.default_rng(seed)
    w,g,d,r,p = map(smooth,(wind,grade,depth,rise,pan))
    attack = ramp(t/min(.22,.18*length+.001))
    tail = decay_after(3.2)
    voiced = attack*tail
    # Keep the cloud anchored while the glass notes trace changes in latitude.
    pitch = notes[0]*(1+.009*r+.006*g)
    motion = phasor(smooth(.26+.34*grade+.21*pace))
    rate = 1.03+1.48*pace+.75*wind+.54*rise
    beat = phasor(smooth(rate))
    pump = (.5+.5*np.cos(beat))**3
    # Falling central pressure deepens the bass. The 2nd and 3rd harmonics
    # keep its contour audible on laptop speakers.
    sub = phasor(ROOT_HZ*2.**(-d))
    body = np.sin(sub)+.48*np.sin(2*sub)+(.15+.24*g)*np.sin(3*sub+.17)
    bass = LOW*(.022+.117*w+.044*g)*(.54+.46*pump)*body
    bass *= attack*decay_after(1.56)
    stereo(parts['cloud'],first,bass,p*.25)
    # Each cloud is a pair of slowly beating oscillators. The frequency
    # difference increases during rapid intensification. No outside samples.
    phi = phasor(pitch*2.)
    drift = phasor(.23+1.15*r+.95*g)
    signature = (int(lon[0]*10)%11)/11
    depth_fm = .08+.30*g+.36*r+.08*signature
    bow = (.68*np.sin(phi+depth_fm*np.sin(phi*2+.1*np.sin(motion)))
           +.27*np.sin(phi*1.5+drift)+.18*np.sin(phi*2.003-.5*drift))
    haze = .56*np.sin(phi-drift)+.26*np.sin(phi*3.001+.42*np.sin(motion))
    shape = CLOUD*voiced*(.014+.037*g+.031*w)*(.74+.26*np.sin(motion))
    shape *= .28+.72*(1-ramp((t-length)/.46))
    stereo(parts['cloud'],first,shape*bow,p+.09*np.sin(motion))
    stereo(parts['cloud'],first,shape*haze,p-.19*np.sin(motion))
    # Wind is a moving band of synthesized noise, never a recording.
    def current(stride):
        knots = np.arange(0,n+stride,stride)
        return np.interp(np.arange(n),knots,rng.standard_normal(len(knots))).astype('f')
    air = (.55*current(31)+.25*current(10)+.14*current(4))
    air *= voiced*(.002+.013*w+.011*r)*(.72+.28*np.sin(motion+.7))
    stereo(parts['cloud'],first,air,p+.17*np.sin(motion))
    # Use only active time for new pulses, grains and accents.
    def event(kind, at, idx):
        marks.append((at,film.stamp(scene.clock.at(at)).isoformat(),tr.key,tr.name,kind,
                      int(tr.g[idx]),float(tr.wind[idx]),float(pressure[idx]),
                      float(lat[idx]),float(lon[idx]),float(speed[idx])))
    event('entry',tr.start,0)
    event('exit',tr.stop,-1)
    def pulses(hz):
        cycles = np.r_[0.,np.cumsum((hz[1:]+hz[:-1])*.5*np.diff(sec))]
        return np.interp(np.arange(.0,cycles[-1],1.),cycles,sec)
    def idx(u):
        return min(len(sec)-1,int(np.searchsorted(sec,u)))
    # Pulse spacing follows translation speed and growth. The softer answering
    # note is tied to this storm's period and separated in the stereo field.
    for u in pulses(rate):
        j = idx(u)
        k,m = grade[j],wind[j]
        a = int(round((tr.start+u)*SR))
        dur = .19+.16*m
        z = elapsed(int(SR*dur))
        f = ROOT_HZ*2**(-depth[j])
        ph = TAU*(z*f+.98*(1-np.exp(-z*35)))
        env = ramp(z/.003)*np.exp(-z*(19.-7*m))*(1-ramp(z/dur))
        sound = (np.sin(ph)+.41*np.sin(2*ph)+.19*np.sin(3*ph))*env
        amp = PULSE*(.059+.127*m+.068*k)
        stereo(parts['pulse'],a,amp*sound,pan[j]*.5)
        # A short resonant string above each pulse. Pitch comes from latitude.
        tone = TAU*notes[j]*z*(2 if k<.7 else 3)
        wire = np.sin(tone+.68*np.sin(2.01*tone))+.36*np.sin(2.002*tone)
        edge = ramp(z/.0016)*np.exp(-z*24.)*(1-ramp(z/dur))
        stereo(parts['pulse'],a,amp*.37*wire*edge,pan[j])
        delay = .235/rate[j]
        if u+delay<length:
            stereo(parts['pulse'],a+round(SR*delay),
                   (.15+.24*rise[j])*amp*sound[::2],pan[j]*.75)
    # The position of each grain is inferred from integrated activity, not a
    # fixed sequencer grid. High wind shortens grains and increases density.
    for u in pulses(4.4+7.2*wind+3.*rise+2.2*pace):
        j = idx(u)
        k = grade[j]
        z = elapsed(int(SR*(.21+.21*(1-k)+.11*rng.random())))
        f = notes[j]*(3,4,6,8)[(int(pressure[j])+int(10*lat[j]))%4]
        f *= 1+.002*rng.standard_normal()
        env = ramp(z/(.003+.018*rng.random()))*np.exp(-z*(11+8*k))*(1-ramp(z/(len(z)/SR)))
        ph = TAU*f*z
        particle = np.sin(ph+.13*np.sin(2.51*ph))+.29*np.sin(2.006*ph)
        amp = AIR*(.016+.030*k+.012*rise[j])*(.45+.55*rng.random())
        offset = round(SR*(tr.start+u))
        stereo(parts['grains'],offset,particle*env*amp,
               pan[j]+rng.uniform(-.38,.38))
    observed = np.flatnonzero((tr.g[1:]>=4)&(tr.g[:-1]<4))+1
    hits = [(int(j),'grade 4',.45) for j in observed]
    # Use the first maximum over the true tropical lifetime. No invented peak
    # at a clip boundary if the strongest observation falls outside the scene.
    points = [pt for pt in film.cma.TRACKS[tr.key]['points'] if 1<=pt['grade']<=6]
    peak = max(points,key=lambda pt:pt['wind_ms'])
    when = film.day(peak['time_utc'])
    if tr.days[0]-1e-8 <= when <= tr.days[-1]+1e-8:
        j = int(np.argmin(abs(tr.days-when)))
        hits.append((j,'peak wind',.91))
    for j in contacts:
        hits.append((j,'coast (map)',1.18))
    previous = -1.
    for j,kind,scale in sorted(hits):
        at = float(tr.sec[j])
        event(kind,at,j)
        k = float(.6*wind[j]+.4*grade[j])
        # Close contacts on the same track share a resonance.
        scale *= .32+.68*ramp((at-previous)/.36)
        previous = at
        a = round(at*SR)
        dur = .64+.87*k
        z = elapsed(int(SR*dur))
        low = ROOT_HZ*(1-.51*depth[j])
        ph = TAU*(low*z+1.85*(1-np.exp(-z*31)))
        boom = np.sin(ph)+.51*np.sin(2*ph)+.19*np.sin(3*ph)
        # Short, coloured fracture sound from smoothed data-seeded noise.
        noise = rng.standard_normal(len(z)).astype('f')
        crack = np.convolve(noise,np.ones(11,'f')/3.32,mode='same')
        metal = np.sin(2.81*ph)+.54*np.sin(4.13*ph)+.35*np.sin(6.74*ph)
        hit = boom*np.exp(-z*5)+.29*metal*np.exp(-z*10)+.24*crack*np.exp(-z*23)
        hit *= ramp(z/.0025)*(1-ramp(z/dur))
        stereo(parts['impact'],a,IMPACT*scale*(.17+.25*k)*hit,pan[j]*.56)
        # Brief intake of breath immediately before a measured accent.
        pre = min(a,int(.11*SR))
        if pre>1:
            z = np.linspace(0.,1.,pre)
            duck = 1.-.62*scale*np.sin(z*math.pi*.76)**2
            parts['duck'][a-pre:a] = np.minimum(parts['duck'][a-pre:a],duck)


def compose(scene, coast=False, progress=True):
    n = int(round(scene.length*SR))
    parts = {name:np.zeros((n,2),'f') for name in NAMES}
    parts['duck'] = np.ones(n,'f')
    marks = []
    # A map layer is deliberately opt-in. The default uses only CMA measurements.
    contacts = {tr:[] for tr in scene.tracks}
    if coast:
        for at,x,y,_ in scene.surface.hits:
            candidates = [tr for tr in scene.tracks if tr.start<=at<=tr.stop]
            tr = min(candidates,key=lambda tr:math.dist(tr.pos(at),(x,y)))
            contacts[tr].append(int(np.argmin(abs(tr.sec-at))))
    for i,tr in enumerate(scene.tracks):
        if progress and i%20==0:
            print('Scoring',i+1,'of',len(scene.tracks),tr.name,flush=True)
        voice(scene,tr,parts,marks,contacts[tr])
    duck = parts.pop('duck')
    # Historical overlap adds voices automatically. Short cross-channel
    # reflections diffuse each note without introducing a separate rhythm.
    for name,buf in parts.items():
        if name!='impact':
            buf *= duck[:,None]
        if name in ('grains','cloud'):
            reflections = [(0.089,.13),(.157,.086),(.289,.067),(.431,.04)]
            if name=='grains':
                reflections += [(.051,.22),(.124,.17),(.261,.13),(.382,.11),(.521,.09)]
            for dt,level in reflections:
                delay=round(dt*SR)
                buf[delay:] += level*buf[:-delay,::-1]
        for start in range(0,n,SR*15):
            i = np.arange(start,min(start+SR*15,n))
            buf[i[0]:i[-1]+1] *= (ramp(i/(.022*SR))*ramp((n-1-i)/(.54*SR)))[:,None]
    mix = parts['cloud'].copy()
    for name in NAMES[1:]:
        mix += parts[name]
    # One static soft limiter for all dates. No annual boost or per-storm normalization.
    mix *= DRIVE
    np.tanh(mix,out=mix)
    mix *= .89
    if not np.isfinite(mix).all():
        raise ValueError('Non-finite audio samples')
    return mix,parts,sorted(marks)


def wav(path, audio):
    with wave.open(str(path),'wb') as out:
        out.setparams((2,2,SR,len(audio),'NONE','not compressed'))
        for start in range(0,len(audio),SR*8):
            chunk=audio[start:start+SR*8].clip(-1,1)
            out.writeframesraw(np.rint(chunk*32767).astype('<i2').tobytes())


def cues(path, marks):
    with open(path,'w',newline='',encoding='utf-8-sig') as f:
        writer=csv.writer(f)
        writer.writerow(('seconds','utc','storm_id','name','event','grade','wind_ms',
                         'pressure_hpa','latitude','longitude','speed_kmh'))
        for sec,*rest in marks:
            writer.writerow([round(sec,6),*rest[:4],*[round(float(x),4) for x in rest[4:]]])


def mux(video, music, out, scene):
    import imageio_ffmpeg as ff
    count,duration = ff.count_frames_and_secs(str(video))
    if count!=round(scene.length*film.FPS) or abs(duration-scene.length)>.05:
        raise ValueError('Source must match the Jade Breath scene and 48 fps frame count.')
    subprocess.run([ff.get_ffmpeg_exe(),'-v','error','-n','-i',str(video),
                    '-i',str(music),'-map','0:v:0','-map','1:a:0','-c:v','copy',
                    '-c:a','aac','-b:a','256k','-movflags','+faststart',str(out)],check=True)


def main():
    cli = argparse.ArgumentParser(description='Jade Breath | CMA sonification')
    cli.add_argument('--scene',choices=film.SCENES,default='1')
    cli.add_argument('--coast',action='store_true',help='Add map-derived shore accents')
    cli.add_argument('--stems',action='store_true',help='Write four aligned pre-master WAV tracks')
    cli.add_argument('--out',type=Path,help='New output directory')
    cli.add_argument('--labels',action='store_true',help='Show names and intensity key in new renders')
    action=cli.add_mutually_exclusive_group()
    action.add_argument('--play',action='store_true',help='Synchronized Windows preview')
    action.add_argument('--video',action='store_true',help='Render the animation and add sound')
    action.add_argument('--mux',type=Path,metavar='JADE.mp4',help='Reuse a matching silent 48 fps export')
    args=cli.parse_args()
    scene=film.Scene(args.scene)
    if args.play:
        from music_player import play
        play(scene,args.coast,args.labels)
        return
    prefix='Jade_'+args.scene+('_coast' if args.coast else '')
    directory=args.out or Path(prefix)
    if not args.out:
        i=1
        while directory.exists():
            i+=1
            directory=Path(prefix+'_'+str(i))
    directory.mkdir(parents=True,exist_ok=False)
    mix,parts,marks=compose(scene,args.coast)
    music=directory/(prefix+'.wav')
    wav(music,mix)
    cues(directory/(prefix+'_cues.csv'),marks)
    if args.stems:
        for name in NAMES:
            wav(directory/(prefix+'_'+name+'.wav'),parts[name])
    del parts,mix
    print('Music saved in',directory.resolve(),flush=True)
    if args.video or args.mux:
        out=directory/(prefix+'.mp4')
        with tempfile.TemporaryDirectory(dir=directory) as temp:
            silent=args.mux
            if silent is None:
                silent=Path(temp)/'images.mp4'
                film.render(scene,silent,args.labels)
            mux(silent,music,out,scene)
        print('Video saved to',out.resolve())


if __name__=='__main__':
    main()

