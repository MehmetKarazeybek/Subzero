# -*- coding: utf-8 -*-
"""Ortak sabitler, ayarlar, Win32 yardımcıları ve sprite üreticileri."""
import sys, os, math, random, json, ctypes
from collections import deque
from ctypes import wintypes
from PyQt5.QtCore import Qt, QPointF, QRectF
from PyQt5.QtGui import (QPixmap, QPainter, QColor, QRadialGradient, QLinearGradient,
                         QPen, QBrush, QPolygonF, QPainterPath)

MAXF = 1000
STEP = 2
ADD = 7.0
MAX_WIN = 18
MAX_GROUND = 24
SPLAT_SPEED = 1500
MAX_PARTICLES = 2200
TREE_W, TREE_H = 300, 440
HERE = os.path.dirname(os.path.abspath(__file__))
CFG_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "KarYilbasi")
CFG_FILE = os.path.join(CFG_DIR, "ayarlar.json")
LIGHT_COLORS = [(255, 60, 50), (255, 200, 60), (70, 170, 255), (90, 255, 120), (255, 120, 220)]

DEFAULTS = dict(snow_on=True, amount=550, speed=1.0, wind=1.0, size=1.0,
                accumulate=True, accum_rate=1.0, snowballs=True, lights=True,
                tree_wiggle=True, plow_on=True, heli_on=True, clean_thr=45,
                sleigh_on=True, sleigh_every=90, penguin_on=True, footprints=True)


def load_cfg():
    cfg = dict(DEFAULTS)
    try:
        with open(CFG_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
        for k, dv in DEFAULTS.items():
            v = d.get(k)
            if v is None:
                continue
            if isinstance(dv, bool):
                if isinstance(v, bool):
                    cfg[k] = v
            elif isinstance(v, (int, float)) and not isinstance(v, bool):
                cfg[k] = type(dv)(v)
    except Exception:
        pass
    return cfg


def save_cfg(cfg):
    try:
        os.makedirs(CFG_DIR, exist_ok=True)
        with open(CFG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ----------------------------- WIN32 -----------------------------
user32 = ctypes.windll.user32
dwmapi = ctypes.windll.dwmapi
EnumProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsIconic.argtypes = [wintypes.HWND]
user32.IsZoomed.argtypes = [wintypes.HWND]
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_int]
user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.EnumWindows.argtypes = [EnumProc, wintypes.LPARAM]
user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short
dwmapi.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
SKIP_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd",
                "Windows.UI.Core.CoreWindow", "NotifyIconOverflowWindow"}


def to_signed(v):
    v &= 0xFFFFFFFF
    return v - 0x100000000 if v >= 0x80000000 else v


def rect_of(hwnd):
    """Pencerenin gerçek (gölgesiz) dikdörtgeni; her karede ucuzca çağrılır."""
    rc = wintypes.RECT()
    if dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(rc), ctypes.sizeof(rc)) != 0:
        if not user32.GetWindowRect(hwnd, ctypes.byref(rc)):
            return None
    return (rc.left, rc.top, rc.right, rc.bottom)


class Win:
    __slots__ = ("h", "l", "t", "r", "b", "target")


def enum_windows(skip_hwnd, sw, work_h):
    res = []
    cls_buf = ctypes.create_unicode_buffer(256)

    def cb(hwnd, lp):
        try:
            if hwnd == skip_hwnd or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                return True
            if user32.GetWindowLongW(hwnd, -20) & 0x80:
                return True
            cloaked = wintypes.DWORD(0)
            dwmapi.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(cloaked), 4)
            if cloaked.value:
                return True
            user32.GetClassNameW(hwnd, cls_buf, 256)
            if cls_buf.value in SKIP_CLASSES or user32.GetWindowTextLengthW(hwnd) == 0:
                return True
            r = rect_of(hwnd)
            if not r:
                return True
            w, h = r[2] - r[0], r[3] - r[1]
            if w < 120 or h < 60:
                return True
            o = Win()
            o.h, o.l, o.t, o.r, o.b = hwnd, r[0], r[1], r[2], r[3]
            full = bool(user32.IsZoomed(hwnd)) or (w >= sw - 16 and h >= work_h - 16)
            o.target = (not full) and r[1] > 30
            res.append(o)
        except Exception:
            pass
        return True

    user32.EnumWindows(EnumProc(cb), 0)
    return res


def subtract(ivs, a, b):
    out = []
    for l, r in ivs:
        if b <= l or a >= r:
            out.append((l, r))
            continue
        if a > l:
            out.append((l, a))
        if b < r:
            out.append((b, r))
    return out


# ----------------------------- VERİ SINIFLARI -----------------------------
class Surface:
    __slots__ = ("key", "left", "top", "width", "ivs", "maxh", "phase")

    def __init__(self, key, left, top, width, ivs, maxh):
        self.key, self.left, self.top, self.width, self.ivs, self.maxh = key, left, top, width, ivs, maxh
        self.phase = (hash(str(key)) % 628) / 100.0


class Flake:
    __slots__ = ("x", "y", "z", "spd", "ph", "fr", "rot", "rs", "crystal", "bucket", "alive", "rankp")


class Ball:
    __slots__ = ("x", "y", "vx", "vy", "r", "area", "held", "ang", "hist", "clumps",
                 "rest", "skey", "sball", "rel", "gx", "gy", "dead")


class Particle:
    """kind 0: kar damlası (hacim biriktirir) | 1: kar kütlesi (döner, düşünce toza dağılır) | 2: toz"""
    __slots__ = ("x", "y", "vx", "vy", "r", "age", "life", "vol", "skip", "kind", "rot", "vrot", "spr")


class Decal:
    __slots__ = ("hwnd", "rx", "ry", "born", "life", "blobs")


class Snowman:
    __slots__ = ("skey", "rel", "parts", "last")


def new_ball(x, y, r):
    b = Ball()
    b.x, b.y, b.vx, b.vy = x, y, 0.0, 0.0
    b.r = r
    b.area = math.pi * r * r
    b.held = False
    b.ang = random.uniform(0, 360)
    b.hist = deque(maxlen=14)
    b.clumps = [(random.uniform(0, 6.28), random.uniform(0.1, 0.7), random.uniform(0.12, 0.3))
                for _ in range(7)]
    b.rest, b.skey, b.sball, b.rel = False, None, None, 0.0
    b.gx = b.gy = 0.0
    b.dead = False
    return b


# ----------------------------- SPRITE'LAR -----------------------------
def make_dot(r, soft):
    s = int(math.ceil(r * 2 * soft + 4))
    pm = QPixmap(s, s)
    pm.fill(Qt.transparent)
    g = QRadialGradient(s / 2.0, s / 2.0, s / 2.0)
    core = min(0.95, r / (s / 2.0))
    g.setColorAt(0, QColor(255, 255, 255, 255))
    g.setColorAt(core * 0.55, QColor(255, 255, 255, 235))
    g.setColorAt(core, QColor(250, 252, 255, 120))
    g.setColorAt(1, QColor(255, 255, 255, 0))
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(g))
    p.drawEllipse(0, 0, s, s)
    p.end()
    return pm


def make_crystal(sz=40):
    pm = QPixmap(sz, sz)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(sz / 2.0, sz / 2.0)
    pen = QPen(QColor(255, 255, 255, 240), 1.6)
    pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)
    R = sz / 2.0 - 3
    for k in range(6):
        p.save()
        p.rotate(k * 60)
        p.drawLine(QPointF(0, 0), QPointF(0, -R))
        for br, ln in ((0.45, 0.32), (0.72, 0.24)):
            y = -R * br
            p.drawLine(QPointF(0, y), QPointF(-R * ln, y - R * ln * 0.8))
            p.drawLine(QPointF(0, y), QPointF(R * ln, y - R * ln * 0.8))
        p.restore()
    g = QRadialGradient(0, 0, sz * 0.28)
    g.setColorAt(0, QColor(255, 255, 255, 200))
    g.setColorAt(1, QColor(255, 255, 255, 0))
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(g))
    p.drawEllipse(QPointF(0, 0), sz * 0.28, sz * 0.28)
    p.end()
    return pm


def make_glow(size, color, strong=1.0):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    c = QColor(*color)
    g = QRadialGradient(size / 2.0, size / 2.0, size / 2.0)
    g.setColorAt(0.0, QColor(255, 255, 255, int(255 * strong)))
    g.setColorAt(0.12, QColor(c.red(), c.green(), c.blue(), int(240 * strong)))
    g.setColorAt(0.4, QColor(c.red(), c.green(), c.blue(), int(70 * strong)))
    g.setColorAt(1.0, QColor(c.red(), c.green(), c.blue(), 0))
    p = QPainter(pm)
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(g))
    p.drawEllipse(0, 0, size, size)
    p.end()
    return pm


def make_puff(s=32):
    """Yumuşak beyaz toz lekesi."""
    pm = QPixmap(s, s)
    pm.fill(Qt.transparent)
    g = QRadialGradient(s / 2.0, s / 2.0, s / 2.0)
    g.setColorAt(0, QColor(255, 255, 255, 230))
    g.setColorAt(0.5, QColor(246, 250, 255, 120))
    g.setColorAt(1, QColor(240, 246, 255, 0))
    p = QPainter(pm)
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(g))
    p.drawEllipse(0, 0, s, s)
    p.end()
    return pm


def make_chunk(seed, sz=40):
    """Düzensiz, gölgeli kar kütlesi."""
    rng = random.Random(seed)
    pm = QPixmap(sz, sz)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    c = sz / 2.0
    blobs = [(rng.uniform(-0.28, 0.28) * sz, rng.uniform(-0.25, 0.25) * sz, rng.uniform(0.17, 0.3) * sz)
             for _ in range(7)]
    p.setBrush(QColor(170, 188, 220, 255))
    for x, y, r in blobs:
        p.drawEllipse(QPointF(c + x + 1.2, c + y + 1.6), r, r * 0.9)
    for x, y, r in blobs:
        g = QRadialGradient(QPointF(c + x - r * 0.3, c + y - r * 0.35), r * 1.3)
        g.setColorAt(0, QColor(255, 255, 255))
        g.setColorAt(0.7, QColor(238, 245, 255))
        g.setColorAt(1, QColor(205, 220, 243))
        p.setBrush(QBrush(g))
        p.drawEllipse(QPointF(c + x, c + y), r, r * 0.9)
    p.end()
    return pm


def make_gear(hover=False):
    S = 44
    pm = QPixmap(S, S)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    c = S / 2.0
    if hover:
        g = QRadialGradient(c, c, c)
        g.setColorAt(0.45, QColor(255, 225, 120, 170))
        g.setColorAt(1, QColor(255, 225, 120, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(0, 0, S, S)
    bg = QRadialGradient(c - 3, c - 4, 17)
    bg.setColorAt(0, QColor(255, 238, 155))
    bg.setColorAt(1, QColor(205, 150, 30))
    p.setBrush(QBrush(bg))
    p.setPen(QPen(QColor(120, 70, 10), 1.5))
    p.drawEllipse(QPointF(c, c), 13.5, 13.5)
    pts = []
    for k in range(32):
        a = 2 * math.pi * k / 32.0
        r = 9.4 if (k % 4) in (0, 1) else 6.8
        pts.append(QPointF(c + math.cos(a) * r, c + math.sin(a) * r))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(150, 20, 35))
    p.drawPolygon(QPolygonF(pts))
    p.setBrush(QColor(255, 238, 155))
    p.drawEllipse(QPointF(c, c), 2.8, 2.8)
    p.end()
    return pm
