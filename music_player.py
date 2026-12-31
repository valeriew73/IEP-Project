"""Windows-only live preview. Exporting WAV/MP4 works on other platforms too."""
import ctypes
import math
import sys
import tempfile
from pathlib import Path

import land_v2 as film


class WaveClock:
    """Read the WAV device position for every frame, never run two free clocks."""
    def __init__(self, path):
        self.api = ctypes.WinDLL('winmm')
        self.name = 'jade_track'
        self.command(f'open "{path.resolve()}" type waveaudio alias {self.name}')
        try:
            self.command('set jade_track time format milliseconds')
            self.duration = int(self.command('status jade_track length'))/1000.
        except Exception:
            self.close()
            raise
        self.paused = True
        self.cursor = 0.

    def command(self, text):
        response = ctypes.create_unicode_buffer(512)
        status = self.api.mciSendStringW(text, response, len(response), None)
        if status:
            self.api.mciGetErrorStringW(status, response, len(response))
            raise OSError(f'Windows audio: {response.value}. Use Export.cmd instead.')
        return response.value

    def close(self):
        self.command('close jade_track')

    def position(self):
        if self.paused:
            return self.cursor
        ms = int(self.command('status jade_track position'))
        if self.command('status jade_track mode') == 'stopped':
            self.paused = True
            self.cursor = self.duration
        else:
            self.cursor = ms/1000.
        return self.cursor

    def seek(self, seconds, paused=False):
        self.command('stop jade_track')
        self.cursor = max(0., min(seconds, self.duration))
        self.paused = paused or self.cursor>=self.duration
        if not self.paused:
            self.command(f'play jade_track from {round(1000*self.cursor)}')

    def toggle(self):
        t = self.position()
        self.seek(0. if t>=self.duration else t, not self.paused)


def play(scene,coast,labels):
    if sys.platform != 'win32':
        raise SystemExit('For macOS/Linux, use --video and open the exported MP4.')
    import tkinter as tk
    from PIL import ImageTk
    import time
    from typhoon_music import compose, wav

    with tempfile.TemporaryDirectory(prefix='jade_score_') as tmp:
        path = Path(tmp)/'track.wav'
        print('Building the score. The preview opens after audio is ready.',flush=True)
        mix,parts,_ = compose(scene,coast)
        wav(path,mix)
        del parts,mix
        clock = WaveClock(path)
        try:
            root = tk.Tk()
            root.title('Jade Breath | Typhoon score')
            root.configure(bg='black')
            fit = min(1.,root.winfo_screenwidth()*.92/film.W,root.winfo_screenheight()*.85/film.H)
            root.geometry(f'{round(fit*film.W)}x{round(fit*film.H)}')
            view = tk.Label(root,bg='black',bd=0,highlightthickness=0)
            view.pack(fill='both',expand=True)
            full = False
            previous = None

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
                nonlocal previous
                start=time.perf_counter()
                t=clock.position()
                scale=min(view.winfo_width()/film.W,view.winfo_height()/film.H)
                size=max(1,round(film.W*scale)),max(1,round(film.H*scale))
                if previous!=(t,size,labels):
                    image=scene.frame(t,labels)
                    if image.size!=size:
                        image=image.resize(size,film.Image.Resampling.BILINEAR)
                    view.photo=ImageTk.PhotoImage(image)
                    view.configure(image=view.photo)
                    previous=t,size,labels
                root.after(max(1,round(1000*(1/30-time.perf_counter()+start))),paint)

            def start():
                clock.seek(0.)
                paint()
            root.bind('<KeyPress>',press)
            root.after(100,start)
            root.mainloop()
        finally:
            clock.close()

