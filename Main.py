import tkinter as tk
import tkinter.font as tkfont
import time
import threading
import cv2
import numpy as np
from PIL import ImageGrab
import os
import subprocess

# ===================== 配置区 =====================
code_path = os.path.dirname(__file__) + "/Main.py"  # 替换为你的代码文件路径
with open(code_path, "r", encoding="utf-8") as f:
    YOUR_CODE = f.read()

TYPE_DELAY = 0.005
VIDEO_FPS = 30
WINDOW_WIDTH = 1300
WINDOW_HEIGHT = 800
BG_MUSIC = "bgm.mp3"  # 把你的背景音乐放在同目录，改名 bgm.mp3
# ==================================================
class CodeEditor:
    def __init__(self, root):
        self.root = root
        self.root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.root.title("超清代码书写器")
        self.root.configure(bg="#1e1e1e")

        self.font = tkfont.Font(family="Consolas", size=18)
        self.text = tk.Text(
            root,
            bg="#1e1e1e",
            fg="#d4d4d4",
            font=self.font,
            wrap="none",
            padx=30,
            pady=30,
            insertbackground="#ffffff"
        )
        self.text.pack(fill=tk.BOTH, expand=True)
        self.text.config(state=tk.DISABLED)

        self.text.tag_configure("keyword", foreground="#569cd6")
        self.text.tag_configure("string", foreground="#ce9178")
        self.text.tag_configure("comment", foreground="#6a9955")

        self.recording = True
        self.frames = []

    def append_char(self, char):
        self.text.config(state=tk.NORMAL)
        self.text.insert(tk.END, char)
        self.text.see(tk.END)
        self.text.config(state=tk.DISABLED)
        self.root.update()
        self.highlight_syntax()

    def highlight_syntax(self):
        content = self.text.get("1.0", "end-1c")
        self.text.tag_remove("keyword", "1.0", "end")
        self.text.tag_remove("string", "1.0", "end")
        self.text.tag_remove("comment", "1.0", "end")

        i = 0
        n = len(content)
        in_str = False
        in_sin = False

        while i < n:
            c = content[i]
            pos = f"1.0+{i}c"
            if c == '"' and not in_sin:
                in_str = not in_str
                self.text.tag_add("string", pos, f"{pos}+1c")
            elif c == "'" and not in_str:
                in_sin = not in_sin
                self.text.tag_add("string", pos, f"{pos}+1c")
            elif in_str or in_sin:
                self.text.tag_add("string", pos, f"{pos}+1c")
            i += 1

        line = 1
        while True:
            line_content = self.text.get(f"{line}.0", f"{line}.end")
            if not line_content:
                break
            if "#" in line_content:
                idx = line_content.index("#")
                self.text.tag_add("comment", f"{line}.{idx}", f"{line}.end")
            line += 1

        keywords = {
            "def", "return", "if", "else", "for", "while", "import",
            "from", "class", "print", "self", "in", "range", "and", "or"
        }
        for kw in keywords:
            start = "1.0"
            while True:
                pos = self.text.search(r"\m" + kw + r"\M", start, stopindex="end", regexp=True)
                if not pos:
                    break
                self.text.tag_add("keyword", pos, f"{pos}+{len(kw)}c")
                start = f"{pos}+{len(kw)}c"

    def start_record(self):
        def _record():
            while self.recording:
                x = self.root.winfo_rootx()
                y = self.root.winfo_rooty()
                w = self.root.winfo_width()
                h = self.root.winfo_height()
                img = ImageGrab.grab(bbox=(x, y, x + w, y + h))
                frame = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
                self.frames.append(frame)
                time.sleep(1 / VIDEO_FPS)
        threading.Thread(target=_record, daemon=True).start()

    def save_video(self):
        self.recording = False
        time.sleep(0.5)
        if self.frames:
            h, w = self.frames[0].shape[:2]
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter("temp_video.mp4", fourcc, VIDEO_FPS, (w, h))
            for f in self.frames:
                out.write(f)
            out.release()
            print("✅ 视频录制完成！")

def add_audio_cropped():
    try:
        # 获取视频时长（秒）
        probe = subprocess.run(
            [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=duration", "-of", "default=noprint_wrappers=1:nokey=1",
                "temp_video.mp4"
            ],
            capture_output=True, text=True
        )
        duration = probe.stdout.strip()
        print(f"📽️ 视频时长：{duration}s，音乐将自动裁剪到该长度")

        # 关键：-t 自动截断音乐到视频长度
        command = [
            "ffmpeg", "-i", "temp_video.mp4", "-i", BG_MUSIC,
            "-t", duration,          # 音乐严格跟视频同长
            "-c:v", "copy", "-c:a", "aac", "-y", "code_final.mp4"
        ]
        subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("✅ 音乐已自动裁剪，最终视频：code_final.mp4")
    except Exception as e:
        print("\n=== 未找到 ffmpeg，使用手动方案 ===")
        print("视频已保存为 temp_video.mp4，用剪映添加音乐即可自动对齐！")

def main():
    root = tk.Tk()
    app = CodeEditor(root)

    def task():
        time.sleep(0.5)
        app.start_record()
        for c in YOUR_CODE:
            app.append_char(c)
            time.sleep(TYPE_DELAY)
        time.sleep(2)
        app.save_video()
        root.destroy()
        add_audio_cropped()

    root.after(500, task)
    root.mainloop()

if __name__ == "__main__":
    main()