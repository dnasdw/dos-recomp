"""Desktop launcher for the portable DOS Ports build."""

import os
import queue
import re
import signal
import subprocess
import sys
import threading
import tkinter as tk
from functools import cache
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import build

WINDOWS = sys.platform == "win32"
NATIVE = build.native_target()
CHECKS = {"仅编译": None, "快速测试": "--test", "完整验证": "--verify"}
PAPER, INK, MUTED = "#f4f6fa", "#16263c", "#52647c"
NAVY, TEAL = "#122338", "#087869"


@cache
def game_titles(readme):
    # Match the Game link and Build ID columns of the project README.
    if not readme.is_file():
        return {}
    rows = re.findall(r"^\| *\[([^]]+)\]\([^)]+\) *\| *`([^`]+)`",
                      readme.read_text(encoding="utf-8"), re.MULTILINE)
    return {port: title for title, port in rows}


def game_label(port):
    title = game_titles(build.ROOT / "README.md").get(port)
    if not title:
        # Local ports may not be listed yet.
        readme = build.ROOT / "games" / port / "README.md"
        if not readme.is_file():
            return port
        with readme.open(encoding="utf-8") as stream:
            title = stream.readline().lstrip("# ").strip()
    if title.endswith(")") and " (" in title:
        name, suffix = title[:-1].rsplit(" (", 1)
        title = name if suffix.casefold() == port.casefold() else suffix
    return f"{title}    ·    {port}" if title else port


def target_label(triple):
    arch, system = triple.split("-", 1)
    name = "macOS" if system == "macos" else build.SYSTEMS[system]
    cpu = "x64" if arch == "x86_64" else "Arm64"
    return f"{name}  /  {cpu}" + ("    (本机)" if triple == NATIVE else "")


def command(uv, port, directory, target, debug, check):
    # Pass paths straight to the child, never through cmd.exe or a shell.
    args = [uv, "run", "--locked", "--managed-python", "--python", "3.12", "--no-build",
            "python", "-u", "build.py", port, "--game", str(directory), "--target", target]
    if debug:
        args.append("--debug")
    if target == NATIVE and CHECKS[check]:
        args.append(CHECKS[check])
    return args


def read_output(process, events):
    with process.stdout as stream:
        for line in stream:
            events.put(line)
    events.put(process.wait())


class Builder:
    def __init__(self, root, uv):
        self.root, self.uv = root, uv
        self.process = None
        self.stopping = self.closing = False
        self.events = queue.Queue()
        self.folders = {}
        self.ports = build.game_ids()
        self.targets = [NATIVE] + [t for t in build.TARGETS if t != NATIVE]
        self.port = self.ports[0]
        self.debug = tk.BooleanVar()
        self.path = tk.StringVar()
        self.status = tk.StringVar(value="等待选择游戏目录")
        self.output = None
        root.title("DOS Ports  ·  游戏编译器")
        root.configure(bg=PAPER)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)
        self.setup_style()
        self.layout()
        root.update_idletasks()
        width, height = root.winfo_reqwidth(), root.winfo_reqheight()
        root.minsize(width, height)
        root.geometry(f"{max(width, round(760 * self.unit))}x{height}")
        self.path.trace_add("write", self.changed)
        self.changed()

    def setup_style(self):
        self.font = "Microsoft YaHei UI" if WINDOWS else "PingFang SC"
        self.mono = "Consolas" if WINDOWS else "Menlo"
        self.unit = max(1, self.root.winfo_fpixels("1i") / 96)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", font=(self.font, 10), background=PAPER, foreground=INK)
        style.configure("TLabel", foreground=MUTED)
        style.configure("Heading.TLabel", font=(self.font, 10, "bold"), foreground=INK)
        for kind in ("TEntry", "TCombobox"):
            style.configure(kind, padding=8, fieldbackground="white", bordercolor="#cbd5e1",
                            lightcolor="white", darkcolor="white", arrowsize=14)
            style.map(kind, fieldbackground=[("disabled", "#e7ecf2"), ("readonly", "white")],
                      bordercolor=[("focus", TEAL)], foreground=[("disabled", MUTED)])
        self.root.option_add("*TCombobox*Listbox.font", (self.font, 10))
        style.configure("TButton", padding=(15, 8), background="white", bordercolor="#cbd5e1",
                        lightcolor="white", darkcolor="white", focuscolor=PAPER)
        style.map("TButton", background=[("active", "#e5ebf1")],
                  foreground=[("disabled", "#8795a6")])
        for name, color, hover in (("Build", TEAL, "#04675a"), ("Stop", "#aa3939", "#942d2d")):
            key = name + ".TButton"
            style.configure(key, font=(self.font, 10, "bold"), foreground="white",
                            background=color, bordercolor=color, lightcolor=color, darkcolor=color)
            style.map(key, background=[("disabled", "#cdd6df"), ("active", hover)])
        style.configure("Horizontal.TProgressbar", background="#41ceb4", troughcolor="#dce4ec",
                        borderwidth=0, lightcolor="#41ceb4", darkcolor="#41ceb4")

    def layout(self):
        pad = round(24 * self.unit)
        header = tk.Frame(self.root, bg=NAVY, padx=pad, pady=16)
        header.grid(sticky="ew")
        size = round(34 * self.unit)
        logo = tk.Canvas(header, width=size, height=size, bg=NAVY, highlightthickness=0)
        logo.pack(side="left", padx=(0, 12))
        logo.create_rectangle(1, 1, size-1, size-1, fill="#69e0c4", outline="")
        logo.create_text(size/2, size/2, text=">_", fill=NAVY, font=(self.mono, 13, "bold"))
        tk.Label(header, text="DOS Ports", bg=NAVY, fg="white",
                 font=(self.font, 17, "bold")).pack(side="left")
        tk.Label(header, text="游戏编译器", bg=NAVY, fg="#c7d9ea",
                 font=(self.font, 11)).pack(side="left", padx=12)
        tk.Label(header, text=target_label(NATIVE).split("(")[0].strip(), bg=NAVY,
                 fg="#8ee7d5", font=(self.mono, 11)).pack(side="right")

        body = ttk.Frame(self.root, padding=(pad, 18, pad, 20))
        body.grid(sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(5, weight=1)
        form = ttk.Frame(body)
        form.grid(sticky="ew")
        form.columnconfigure(0, weight=3)
        form.columnconfigure(1, weight=2)
        for i, label in enumerate(("游戏", "目标平台")):
            ttk.Label(form, text=label, style="Heading.TLabel").grid(
                row=0, column=i, sticky="w", pady=(0, 6))
        self.game = ttk.Combobox(form, width=32, state="readonly",
                                 values=[game_label(p) for p in self.ports])
        self.game.current(0)
        self.game.grid(row=1, column=0, sticky="ew", padx=(0, 16))
        self.game.bind("<<ComboboxSelected>>", self.change_game)
        self.target = ttk.Combobox(form, width=22, state="readonly",
                                   values=[target_label(t) for t in self.targets])
        self.target.current(0)
        self.target.grid(row=1, column=1, sticky="ew")
        self.target.bind("<<ComboboxSelected>>", self.changed)

        ttk.Label(body, text="原版 DOS 游戏目录", style="Heading.TLabel").grid(
            row=1, sticky="w", pady=(16, 6))
        folder = ttk.Frame(body)
        folder.grid(row=2, sticky="ew")
        folder.columnconfigure(0, weight=1)
        self.entry = ttk.Entry(folder, textvariable=self.path)
        self.entry.bind("<Return>", lambda event: self.start())
        self.entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.browse = ttk.Button(folder, text="选择目录…", command=self.choose)
        self.browse.grid(row=0, column=1)
        options = ttk.Frame(body)
        options.grid(row=3, sticky="ew", pady=(14, 18))
        self.check = ttk.Combobox(options, values=list(CHECKS), width=11, state="readonly")
        self.check.current(0)
        self.note = ttk.Label(options)
        if build.HAS_TESTS:
            ttk.Label(options, text="编译后").pack(side="left", padx=(0, 8))
            self.check.pack(side="left")
            self.note.pack(side="left", padx=12)
        self.debug_box = ttk.Checkbutton(options, text="调试版本", variable=self.debug,
                                         command=self.changed)
        self.debug_box.pack(side="right")
        strip = ttk.Frame(body, height=round(4 * self.unit))
        strip.grid(row=4, sticky="ew")
        self.progress = ttk.Progressbar(strip)
        self.progress.place(relwidth=1, relheight=1)
        panel = tk.Frame(body, bg=NAVY, padx=12, pady=10)
        panel.grid(row=5, sticky="nsew")
        self.log = tk.Text(panel, bg=NAVY, fg="#d7e5f3", wrap="char", state="disabled",
                           width=72, height=11, font=(self.mono, 10), relief="flat",
                           highlightthickness=0, spacing1=2)
        scroll = ttk.Scrollbar(panel, command=self.log.yview)
        self.log.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.log.pack(fill="both", expand=True)
        self.write("选择游戏及其原始文件所在的目录，然后点击「开始编译」。\n"
                   "首次编译会下载工具和依赖。原版游戏文件保持不变。\n")
        footer = ttk.Frame(body)
        footer.grid(row=6, sticky="ew", pady=(18, 0))
        ttk.Label(footer, textvariable=self.status, style="Heading.TLabel").pack(side="left")
        self.action = ttk.Button(footer, command=self.start, text="开始编译", style="Build.TButton")
        self.action.pack(side="right")
        self.reveal = ttk.Button(footer, text="打开输出目录", command=self.open_output, state="disabled")
        self.reveal.pack(side="right", padx=12)

    def choose(self):
        chosen = filedialog.askdirectory(parent=self.root, mustexist=True,
                                         title=f"选择原版游戏目录 · {game_label(self.port)}")
        if chosen:
            self.path.set(chosen)
            self.entry.xview_moveto(1)

    def change_game(self, event):
        self.folders[self.port] = self.path.get()
        self.port = self.ports[self.game.current()]
        self.path.set(self.folders.get(self.port, ""))

    def changed(self, *_):
        if self.process:
            return
        native = self.targets[self.target.current()] == NATIVE
        if not native:
            self.check.current(0)
        self.progress.configure(mode="determinate", value=0)
        self.check.configure(state="readonly" if native else "disabled")
        self.note.configure(text="" if native else "跨平台编译无法在本机测试")
        self.reveal.configure(state="disabled")
        ready = bool(self.path.get().strip())
        self.status.set("准备就绪" if ready else "等待选择游戏目录")
        self.action.configure(state="normal" if ready else "disabled")

    def write(self, text, clear=False):
        follow = clear or self.log.yview()[1] >= 0.999
        self.log.configure(state="normal")
        if clear:
            self.log.delete("1.0", "end")
        self.log.insert("end", text)
        if follow:
            self.log.see("end")
        self.log.configure(state="disabled")

    def start(self):
        if self.process or not self.path.get().strip():
            return
        directory = Path(self.path.get())
        if not directory.is_dir():
            self.status.set("目录不存在，请重新选择")
            self.entry.focus_set()
            return
        target = self.targets[self.target.current()]
        debug = self.debug.get()
        self.output = build.build_directory(self.port, target, debug) / "bin"
        args = command(self.uv, self.port, directory.resolve(), target, debug, self.check.get())
        self.write(f"{self.game.get()}  /  {target}  /  {'Debug' if debug else 'Release'}\n"
                   f"{directory}\n\n", clear=True)
        self.reveal.configure(state="disabled")
        try:
            self.process = subprocess.Popen(
                args, cwd=build.ROOT, env=dict(os.environ, PYTHONUTF8="1"),
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                encoding="utf-8", errors="replace", start_new_session=not WINDOWS,
                creationflags=subprocess.CREATE_NO_WINDOW if WINDOWS else 0,
            )
        except OSError as exc:
            self.write(f"{exc}\n")
            self.status.set("无法启动编译")
            return
        self.stopping = False
        self.status.set("正在准备构建环境…")
        self.progress.configure(mode="indeterminate")
        self.progress.start(15)
        for widget in (self.game, self.entry, self.browse, self.check, self.debug_box, self.target):
            widget.configure(state="disabled")
        self.action.configure(text="停止编译", style="Stop.TButton", command=self.stop)
        threading.Thread(target=read_output, args=(self.process, self.events), daemon=True).start()
        self.root.after(60, self.poll)

    def poll(self):
        lines = []
        for _ in range(250):
            try:
                event = self.events.get_nowait()
            except queue.Empty:
                break
            if isinstance(event, int):
                self.write("".join(lines))
                self.finish(event)
                return
            if not self.stopping:
                if event.startswith("pcrecomp "):
                    self.status.set("正在生成源码…")
                elif event.startswith("Generated "):
                    self.status.set("正在编译…")
                elif event.startswith(str(self.output)) and CHECKS[self.check.get()]:
                    self.status.set("正在运行测试…")
            lines.append(event)
        if lines:
            self.write("".join(lines))
        self.root.after(60, self.poll)

    def finish(self, code):
        self.process = None
        if self.closing:
            self.root.destroy()
            return
        self.progress.stop()
        for widget in (self.entry, self.browse, self.debug_box):
            widget.configure(state="normal")
        for widget in (self.game, self.target):
            widget.configure(state="readonly")
        self.action.configure(text="开始编译", style="Build.TButton", command=self.start)
        self.changed()
        if self.stopping:
            self.status.set("已停止")
        elif code:
            self.status.set(f"编译或测试失败（{code}）")
        elif not self.output.is_dir():
            self.status.set("未找到输出目录")
        else:
            self.status.set("编译完成" if not CHECKS[self.check.get()] else "编译完成，测试通过")
            self.progress.configure(value=100)
            self.write(f"\n输出目录  {self.output}\n")
            self.reveal.configure(state="normal")

    def stop(self):
        proc = self.process
        if not proc or self.stopping or proc.poll() is not None:
            return
        try:
            if WINDOWS:
                subprocess.run([Path(os.environ["SystemRoot"]) / "System32/taskkill.exe",
                                "/PID", str(proc.pid), "/T", "/F"], check=True,
                               creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                os.killpg(proc.pid, signal.SIGTERM)
        except (OSError, subprocess.CalledProcessError) as exc:
            self.closing = False
            self.write(f"\n无法停止编译：{exc}\n")
            return
        self.stopping = True
        self.status.set("正在停止…")
        self.action.configure(state="disabled")

    def close(self):
        if not self.process:
            self.root.destroy()
        elif self.stopping:
            self.closing = True
        elif messagebox.askyesno("DOS Ports", "停止当前编译并关闭窗口？", parent=self.root):
            if self.process:
                self.closing = True
                self.stop()
            else:
                self.root.destroy()

    def open_output(self):
        try:
            if WINDOWS:
                os.startfile(self.output)
            else:
                subprocess.Popen(["/usr/bin/open", self.output])
        except OSError as exc:
            messagebox.showerror("无法打开目录", str(exc), parent=self.root)


if __name__ == "__main__":
    if sys.platform not in ("win32", "darwin"):
        raise SystemExit("The build window supports Windows and macOS only.")
    if WINDOWS:
        import ctypes

        ctypes.windll.user32.SetProcessDPIAware()
    window = tk.Tk()
    Builder(window, sys.argv[1])
    window.mainloop()
