"""python main.py [1|2|3|4]  ·  Space 暂停  R 重播  H 文字  F 全屏  Esc 退出"""
import sys
import time
import tkinter as tk
from PIL import Image, ImageTk
from settings import SCENES, START_SCENE, WIDTH, HEIGHT, FPS_LIMIT
from art import Scene

class Player:
    def __init__(self,root,key):
        self.root = root
        root.title("The Land Remembers")
        root.configure(bg="black")
        w = min(WIDTH, int(root.winfo_screenwidth()*.92),int(root.winfo_screenheight()*.86*WIDTH/HEIGHT))
        root.geometry(f"{w}x{round(w*HEIGHT/WIDTH)}")
        self.label = tk.Label(root,bg="black",bd=0,highlightthickness=0)
        self.label.pack(fill="both",expand=True)
        self.hud = True
        self.full = False
        self.size = None
        root.bind("<KeyPress>",self.keypress)
        self.scene = Scene(key)
        self.reset()
        root.after(40,self.draw)

    def reset(self):
        self.day = 0.
        self.paused = False
        self.last = None
        self.dirty = True

    def keypress(self,event):
        key = event.keysym.lower()
        if key in SCENES:
            if self.scene.key != key:
                self.scene = Scene(key)
            self.reset()
        elif key == "r":
            self.reset()
        elif key == "space":
            if self.day >= self.scene.days:
                self.reset()
            else:
                self.paused = not self.paused
        elif key == "f":
            self.full = not self.full
            self.root.attributes("-fullscreen",self.full)
            self.root.configure(cursor="none" if self.full else "")
        elif key == "h":
            self.hud = not self.hud
        elif key in ("left","right"):
            step = 30 if self.scene.key=="1" else 1
            self.day = min(self.scene.days,max(0,self.day+step*(1 if key=="right" else -1)))
        elif key == "escape":
            self.root.destroy()
            return
        else:
            return
        self.dirty = True
        self.last = time.perf_counter()

    def draw(self):
        now = time.perf_counter()
        # 固定真实时间比例。遇到慢帧直接按时钟补进度，不为密集时段减速。
        if not self.paused and self.last is not None:
            self.day += (now-self.last)*self.scene.speed
            self.dirty = True
        self.last = now
        if self.day>=self.scene.days:
            self.paused = True
            self.day = self.scene.days
        ratio = min(self.label.winfo_width()/WIDTH,self.label.winfo_height()/HEIGHT)
        size = (max(1,round(WIDTH*ratio)),max(1,round(HEIGHT*ratio)))
        if self.dirty or size!=self.size:
            im = self.scene.frame(self.day,self.hud)
            if size!=im.size:
                im = im.resize(size,Image.Resampling.BILINEAR)
            self.photo = ImageTk.PhotoImage(im)
            self.label.configure(image=self.photo)
            self.dirty = False
            self.size = size
        wait = 1/FPS_LIMIT - (time.perf_counter()-now)
        self.root.after(max(1,round(wait*1000)),self.draw)

if __name__=="__main__":
    key = sys.argv[1] if len(sys.argv)>1 else START_SCENE
    if key not in SCENES:
        sys.exit("Choose scene 1, 2, 3 or 4.")
    root = tk.Tk()
    player = Player(root,key)
    root.mainloop()
