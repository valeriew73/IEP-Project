"""Windows-only live preview. Exporting WAV/MP4 works on other platforms too."""
import ctypes
import sys
import tempfile
from pathlib import Path

import land_v2 as film


class AudioFormat(ctypes.Structure):
    _pack_ = 1
    _fields_ = [('format',ctypes.c_ushort),('channels',ctypes.c_ushort),
                ('rate',ctypes.c_uint),('bytes_per_second',ctypes.c_uint),
                ('block',ctypes.c_ushort),('bits',ctypes.c_ushort),('extra',ctypes.c_ushort)]


class AudioHeader(ctypes.Structure):
    _fields_ = [('data',ctypes.c_void_p),('size',ctypes.c_uint),
                ('recorded',ctypes.c_uint),('user',ctypes.c_size_t),
                ('flags',ctypes.c_uint),('loops',ctypes.c_uint),
                ('next',ctypes.c_void_p),('reserved',ctypes.c_size_t)]


class WaveClock:
    """Use Windows waveOut's sample position. No filenames go to the device."""
    def __init__(self, path):
        import wave
        self.api = ctypes.WinDLL('winmm')
        with wave.open(str(path),'rb') as src:
            self.rate=src.getframerate()
            self.frames=src.getnframes()
            if src.getsampwidth()!=2 or src.getnchannels()!=2:
                raise ValueError('Expected a stereo 16-bit PCM mix')
            self.data=ctypes.create_string_buffer(src.readframes(self.frames))
        self.duration=self.frames/self.rate
        self.handle=ctypes.c_void_p()
        fmt=AudioFormat(1,2,self.rate,self.rate*4,4,16,0)
        self.check(self.api.waveOutOpen(ctypes.byref(self.handle),-1,ctypes.byref(fmt),0,0,0))
        self.header=None
        self.paused=True
        self.cursor=0.
        self.start_frame=0

    def check(self, code):
        if code:
            response=ctypes.create_unicode_buffer(512)
            self.api.waveOutGetErrorTextW(code,response,len(response))
            raise OSError(f'Windows audio {code}: {response.value}. Try Export.cmd.')

    def stop(self):
        if self.header is not None:
            self.check(self.api.waveOutReset(self.handle))
            self.check(self.api.waveOutUnprepareHeader(self.handle,ctypes.byref(self.header),
                                                       ctypes.sizeof(self.header)))
            self.header=None

    def close(self):
        self.stop()
        self.check(self.api.waveOutClose(self.handle))

    def position(self):
        if self.paused:
            return self.cursor
        # MMTIME requests TIME_SAMPLES. Some devices report bytes or ms.
        status=(ctypes.c_uint*3)(2,0,0)
        self.check(self.api.waveOutGetPosition(self.handle,ctypes.byref(status),ctypes.sizeof(status)))
        played={2:status[1]/self.rate, 4:status[1]/(4*self.rate),1:status[1]/1000.}
        self.cursor=min(self.duration,self.start_frame/self.rate+played[status[0]])
        if self.header.flags & 1:
            self.cursor=self.duration
            self.paused=True
        return self.cursor

    def seek(self,seconds,paused=False):
        self.stop()
        self.start_frame=max(0,min(self.frames,round(float(seconds)*self.rate)))
        self.cursor=self.start_frame/self.rate
        self.paused=paused or self.start_frame==self.frames
        if not self.paused:
            header=AudioHeader()
            header.data=ctypes.addressof(self.data)+4*self.start_frame
            header.size=4*(self.frames-self.start_frame)
            self.check(self.api.waveOutPrepareHeader(self.handle,ctypes.byref(header),ctypes.sizeof(header)))
            self.header=header
            self.check(self.api.waveOutWrite(self.handle,ctypes.byref(header),ctypes.sizeof(header)))

    def toggle(self):
        t=self.position()
        self.seek(0. if t>=self.duration else t,not self.paused)



def play(scene,coast,labels):
    if sys.platform != 'win32':
        raise SystemExit('For macOS/Linux, use --video and open the exported MP4.')
    import tkinter as tk
    from PIL import ImageTk
    import time
    from typhoon_music import compose, wav
    import score_cache

    with tempfile.TemporaryDirectory(prefix='jade_score_') as tmp:
        path = Path(tmp)/'track.wav'
        if not coast and score_cache.load(scene,path):
            print('Loaded matching data score.',flush=True)
        else:
            print('Building the score. Playback starts when it is ready.',flush=True)
            mix,parts,_ = compose(scene,coast)
            wav(path,mix)
            del parts,mix
        clock = WaveClock(path)
        try:
            root = tk.Tk()
            root.title('Undertow | Jade Breath')
            root.configure(bg='black')
            fit = min(1.,root.winfo_screenwidth()*.92/film.W,root.winfo_screenheight()*.85/film.H)
            root.geometry(f'{round(fit*film.W)}x{round(fit*film.H)}')
            view = tk.Label(root,bg='black',bd=0,highlightthickness=0)
            view.pack(fill='both',expand=True)
            full = False
            previous = None
            render_delay = 0.

            def press(e):
                nonlocal full,labels
                k=e.keysym.lower()
                if k=='space':
                    clock.toggle()
                elif k=='r':
                    clock.seek(0.)
                elif k in ('right','left'):
                    clock.seek(clock.position()+(1 if k=='right' else -1),clock.paused)
                elif k=='h':
                    labels=not labels
                elif k=='f':
                    full=not full
                    root.attributes('-fullscreen',full)
                    root.configure(cursor='none' if full else '')
                elif k=='escape':
                    root.destroy()

            def paint():
                nonlocal previous, render_delay
                start=time.perf_counter()
                t=clock.position()
                # Compensate for the previous image's drawing time. Always
                # sample the audio clock again, so slow frames cannot accumulate lag.
                if not clock.paused:
                    t=min(scene.length,t+render_delay)
                scale=min(view.winfo_width()/film.W,view.winfo_height()/film.H)
                size=max(1,round(film.W*scale)),max(1,round(film.H*scale))
                if previous!=(t,size,labels):
                    image=scene.frame(t,labels)
                    if image.size!=size:
                        image=image.resize(size,film.Image.Resampling.BILINEAR)
                    view.photo=ImageTk.PhotoImage(image)
                    view.configure(image=view.photo)
                    previous=t,size,labels
                    if not clock.paused:
                        render_delay=.75*render_delay+.25*min(.09,time.perf_counter()-start)
                root.after(max(1,round(1000*(1/30-time.perf_counter()+start))),paint)

            def start():
                clock.seek(0.)
                paint()
            root.bind('<KeyPress>',press)
            root.after(100,start)
            root.mainloop()
        finally:
            clock.close()

