"""Windows desktop interface for Codex Proxy Patch."""

import ctypes
import locale
import os
from pathlib import Path
import tkinter as tk

import patch


WIDTH, HEIGHT = 592, 620
INK, MUTED, BLUE = "#132440", "#50647e", "#0758d9"
CARD, PAGE = "#f7faff", "#eaf2ff"
ASSETS = Path(__file__).resolve().parent / "assets"
APP_ID = "Aoobex.CodexProxyPatch"

COPY = {
    "headline": ("Codex 代理补丁", "Codex Proxy Patch"),
    "subtitle": ("为 Codex 的连接配置本机 HTTP 代理。", "Route Codex connections through your local HTTP proxy."),
    "ready": ("未安装", "Not installed"),
    "installed": ("已安装", "Installed"),
    "legacy": ("检测到旧补丁", "Existing patch detected"),
    "conflict": ("需要检查配置", "Review settings"),
    "ready_detail": ("安装后完全退出并重新启动 Codex。", "Quit and reopen Codex after installing."),
    "installed_detail": ("完全退出并重新启动 Codex 以应用更改。", "Quit and reopen Codex to apply the change."),
    "legacy_detail": ("接管当前三行配置后，即可在这里一键卸载。", "Adopt the three existing settings to enable one-click removal."),
    "conflict_detail": ("检测到其他代理设置或补丁块已被修改。", "The file contains other proxy settings or a modified patch block."),
    "extra": ("补丁之外还有代理设置，卸载时会保留。", "Proxy settings outside the patch will be preserved."),
    "endpoint_label": ("代理地址", "Proxy address"),
    "detect": ("自动检测", "Auto-detect"),
    "install": ("安装补丁", "Install patch"),
    "adopt": ("接管旧补丁", "Adopt existing patch"),
    "uninstall": ("卸载补丁", "Uninstall patch"),
    "config": ("配置文件", "Configuration file"),
    "folder": ("打开目录", "Open folder"),
    "refresh": ("刷新", "Refresh"),
    "did_install": ("安装成功。重启 Codex 后生效。", "Installed. Restart Codex to apply."),
    "did_adopt": ("已接管，现可一键卸载。", "Adopted. One-click removal is available."),
    "did_uninstall": ("已卸载。重启 Codex 后生效。", "Uninstalled. Restart Codex to apply."),
    "endpoint": ("请输入本机 HTTP 代理地址，例如 127.0.0.1:7890。", "Enter a local HTTP proxy, such as 127.0.0.1:7890."),
    "detected": ("已读取 Windows 系统代理。", "Windows proxy detected."),
    "undetected": ("未检测到固定的本机 HTTP 代理，请手动输入。", "No fixed local HTTP proxy found. Enter its address manually."),
    "closed": ("代理端口未响应。请启动代理后重试。", "Proxy port is not responding. Start your proxy and retry."),
    "changed": ("配置已变化。请核对状态后重试。", "The file changed. Review its status and try again."),
    "busy": ("另一个窗口正在修改此文件。", "Another window is updating this file."),
    "link": ("配置文件是链接，无法安全修改。", "The configuration file is a link."),
    "encoding": ("配置文件需要使用 UTF-8 编码。", "The configuration file must use UTF-8."),
    "io": ("无法访问配置文件或目录。请检查权限。", "Cannot access the configuration file or folder. Check permissions."),
    "checking": ("正在检查代理端口…", "Checking the proxy port…"),
}


def rounded(canvas, x, y, w, h, radius, **options):
    right, bottom = x + w, y + h
    points = [x + radius, y, right - radius, y, right, y, right, y + radius,
              right, bottom - radius, right, bottom, right - radius, bottom,
              x + radius, bottom, x, bottom, x, bottom - radius, x, y + radius, x, y]
    options.setdefault("outline", "")
    return canvas.create_polygon(points, smooth=True, splinesteps=32, **options)


def font(size, weight="normal", text=""):
    family = "Microsoft YaHei UI" if any("\u4e00" <= letter <= "\u9fff" for letter in text) else "Segoe UI"
    return (family, -size, weight)


class GlassButton(tk.Canvas):
    def __init__(self, parent, width, height, command):
        super().__init__(parent, width=width, height=height, bd=0, highlightthickness=0,
                         bg=CARD, takefocus=True, cursor="hand2")
        self.width, self.height = width, height
        self.command = command
        self.label, self.style = "", "quiet"
        self.enabled, self.hover, self.pressed = True, False, False
        self.inset, self.animation = 2.0, None
        try:
            animations = ctypes.c_int()
            ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(animations), 0)
            self.animate = bool(animations.value)
        except (AttributeError, OSError):
            self.animate = False
        self.bind("<Enter>", lambda _: self.interact(hover=True))
        self.bind("<Leave>", lambda _: self.interact(hover=False, pressed=False))
        self.bind("<FocusIn>", lambda _: self.paint())
        self.bind("<FocusOut>", lambda _: self.paint())
        self.bind("<ButtonPress-1>", self.press)
        self.bind("<ButtonRelease-1>", self.release)
        self.bind("<Return>", self.activate)
        self.bind("<space>", self.activate)

    def configure_action(self, label, style="quiet", enabled=True):
        self.label, self.style, self.enabled = label, style, enabled
        self.configure(takefocus=enabled, cursor="hand2" if enabled else "arrow")
        self.paint()

    def interact(self, **changes):
        for name, value in changes.items():
            setattr(self, name, value)
        if self.animation is not None:
            self.after_cancel(self.animation)
        self.animation = None
        self.slide()

    def slide(self):
        destination = 5.0 if self.pressed else 2.0
        self.inset += (destination - self.inset) * .38
        if not self.animate or abs(destination - self.inset) < .15:
            self.inset = destination
            self.animation = None
        else:
            self.animation = self.after(15, self.slide)
        self.paint()

    def press(self, _):
        if self.enabled:
            self.focus_set()
            self.interact(pressed=True)

    def release(self, event):
        invoke = self.pressed and 0 <= event.x < self.width and 0 <= event.y < self.height
        self.interact(pressed=False)
        if invoke:
            self.activate()

    def activate(self, _=None):
        if self.enabled:
            self.command()

    def paint(self):
        self.delete("all")
        base, hover, fg = {
            "primary": ("#1264ec", "#084fc6", "#ffffff"),
            "danger": ("#ffe9ec", "#ffdce1", "#a4223b"),
            "quiet": ("#e9f1ff", "#dbe9ff", BLUE),
        }[self.style]
        if not self.enabled:
            base, hover, fg = "#e9eef6", "#e9eef6", "#62738c"
        inset = self.inset
        outline = BLUE if self.focus_get() == self else ""
        rounded(self, inset, inset, self.width - inset * 2, self.height - inset * 2,
                self.height / 2, fill=hover if self.hover else base, outline=outline, width=2)
        self.create_line(self.width * .25, inset + 3, self.width * .75, inset + 3,
                         fill="#ffffff" if self.style != "primary" else "#78aaff", width=1)
        self.create_text(self.width / 2, self.height / 2, text=self.label, fill=fg,
                         font=font(16 if self.height > 38 else 13, "bold", self.label))


class App:
    def __init__(self, root):
        self.root = root
        self.path = patch.home_path()
        self.english = not locale.getlocale()[0] or not locale.getlocale()[0].lower().startswith(("zh", "chinese"))
        self.state = patch.State("ready")
        self.action = "install"
        self.message = ""
        self.busy = False
        self.endpoint = tk.StringVar(value=patch.system_proxy())
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bd=0, highlightthickness=0, bg=PAGE)
        self.canvas.pack()
        self.draw_background()
        self.lang = self.button(473, 22, 89, 33, self.toggle_language, PAGE)
        self.refresh_button = self.button(472, 151, 77, 32, self.refresh)
        self.detect = self.button(431, 286, 119, 34, self.detect_proxy)
        self.entry = tk.Entry(self.canvas, textvariable=self.endpoint, relief="flat", bd=0,
                              bg="#edf4ff", fg=INK, disabledbackground="#edf4ff", disabledforeground=MUTED,
                              insertbackground=BLUE, font=("Consolas", -17))
        self.canvas.create_window(58, 348, anchor="nw", window=self.entry, width=476, height=32)
        self.entry.bind("<Return>", lambda _: self.run())
        self.main_button = self.button(41, 402, 510, 54, self.run)
        self.folder = self.button(437, 518, 114, 32, self.open_folder)
        self.refresh()

    def tr(self, key):
        return COPY[key][int(self.english)]

    def button(self, x, y, width, height, command, bg=CARD):
        button = GlassButton(self.canvas, width, height, command)
        button.configure(bg=bg)
        self.canvas.create_window(x, y, anchor="nw", window=button)
        return button

    def draw_background(self):
        c = self.canvas
        # A cool gradient and specular highlights give the controls a glass-like surface.
        for y in range(HEIGHT):
            mix = y / HEIGHT
            color = "#%02x%02x%02x" % (int(228 + 15 * mix), int(239 + 9 * mix), 255)
            c.create_line(0, y, WIDTH, y, fill=color)
        for x, y, w, h in ((26, 137, 540, 108), (26, 271, 540, 200), (26, 502, 540, 92)):
            rounded(c, x, y + 5, w, h, 27, fill="#dce8fa")
            rounded(c, x, y, w, h, 27, fill=CARD, outline="white", width=2)
        rounded(c, 42, 339, 508, 50, 17, fill="#edf4ff", outline="#dbe7fa", width=1)
        self.brand_icon = tk.PhotoImage(file=ASSETS / "codex-proxy.png")
        c.create_image(28, 29, image=self.brand_icon, anchor="nw")

    def label(self, x, y, text, size, color=INK, bold=False, width=None):
        self.canvas.create_text(x, y, text=text, fill=color, anchor="nw", width=width or 0,
                                font=font(size, "bold" if bold else "normal", text), tags="labels")

    def paint(self):
        c = self.canvas
        c.delete("labels")
        kind = self.state.kind
        self.root.title(self.tr("headline"))
        self.label(106, 37, self.tr("headline"), 31, bold=True)
        self.label(106, 84, self.tr("subtitle"), 15, MUTED)
        status = {"installed": "#12805b", "legacy": "#9a5a1d", "conflict": "#aa3447", "ready": BLUE}[kind]
        c.create_oval(45, 165, 56, 176, fill=status, outline="", tags="labels")
        self.label(67, 156, self.tr(kind), 21, status, True)
        detail = "extra" if self.state.extra else f"{kind}_detail"
        self.label(44, 199, self.tr(detail), 15, MUTED, width=500)
        self.label(45, 292, self.tr("endpoint_label"), 17, bold=True)
        self.label(45, 519, self.tr("config"), 16, bold=True)
        self.label(45, 554, str(self.path), 13, MUTED, width=500)
        if self.message:
            self.label(38, 475, self.tr(self.message), 14, BLUE, width=520)
        self.lang.configure_action("中文" if self.english else "English")
        self.refresh_button.configure_action(self.tr("refresh"), enabled=not self.busy)
        self.detect.configure_action(self.tr("detect"), enabled=kind == "ready" and not self.busy)
        self.folder.configure_action(self.tr("folder"))
        self.entry.configure(state="normal" if kind == "ready" and not self.busy else "disabled")
        self.action = {"installed": "uninstall", "legacy": "adopt"}.get(kind, "install")
        self.main_button.configure_action(self.tr(self.action), "danger" if kind == "installed" else "primary",
                                          enabled=kind != "conflict" and not self.busy)

    def toggle_language(self):
        self.english = not self.english
        self.paint()

    def show_error(self, error):
        if isinstance(error, patch.PatchError):
            self.message = str(error)
        else:
            self.message = "encoding" if isinstance(error, UnicodeError) else "io"

    def refresh(self, keep_message=False):
        if not keep_message:
            self.message = ""
        try:
            self.state = patch.status(self.path)
            if self.state.endpoint:
                self.endpoint.set(self.state.endpoint)
        except (patch.PatchError, OSError, UnicodeError) as error:
            self.state = patch.State("conflict")
            self.show_error(error)
        self.paint()

    def detect_proxy(self):
        endpoint = patch.system_proxy()
        if endpoint:
            self.endpoint.set(endpoint)
        self.message = "detected" if endpoint else "undetected"
        self.paint()

    def open_folder(self):
        try:
            folder = self.path.parent if self.path.parent.is_dir() else self.path.parent.parent
            os.startfile(folder)
        except OSError as error:
            self.show_error(error)
            self.paint()

    def run(self):
        if self.busy or self.state.kind == "conflict":
            return
        selected = self.endpoint.get()
        action = self.action
        if action == "install":
            try:
                selected = patch.proxy_endpoint(selected)
            except patch.PatchError as error:
                self.show_error(error)
                self.paint()
                return
            self.message, self.busy = "checking", True
            self.paint()
            self.root.after(30, lambda: self.finish(action, selected))
        else:
            self.finish(action, selected)

    def finish(self, action, selected):
        self.busy = False
        try:
            if action == "install" and not patch.is_listening(selected):
                raise patch.PatchError("closed")
            patch.apply(self.path, action, selected)
            self.message = f"did_{action}"
        except (patch.PatchError, OSError, UnicodeError) as error:
            self.show_error(error)
        self.refresh(keep_message=True)


def main():
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ctypes.c_wchar_p(APP_ID))
    root = tk.Tk()
    icon_file = str(ASSETS / "codex-proxy.ico")
    root.iconbitmap(icon_file)
    root.iconbitmap(default=icon_file)
    root.resizable(False, False)
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
