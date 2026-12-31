"""Undertow | score derived from the same CMA data and clock as land_v2.
Use --help for the player, WAV, cue sheet and export options.
No audio samples, preset sequences, external music, or network access.
"""
import argparse
import csv
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
import land_v2 as film

# Musical choices. The observations control the notes, onset times and dynamics.
SR = 48000                       # 1,000 audio samples per 48 fps video frame
AIR = .89                        # gusts, rattles and suspended wire
CLOUD = 0.95                     # sustained, moving overtones
LOW = 1.0                        # pressure bass
PULSE = 1.0                      # track-speed percussion
IMPACT = .87                     # grade 4 / peak wind / optional shoreline
MEMORY_DAYS = 17.0               # match the visual wake
PAN_WIDTH = 0.82
DRIVE = 1.43                     # fixed across all four scenes
ROOT_HZ = 65.4064                # C2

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
    return (np.cumsum(freq, dtype='d')*(TAU/SR)).astype('f')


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
    register = (int(origin["lon"]*10)%5)*.39
    notes = ROOT_HZ*2**((7.6+.184*lat+register)/12.)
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
    # A number of simultaneous voices increases the roughness of each voice,
    # only during the actual overlap. Ease the edges to avoid audio clicks.
    pile = np.zeros(len(sec),'f')
    for other in scene.tracks:
        if other is tr or other.stop<=tr.start or other.start>=tr.stop:
            continue
        pile += ramp((tr.sec-other.start)/.11)*ramp((other.stop-tr.sec)/.18)
    crowd = smooth(np.minimum(1,pile/2.6))
    # Storm-specific turbulent detail comes from the first observation.
    raw = film.cma.TRACKS[tr.key]
    seed = int(raw['times'][0]) ^ int(raw['points'][0]['lon']*1000) ^ int(raw['points'][0]['lat']*10000)
    rng = np.random.default_rng(seed)
    signature = (int(raw['points'][0]['lon']*10)%23)/23.
    gate = ramp(t/min(.15,.18*length+.001))
    wake = gate*decay_after(2.65)
    active = gate*decay_after(.38)
    stress = np.minimum(1., .44*w+.36*g+.31*r+.32*crowd)
    # Irregular cardiac motion comes from historical track speed, intensity,
    # pressure fall and the arrival of other storms, not a metronome.
    rate = .86+1.24*pace+.84*wind+.63*rise+.36*np.minimum(pile,2)
    beat = phasor(smooth(rate))
    pump = (.5+.5*np.cos(beat))**4
    spiral = phasor(smooth(.23+.28*grade+.24*pace))
    # The fundamental dives from about 65 Hz to 35 Hz. Its upper harmonics
    # keep the pressure change audible on smaller speakers.
    sub = phasor(ROOT_HZ*(1.-.47*d))
    driver = np.sin(sub+.11*np.sin(spiral))+.47*np.sin(2*sub)+.21*np.sin(3*sub)
    pressure_tone = np.tanh((1.06+1.8*stress)*driver)
    bass = LOW*(.051+.113*w+.043*g)*(.60+.40*pump)*pressure_tone
    stereo(parts['cloud'],first,active*bass,p*.23)
    # Friction between closely spaced oscillators, moving towards a tritone.
    # A sustained metallic tone swells as its separation from its twin changes.
    carrier = phasor(smooth(notes)*(.995+.009*signature))
    shear = phasor(.74+2.4*g+3.5*r+4.1*crowd+.38*np.sin(spiral))
    bow = np.sin(carrier+.48*np.sin(2.014*carrier)+.33*np.sin(spiral))
    twin = np.sin(carrier+shear+.71*stress*np.sin(3.037*carrier))
    torn = np.sin(1.4142*carrier+(.45+stress)*np.sin(2.817*carrier))
    rub = np.tanh((1.+stress)*(bow+.74*twin+.55*stress*torn))
    breath = (.68+.19*np.sin(spiral)+.13*np.sin(1.73*spiral+.6))
    gain = CLOUD*wake*breath*(.035+.076*g+.052*r+.032*crowd)
    stereo(parts['cloud'],first,gain*rub,p+.1*np.sin(spiral))
    stereo(parts['cloud'],first,gain*(.42*torn-.21*twin),p-.16*np.sin(spiral))
    # Filtered gusts and bowed wire. The wire rises against the
    # descending pressure tone and frays as intensity increases.
    def gust(stride):
        knots = np.arange(0,n+stride,stride)
        return np.interp(np.arange(n),knots,rng.standard_normal(len(knots))).astype('f')
    gusts = .65*gust(48)+.38*gust(13)+.14*gust(5)
    air = (gusts*(.013+.026*g+.046*stress)*(.72+.28*np.sin(spiral+.6)))
    wire = phasor((3.6+signature)*smooth(notes)*(1+.17*r+.11*d))
    scrape = np.sin(wire+.55*np.sin(wire*1.408)+.18*gusts)
    scrape += .74*np.sin(wire*1.038+shear)
    scrape *= (.0015+.012*stress+.020*r+.009*crowd)*(.66+.34*np.sin(spiral*.75))
    stereo(parts['grains'],first,AIR*wake*(air+scrape),p+.14*np.cos(spiral))

    def event(kind, at, j):
        marks.append((at,film.stamp(scene.clock.at(at)).isoformat(),tr.key,tr.name,kind,
                      int(tr.g[j]),float(tr.wind[j]),float(pressure[j]),
                      float(lat[j]),float(lon[j]),float(speed[j])))
    event('entry',tr.start,0)
    event('exit',tr.stop,-1)
    def pulses(hz):
        cycles = np.r_[0.,np.cumsum((hz[1:]+hz[:-1])*.5*np.diff(sec))]
        return np.interp(np.arange(.0,cycles[-1],1.),cycles,sec)
    def idx(u):
        return min(len(sec)-1,int(np.searchsorted(sec,u)))

    # Short blows with a dry second stroke, closer together as speed rises.
    for u in pulses(rate):
        j = idx(u)
        k,m = grade[j],wind[j]
        a = int(round((tr.start+u)*SR))
        dur = .22+.10*m
        z = elapsed(int(SR*dur))
        f = ROOT_HZ*(1.03-.37*depth[j])
        ph = TAU*(z*f+1.34*(1-np.exp(-z*37)))
        env = ramp(z/.002)*np.exp(-z*(18.-6*m))*(1-ramp(z/dur))
        hard = np.sin(ph)+.24*np.sin(2.68*ph)+.16*np.sin(4.15*ph)
        sound = np.tanh((1.47+1.15*k)*hard)*env
        amp = PULSE*(.077+.10*m+.064*k)
        stereo(parts['pulse'],a,amp*sound,pan[j]*.54)
        delay = (.265-.075*rise[j])/rate[j]
        if u+delay<length:
            tap = np.sin(1.43*ph+.74*np.sin(ph*3.12))*env*np.exp(-z*9)
            stereo(parts['pulse'],a+round(SR*delay),
                   (.45+.41*rise[j])*amp*tap,pan[j]*.82)

    # Loose grains become torn, irregular metallic rattles under high strain.
    for u in pulses(2.6+12.2*wind+5.*rise+3.1*pace+2.4*np.minimum(2,pile)):
        j = idx(u)
        k = grade[j]
        z = elapsed(int(SR*(.042+.117*(1-k)+.091*rng.random())))
        f = notes[j]*(2.31+1.4*rng.random()+1.23*rise[j])
        ph = TAU*f*z
        env = ramp(z/(.0009+.008*rng.random()))*np.exp(-z*(17+23*k))
        env *= 1-ramp(z/(len(z)/SR))
        hiss = rng.standard_normal(len(z)).astype('f')
        crackle = np.convolve(hiss,np.ones(8,'f')*.354,mode='same')
        particle = .53*np.sin(ph+(1.5+k)*np.sin(1.41*ph))+.48*crackle
        amp = AIR*(.008+.059*k+.033*rise[j])*(.26+.74*rng.random())
        stereo(parts['grains'],round(SR*(tr.start+u)),particle*env*amp,
               pan[j]+rng.uniform(-.43,.43))

    observed = np.flatnonzero((tr.g[1:]>=4)&(tr.g[:-1]<4))+1
    hits = [(int(j),'grade 4',.47) for j in observed]
    points = [pt for pt in raw['points'] if 1<=pt['grade']<=6]
    peak = max(points,key=lambda pt:pt['wind_ms'])
    when = film.day(peak['time_utc'])
    if tr.days[0]-1e-8 <= when <= tr.days[-1]+1e-8:
        hits.append((int(np.argmin(abs(tr.days-when))),'peak wind',1.))
    for j in contacts:
        hits.append((j,'coast (map)',1.08))
    previous = -1.
    # The most intense event leads when a grade change and peak coincide.
    for j,kind,scale in sorted(hits,key=lambda h:(h[0],-h[2])):
        at = float(tr.sec[j])
        event(kind,at,j)
        k = float(.60*wind[j]+.40*grade[j])
        scale *= .18+.82*ramp((at-previous)/.36)
        previous = at
        a = round(at*SR)
        dur = .82+1.13*k
        z = elapsed(int(SR*dur))
        low = ROOT_HZ*(1-.46*depth[j])
        ph = TAU*(low*z+2.5*(1-np.exp(-z*24)))
        boom = np.tanh(1.65*np.sin(ph)+.5*np.sin(2.07*ph))
        # An impact opens into an inharmonic, slowly buckling resonance.
        slope = 1.-.096*ramp(z/.8)
        sheet = ph*(2.62+.21*signature)*slope
        metal = np.sin(sheet+.57*np.sin(3.05*sheet))+.78*np.sin(1.065*sheet)
        metal += .43*np.sin(1.414*sheet+.81*np.sin(2.381*sheet))
        noise = rng.standard_normal(len(z)).astype('f')
        crack = np.convolve(noise,np.ones(17,'f')/4.124,mode='same')
        hit = boom*np.exp(-z*4.4)+.27*metal*np.exp(-z*3.4)+.37*crack*np.exp(-z*11)
        hit *= ramp(z/.002)*(1-ramp(z/dur))
        stereo(parts['impact'],a,IMPACT*scale*(.18+.265*k)*hit,pan[j]*.59)
        # Brief loss of air ahead of an accent. It ends at the measured event.
        pre = min(a,int((.105+.093*k)*SR))
        if pre>1:
            z = np.linspace(0.,1.,pre)
            duck = 1.-.84*scale*ramp(z/.88)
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
    cli = argparse.ArgumentParser(description='Undertow | CMA sonification')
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
    if args.play or (len(sys.argv)==1 and sys.platform=='win32'):
        from music_player import play
        play(scene,args.coast,args.labels)
        return
    prefix='Undertow_'+args.scene+('_coast' if args.coast else '')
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

