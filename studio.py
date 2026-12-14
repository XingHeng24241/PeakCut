import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
from threading import Thread
import subprocess
import shutil
import os
import engine
import sys
import locale


def local(text, english):
    if text.startswith("图案匹配 / HUD"):
        return ("HUD match  " if english else "图案匹配  ")+text.split()[-1]
    if " / " in text and any("\u4e00" <= ch <= "\u9fff" for ch in text):
        return text.split(" / ",1)[int(english)].strip()
    if not english and text.startswith(("invalid literal", "could not convert")):
        return "请输入有效数字"
    return text


BG, CARD, TEXT, DIM, GREEN = "#101218", "#1c202b", "#f6f7fc", "#a8afc3", "#80f6bb"


def stamp(t):
    return f"{int(t)//60:02}:{int(t)%60:02}"


class Studio(tk.Tk):
    def __init__(self, english=False):
        super().__init__()
        self.en = english
        self.geometry("920x680")
        self.minsize(820, 620)
        self.configure(bg=BG, padx=28, pady=20)
        self.option_add("*Font", "{Microsoft YaHei UI} 10")
        self.busy = False
        self.source = None
        self.clips = []
        self.player = None
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.build()

    def tr(self, zh, en):
        return en if self.en else zh

    def switch(self):
        values = [v.get() for v in (self.count,self.seconds,self.left,self.right,self.vertical)]
        selected = self.listing.selection()
        self.en = not self.en
        for child in self.winfo_children():
            child.destroy()
        self.build()
        if self.source:
            self.update_name()
            self.refresh()
            if selected:
                self.listing.selection_set(selected[0])
        self.update()
        for var,val in zip((self.count,self.seconds,self.left,self.right,self.vertical),values):
            var.set(val)

    def update_name(self):
        suffix = "" if self.audio else self.tr("   ·   无声","   ·   Silent")
        self.filename.config(text=f"{stamp(self.duration)}    {Path(self.source).name[:60]}{suffix}")

    def build(self):
        self.title("PeakCut 0.2   /   " + self.tr("游戏高光工作台","Game Highlights"))
        top = self.row()
        self.button(top, self.tr("English","简体中文"), self.switch).pack(side="right",padx=8)
        self.label(top, "PeakCut", GREEN, 22)
        self.label(top, self.tr("   /   本地高光剪辑     •     离线分析","   /   LOCAL HIGHLIGHTS     •     OFFLINE"), DIM)
        self.button(top, self.tr("＋  导入录像","＋  Import video"), self.choose, True).pack(side="right")
        self.filename = self.label(self.row(), self.tr("选择一段游戏录像，自动寻找高光时刻","Import a recording to find highlights"), TEXT, 12)
        opts = self.row()
        self.label(opts, self.tr("最多片段   ","Max clips    "))
        self.count = self.field(opts, 5)
        self.label(opts, self.tr("      每段秒数   ","      Seconds per clip    "))
        self.seconds = self.field(opts, 12)
        self.button(opts, self.tr("重新分析","Rescan"), self.scan).pack(side="right")
        self.button(opts, self.tr("框选事件","Match HUD"), self.pick_event).pack(side="right", padx=8)
        self.graph = tk.Canvas(self, height=94, bg=CARD, highlightthickness=0)
        self.graph.bind("<Button-1>", lambda e: self.pick_event(e.x/self.graph.winfo_width()*self.duration) if self.source else None)
        self.graph.pack(fill="x", pady=8)
        self.graph.bind("<Configure>", lambda e: self.draw())
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background=CARD, foreground=TEXT, fieldbackground=CARD,
                        rowheight=34, borderwidth=0, font=("Microsoft YaHei UI",10))
        style.map("Treeview", background=[("selected","#334850")])
        style.configure("Treeview.Heading", background="#272d3b", foreground=DIM, relief="flat")
        table = self.row()
        self.listing = ttk.Treeview(table, columns=("n","start","end","why"), show="headings",
                                    selectmode="browse", height=5)
        for key, name, width in zip(self.listing["columns"],
                ["#",self.tr("开始","In"),self.tr("结束","Out"),self.tr("推荐原因","Signal")], [50,120,120,290]):
            self.listing.heading(key, text=name)
            self.listing.column(key, width=width, anchor="center")
        bar = ttk.Scrollbar(table, command=self.listing.yview)
        self.listing.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.listing.pack(fill="both", expand=True)
        table.pack_configure(expand=True, fill="both")
        self.listing.bind("<<TreeviewSelect>>", self.select)
        self.listing.bind("<Double-1>", lambda e: self.preview())
        edit = self.row()
        self.label(edit, self.tr("起点（秒） ","In (s)    "))
        self.left = self.field(edit, 0)
        self.label(edit, self.tr("   终点（秒） ","   Out (s)    "))
        self.right = self.field(edit, 0)
        for name, fn in [(self.tr("预览","Play"),self.preview),(self.tr("更新","Apply"),self.apply),
                         (self.tr("新增","Add"),self.add),(self.tr("删除","Remove"),self.remove)]:
            self.button(edit, name, fn).pack(side="left", padx=5)
        foot = self.row()
        self.vertical = tk.BooleanVar()
        tk.Checkbutton(foot, text=self.tr("竖屏居中裁切  9:16","Center crop  9:16"), variable=self.vertical, bg=BG, fg=TEXT,
                       activebackground=BG, activeforeground=GREEN, selectcolor=CARD).pack(side="left")
        self.button(foot,self.tr("导出合集 MP4  →","Export MP4  →"),self.save,True).pack(side="right")
        self.status = self.label(self.row(), self.tr("就绪","Ready"), DIM)

    def row(self):
        frame = tk.Frame(self,bg=BG)
        frame.pack(fill="x",pady=6)
        return frame

    def label(self, parent, text, color=TEXT, size=10):
        w = tk.Label(parent, text=text, bg=BG, fg=color, font=("Microsoft YaHei UI",size,"bold"))
        w.pack(side="left")
        return w

    def field(self, parent, value):
        v = tk.StringVar(value=str(value))
        tk.Entry(parent, textvariable=v, width=9, bg=CARD, fg=GREEN,
                 insertbackground=TEXT, relief="flat").pack(side="left",ipady=6)
        return v

    def button(self, parent, name, fn, primary=False):
        def click():
            if self.busy:
                return
            try:
                fn()
            except Exception as exc:
                messagebox.showerror("PeakCut",local(str(exc),self.en))
        return tk.Button(parent,text=name,command=click,relief="flat",cursor="hand2",
                         bg=GREEN if primary else CARD, fg=BG if primary else TEXT,padx=12,pady=6)

    def work(self, name, fn, done):
        self.busy = True
        def update(v):
            self.after(0, lambda: self.status.config(text=f"{name}   {v}%"))
        def finish(result, error):
            self.busy = False
            if error:
                self.status.config(text=self.tr("失败","Failed"))
                messagebox.showerror("PeakCut",local(error,self.en))
            else:
                done(result)
        def task():
            try:
                result = fn(update)
            except Exception as e:
                self.after(0,finish,None,str(e))
            else:
                self.after(0,finish,result,None)
        self.status.config(text=name)
        Thread(target=task,daemon=True).start()

    def choose(self):
        path = filedialog.askopenfilename(filetypes=[(self.tr("视频","Video"),"*.mp4 *.mkv *.mov *.avi *.webm *.m4v *.ts"),(self.tr("全部文件","All files"),"*")])
        if path:
            self.scan(path)

    def scan(self, path=None):
        path = path or self.source
        if not path:
            return self.choose()
        count, seconds = int(self.count.get()), int(self.seconds.get())
        if not (1 <= count <= 50 and 1 <= seconds <= 180):
            raise ValueError(self.tr("片段 1–50，秒数 1–180","Choose 1–50 clips and 1–180 seconds"))
        def loaded(result):
            self.source = path
            self.duration, self.audio, self.score, self.clips = result
            self.update_name()
            self.refresh()
        self.work(self.tr("正在分析","Scanning"),lambda cb: engine.analyze(path,count,seconds,cb),loaded)

    def pick_event(self, time=None):
        if self.busy or not self.source:
            return
        win = tk.Toplevel(self)
        win.title(self.tr("PeakCut   /   匹配固定位置的游戏提示","PeakCut   /   Match a fixed HUD cue"))
        win.configure(bg=BG, padx=14, pady=10)
        win.transient(self)
        win.grab_set()
        tools = tk.Frame(win, bg=BG)
        tools.pack(fill="x", pady=6)
        self.label(tools, self.tr("时间（秒）  ","Time (s)   "))
        pos = self.field(tools, round(time if time is not None else float(self.left.get()), 2))
        canvas = tk.Canvas(win, width=768, height=432, highlightthickness=0, bg=CARD)
        canvas.pack()
        state = {}

        def show(delta=0):
            t = min(self.duration-.1, max(0, float(pos.get())+delta))
            pos.set(str(round(t, 3)))
            frame = engine.snapshot(self.source, t)
            rgb = frame.repeat(3, axis=1).tobytes()
            photo = tk.PhotoImage(data=b"P6\n768 432\n255\n"+rgb, format="PPM")
            state.clear()
            state.update(frame=frame, photo=photo)
            canvas.delete("all")
            canvas.create_image(0, 0, image=photo, anchor="nw")

        def drag(event):
            x, y = state["origin"]
            a,b = sorted((x, max(0, min(768,event.x))))
            c,d = sorted((y, max(0, min(432,event.y))))
            state["box"] = (a,c,b,d)
            canvas.delete("box")
            canvas.create_rectangle(a,c,b,d,outline=GREEN,width=2,tags="box")

        def search():
            if "box" not in state:
                raise ValueError("请拖动框选固定提示 / Drag to select a HUD icon")
            n, length = int(self.count.get()), int(self.seconds.get())
            if not (1 <= n <= 50 and 1 <= length <= 180):
                raise ValueError(self.tr("片段 1–50，秒数 1–180","Choose 1–50 clips and 1–180 seconds"))
            def loaded(result):
                if not result[3]:
                    self.status.config(text=self.tr("未找到匹配，保留原片段","No matches. Original clips kept."))
                    return
                self.duration, _, self.score, self.clips = result
                self.refresh()
            win.destroy()
            self.work(self.tr("正在匹配","Matching"), lambda cb: engine.find_events(
                self.source,state["frame"],state["box"],length,n,cb),loaded)

        canvas.bind("<Button-1>", lambda e: state.update(origin=(e.x,e.y)))
        canvas.bind("<B1-Motion>", drag)
        for label, step in [(self.tr("跳转","Go"),0),("− 0.2s",-.2),("+ 0.2s",.2)]:
            self.button(tools,label,lambda s=step: show(s)).pack(side="left",padx=4)
        self.button(tools,self.tr("匹配并替换选段","Match and replace clips"),search,True).pack(side="right")
        tk.Label(win,text=self.tr("拖动框选固定位置的图标或文字，避开动态背景和变化数字。","Drag around a fixed icon or text. Exclude moving backgrounds and changing numbers."),
                 bg=BG,fg=DIM).pack(pady=6)
        try:
            show()
        except Exception as exc:
            win.destroy()
            messagebox.showerror("PeakCut",local(str(exc),self.en))


    def draw(self):
        c = self.graph
        c.delete("all")
        if not self.source:
            c.create_text(24,46,text=self.tr("导入后显示全片活跃度与选段","Import a video to see activity and selected clips"),fill=DIM,anchor="w")
            return
        width = max(1,c.winfo_width())
        for a,b,_ in self.clips:
            c.create_rectangle(a/self.duration*width,0,b/self.duration*width,94,fill="#25463f",outline="")
        peak = max(.01,self.score.max())
        for x in range(0,width,4):
            lo = x*len(self.score)//width
            hi = max(lo+1,(x+4)*len(self.score)//width)
            c.create_line(x,76,x,74-63*self.score[lo:hi].max()/peak,fill=GREEN,width=2)

    def refresh(self):
        self.listing.delete(*self.listing.get_children())
        self.clips.sort()
        for i,(a,b,r) in enumerate(self.clips):
            self.listing.insert("", "end", iid=str(i),values=(i+1,stamp(a),stamp(b),local(r,self.en)))
        if self.clips:
            self.listing.selection_set("0")
        self.draw()
        self.status.config(text=self.tr("{} 段  /  {:.1f} 秒    ·    点击曲线框选事件，双击列表预览","{} clips  /  {:.1f} s    ·    Click chart to match a HUD cue. Double-click a clip to play.").format(len(self.clips),sum(b-a for a,b,_ in self.clips)) if self.clips else self.tr("没有明显高光，可输入起止秒数手动新增","No peaks found. Enter start and end times to add a clip."))

    def select(self,event):
        if self.listing.selection():
            a,b,_ = self.clips[self.index()]
            self.left.set(str(round(a,4)))
            self.right.set(str(round(b,4)))

    def index(self):
        if not self.listing.selection():
            raise ValueError("请先选中片段 / Select a clip")
        return int(self.listing.selection()[0])

    def interval(self):
        a,b = float(self.left.get()),float(self.right.get())
        if not self.source or not 0 <= a < b <= self.duration+.001:
            raise ValueError("请检查起止秒数 / Invalid interval")
        return [a,b,"手动调整 / Manual"]

    def add(self):
        self.clips.append(self.interval())
        self.refresh()

    def apply(self):
        self.clips[self.index()] = self.interval()
        self.refresh()

    def remove(self):
        self.clips.pop(self.index())
        self.refresh()

    def stop(self):
        if self.player and self.player.poll() is None:
            self.player.terminate()

    def preview(self):
        if self.busy:
            return
        self.index()
        a,b,_ = self.interval()
        self.stop()
        self.player = subprocess.Popen(["ffplay","-autoexit","-ss",str(a),"-t",str(b-a),
            "-x","900","-window_title",self.tr("PeakCut 预览","PeakCut Preview"),self.source],creationflags=engine.FLAGS)

    def save(self):
        if not self.clips:
            raise ValueError("没有片段 / No clips")
        output = filedialog.asksaveasfilename(defaultextension=".mp4", filetypes=[("MP4","*.mp4")],
            initialfile=Path(self.source).stem+"-PeakCut.mp4",confirmoverwrite=False)
        if output:
            vertical = self.vertical.get()
            def done(_):
                self.status.config(text=self.tr("导出完成","Saved"))
                if messagebox.askyesno("PeakCut",str(output)+"\n\n"+self.tr("播放成片？","Play now?")):
                    os.startfile(output)
            self.work(self.tr("正在导出","Exporting"),lambda cb: engine.export(self.source,self.clips,output,vertical,cb),done)

    def close(self):
        if not self.busy:
            self.stop()
            self.destroy()
        else:
            self.status.config(text=self.tr("任务进行中，请完成后关闭","Wait for the task to finish before closing"))


if __name__ == "__main__":
    name = Path(sys.argv[0]).stem.lower()
    english = not (locale.getlocale()[0] or "").lower().startswith(("zh","chinese"))
    if name.endswith("-en") or "--en" in sys.argv:
        english = True
    elif name.endswith("-zh") or "--zh" in sys.argv:
        english = False
    app = Studio(english)
    missing = [name for name in ["ffmpeg","ffprobe","ffplay"] if not shutil.which(name)]
    if missing:
        messagebox.showerror("PeakCut",app.tr("缺少组件：","Missing: ")+", ".join(missing)+"\nwinget install Gyan.FFmpeg")
        app.destroy()
    else:
        app.mainloop()
