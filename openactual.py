"""OpenActual: a small open source stand-in for InterActual Player (Windows 11)."""
import ctypes, json, os, sys, traceback

if sys.stdout is None:  # started by the shortcut (pythonw): keep errors in a log
    _dir = os.path.join(os.environ.get("APPDATA", "."), "OpenActual")
    os.makedirs(_dir, exist_ok=True)
    sys.stdout = sys.stderr = open(os.path.join(_dir, "log.txt"), "w", buffering=1)

import discserver

APPDATA = os.path.join(os.environ.get("APPDATA", "."), "OpenActual")
BOOKMARKS = os.path.join(APPDATA, "bookmarks.json")
for d in (r"C:\Program Files\VideoLAN\VLC",):
    if os.path.isdir(d):
        os.add_dll_directory(d)
        os.environ.setdefault("PYTHON_VLC_LIB_PATH", os.path.join(d, "libvlc.dll"))

import vlc
import webview
import clr
clr.AddReference("System.Windows.Forms")
clr.AddReference("System.Drawing")
from System import Action
from System.Windows import Forms
from System.Drawing import Color


class Player:
    def __init__(self, root):
        self.root = root
        self.vlc = vlc.Instance("--no-video-title-show", *([] if os.environ.get("OPENACTUAL_DEBUG") else ["--quiet"]))
        self.mp = self.vlc.media_player_new()
        self.window = None
        self.full = False
        self.loaded = False

    # ---- UI ----------------------------------------------------------------
    def ui(self, fn):
        form = self.window.native
        if form.InvokeRequired:
            form.BeginInvoke(Action(fn))
        else:
            fn()

    def build_ui(self):
        def make():
            form = self.window.native
            self.panel = Forms.Panel()
            self.panel.BackColor = Color.Black
            self.panel.Dock = getattr(Forms.DockStyle, "Fill")
            self.panel.Visible = False
            self.bar = Forms.FlowLayoutPanel()
            self.bar.Dock = Forms.DockStyle.Bottom
            self.bar.Height = 68
            self.bar.BackColor = Color.Silver
            buttons = [
                ("Disc Home", self.home), ("DVD Menu", self.dvd_menu), ("Play", self.play),
                ("Pause", self.pause), ("Stop", self.stop), ("<< Ch", self.prev), ("Ch >>", self.next),
                ("-10s", lambda: self.skip(-10)), ("+10s", lambda: self.skip(10)),
                ("Left", lambda: self.nav(3)), ("Up", lambda: self.nav(1)), ("Down", lambda: self.nav(2)),
                ("Right", lambda: self.nav(4)), ("Enter", lambda: self.nav(0)),
                ("Titles", self.title_menu), ("Chapters", self.chapter_menu),
                ("Audio", self.audio_menu), ("Subtitles", self.sub_menu), ("Mute", self.mp.audio_toggle_mute),
                ("Vol -", lambda: self.volume(-10)), ("Vol +", lambda: self.volume(10)),
                ("Snapshot", self.snapshot), ("Bookmark", self.save_mark), ("Go to mark", self.load_mark),
                ("Full screen", self.toggle_full),
            ]
            for text, fn in buttons:
                b = Forms.Button()
                b.Text = text
                b.AutoSize = True
                b.Click += (lambda f: lambda s, e: f())(fn)
                self.bar.Controls.Add(b)
            form.Controls.Add(self.panel)
            form.Controls.Add(self.bar)
            self.panel.BringToFront()
            self.mp.set_hwnd(self.panel.Handle.ToInt64())
            self.mp.video_set_mouse_input(True)   # click DVD menu items
            self.mp.video_set_key_input(False)    # keys are handled below
            self.down = set()
            self.timer = Forms.Timer()
            self.timer.Interval = 30
            self.timer.Tick += lambda s, e: self.poll_keys()
            self.timer.Start()
        self.ui(make)

    def show_video(self, on):
        self.ui(lambda: setattr(self.panel, "Visible", on))

    def home(self):
        self.stop()
        self.window.load_url(self.url)

    # ---- playback ----------------------------------------------------------
    def ensure(self):
        if not self.loaded:
            drive = self.root.replace("\\", "/")
            self.mp.set_media(self.vlc.media_new("dvd:///" + drive))
            self.loaded = True

    def play(self):
        self.ensure()
        self.show_video(True)
        self.mp.play()

    def pause(self):
        self.mp.set_pause(1)

    def stop(self):
        self.mp.stop()
        self.loaded = False
        self.show_video(False)

    def seek_to(self, title, chapter=None, ms=None):
        self.play()

        def later(tries=0):
            import threading
            if self.mp.get_state() != vlc.State.Playing and tries < 40:
                return threading.Timer(0.25, later, (tries + 1,)).start()
            self.mp.set_title(title)
            if chapter is not None:
                threading.Timer(0.5, lambda: self.mp.set_chapter(max(chapter - 1, 0))).start()
            if ms is not None:
                threading.Timer(0.5, lambda: self.mp.set_time(ms)).start()
        later()

    def dvd_menu(self):
        self.stop()
        self.play()

    def prev(self):
        self.mp.previous_chapter()

    def next(self):
        self.mp.next_chapter()

    def skip(self, secs):
        self.mp.set_time(max(self.mp.get_time() + secs * 1000, 0))

    def nav(self, code):
        self.mp.navigate(code)

    def volume(self, step):
        self.mp.audio_set_volume(min(max(self.mp.audio_get_volume() + step, 0), 125))

    # ---- keyboard ----------------------------------------------------------
    # Polled, because focus may sit in VLC's own video window or the web view.
    def poll_keys(self):
        u = ctypes.windll.user32
        pid = ctypes.c_ulong()
        u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(pid))
        active = pid.value == os.getpid()
        video = self.panel.Visible
        keys = {
            0x25: lambda: self.nav(3), 0x26: lambda: self.nav(1), 0x28: lambda: self.nav(2),
            0x27: lambda: self.nav(4), 0x0D: lambda: self.nav(0),           # arrows, Enter
            0x20: self.mp.pause,                                            # Space
            0x21: self.prev, 0x22: self.next,                               # Page Up/Down
            0xBC: lambda: self.skip(-10), 0xBE: lambda: self.skip(10),      # , .
            0x4D: self.mp.audio_toggle_mute,                                # M
            0x7A: self.toggle_full,                                         # F11
            0x1B: lambda: self.toggle_full(False),                          # Esc
        }
        for code, action in keys.items():
            pressed = bool(u.GetAsyncKeyState(code) & 0x8000)
            if pressed and code not in self.down:
                self.down.add(code)
                if active and (video or code in (0x7A, 0x1B)):
                    action()
            elif not pressed:
                self.down.discard(code)

    # ---- pick lists --------------------------------------------------------
    def popup(self, entries, current):
        menu = Forms.ContextMenuStrip()
        if not entries:
            entries = [(None, "Nothing to pick yet. Start playback first.", None)]
        for key, label, action in entries:
            item = Forms.ToolStripMenuItem(label)
            item.Checked = key is not None and key == current
            if action:
                item.Click += (lambda f: lambda s, e: f())(action)
            menu.Items.Add(item)
        self.menu = menu  # keep a reference while it is open
        menu.Show(Forms.Cursor.Position)

    def tracks(self, desc, put):
        return [(i, name.decode("utf-8", "replace"), (lambda i=i: put(i))) for i, name in (desc() or [])]

    def audio_menu(self):
        self.popup(self.tracks(self.mp.audio_get_track_description, self.mp.audio_set_track),
                   self.mp.audio_get_track())

    def sub_menu(self):
        self.popup(self.tracks(self.mp.video_get_spu_description, self.mp.video_set_spu),
                   self.mp.video_get_spu())

    def title_menu(self):
        self.popup([(i, "DVD menu" if i == 0 else "Title %d" % i, (lambda i=i: self.mp.set_title(i)))
                    for i in range(max(self.mp.get_title_count(), 0))], self.mp.get_title())

    def chapter_menu(self):
        self.popup([(i, "Chapter %d" % (i + 1), (lambda i=i: self.mp.set_chapter(i)))
                    for i in range(max(self.mp.get_chapter_count(), 0))], self.mp.get_chapter())

    def snapshot(self):
        folder = os.path.join(os.path.expanduser("~"), "Pictures")
        self.mp.video_take_snapshot(0, folder, 0, 0)

    def save_mark(self):
        if self.mp.get_time() >= 0:
            os.makedirs(APPDATA, exist_ok=True)
            with open(BOOKMARKS, "w") as f:
                json.dump({"title": self.mp.get_title(), "ms": self.mp.get_time()}, f)

    def load_mark(self):
        if os.path.isfile(BOOKMARKS):
            with open(BOOKMARKS) as f:
                m = json.load(f)
            self.seek_to(m["title"], ms=m["ms"])

    def toggle_full(self, on=None):
        on = (not self.full) if on is None else on
        if on != self.full:
            self.full = on
            self.window.toggle_fullscreen()

    # ---- InterActual API ---------------------------------------------------
    def state(self):
        s = self.mp.get_state()
        play = 1 if s == vlc.State.Playing else 2 if s == vlc.State.Paused else 0
        title = max(self.mp.get_title(), 0)
        return {"PlayState": play, "TitleNumber": title, "ChapterNumber": max(self.mp.get_chapter(), 0) + 1,
                "Domain": 5 if play and title > 0 else 2 if play else 1,
                "Elapsed": max(self.mp.get_time(), 0) // 1000, "Total": max(self.mp.get_length(), 0) // 1000}

    def launch(self, path, param=""):
        file = discserver.inside(self.root, path)
        if file and file.lower().endswith(".exe"):
            q = "Run this program from the disc?\n\n" + file
            if self.window.create_confirmation_dialog("OpenActual", q):
                os.startfile(file, arguments=str(param or ""))

    def call(self, name, args):
        n = [int(a) for a in args if str(a).lstrip("-").isdigit()]
        if name == "Play": self.play()
        elif name == "Pause": self.pause()
        elif name == "Stop": self.stop()
        elif name == "PlayTitle" and n: self.seek_to(n[0])
        elif name == "PlayChapter" and len(n) > 1: self.seek_to(n[0], chapter=n[1])
        elif name == "PlayTime" and len(n) > 3: self.seek_to(n[0], ms=(n[1] * 3600 + n[2] * 60 + n[3]) * 1000)
        elif name == "NextPG": self.next()
        elif name == "PrevPG": self.prev()
        elif name == "Rewind": self.skip(-10)
        elif name == "FastForward": self.skip(10)
        elif name == "FullScreen" and n: self.toggle_full(bool(n[0]))
        elif name == "ShowControls": self.ui(lambda: setattr(self.bar, "Visible", True))
        elif name == "HideControls": self.ui(lambda: setattr(self.bar, "Visible", False))
        elif name == "Launch" and args: self.launch(*args[:2])


def find_disc():
    if len(sys.argv) > 1:
        return sys.argv[1]
    for letter in "VDEFGHIJKLMNOPQRSTUWXYZ":
        if os.path.isdir(letter + ":\\VIDEO_TS"):
            return letter + ":\\"
    return None


def main():
    root = find_disc()
    if not root:
        Forms.MessageBox.Show("No DVD found. Mount the ISO or insert the disc, then start again.", "OpenActual")
        return
    p = Player(root)
    srv, _ = discserver.start(root, p.call, p.state)
    base = "http://127.0.0.1:%d/" % srv.server_address[1]
    has_rom = discserver.inside(root, "common/win/index.htm")
    p.url = base + ("common/win/index.htm" if has_rom else "")
    p.window = webview.create_window("OpenActual", p.url if has_rom else None,
                                     html=None if has_rom else "<body style='background:#000;color:#ccc'>Press DVD Menu</body>",
                                     width=900, height=640, background_color="#000000")
    p.window.events.shown += p.build_ui
    webview.start(gui="edgechromium")
    p.mp.stop()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        Forms.MessageBox.Show(traceback.format_exc(), "OpenActual error")
        sys.exit(1)
