# -*- coding: utf-8 -*-
"""SnowDesk / Kar Yılbaşı Ana Overlay Uygulaması"""
import sys, os, math, random, time, ctypes, gc
from ctypes import wintypes
from PyQt5.QtCore import Qt, QTimer, QPointF, QRectF
from PyQt5.QtGui import (
    QPainter, QColor, QPen, QBrush, QPainterPath, QPolygonF,
    QLinearGradient, QRadialGradient
)
from PyQt5.QtWidgets import QApplication, QWidget

from ky_common import (
    MAXF, STEP, ADD, MAX_WIN, MAX_GROUND, SPLAT_SPEED, MAX_PARTICLES,
    TREE_W, TREE_H, LIGHT_COLORS, load_cfg, save_cfg,
    user32, enum_windows, subtract, Surface, Flake, Particle, Decal, Snowman,
    new_ball, make_dot, make_crystal, make_glow, make_puff, make_chunk, make_gear
)
from ky_panel import Panel
from ky_penguin import Penguin
from ky_tree import Tree
from ky_vehicles import Plow, Heli, Sleigh


class SimpleSnowman:
    """ky_common.Snowman uyumluluğundan bağımsız, kesin ve hatasız kardan adam kaydı."""
    def __init__(self, skey, rel, r0, r1, r2, born):
        self.skey = skey
        self.rel = float(rel)
        self.r0 = float(r0)
        self.r1 = float(r1)
        self.r2 = float(r2)
        self.born = float(born)


class Overlay(QWidget):
    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

        geo = QApplication.desktop().screenGeometry()
        work = QApplication.desktop().availableGeometry()
        self.sw = geo.width()
        self.sh = geo.height()
        self.ground = work.bottom() + 1
        self.setGeometry(0, 0, self.sw, self.sh)

        self.cfg = load_cfg()
        self.t = 0.0
        self.last_time = time.perf_counter()

        # Sprite önbelleği
        self.dots = [make_dot(r, 1.5) for r in (1.5, 2.5, 3.8, 5.2)]
        self.crystal = make_crystal(36)
        self.puff = make_puff(32)
        self.chunks = [make_chunk(i, 36) for i in range(6)]
        self.glows = [make_glow(34, c, 1.0) for c in LIGHT_COLORS]
        self.star_glow = make_glow(76, (255, 230, 120), 1.0)
        self.gear_normal = make_gear(False)
        self.gear_hover = make_gear(True)

        # Ağaç konumu (sabit)
        self.tx = self.sw - TREE_W - 35
        self.ty = self.ground - TREE_H + 10

        # Dişli (Ayarlar butonu): yılbaşı ağacının altındaki kırmızı etek üzerinde
        self.gear_rect = QRectF(self.tx + TREE_W / 2.0 - 22, self.ty + TREE_H - 54, 44, 44)
        self.gear_hovered = False

        # Fare takibi (Win32)
        self.prev_lmb = False
        self.cur_pos = (0, 0)
        self.prev_cur = (0, 0)
        self.cur_vel = (0.0, 0.0)

        # Yüzeyler ve kar yığınları
        self.surfaces = []
        self.surf_map = {}
        self.piles = {}
        self.pdirty = set()
        self.prev_wins = {}
        self.move_info = {}
        self.frame_deltas = {}

        # Varlıklar
        self.panel = Panel(self)
        self._update_surfaces(0.016)
        self.tree = Tree()
        self.penguin = Penguin(self)

        self.flakes = [self._new_flake(True) for _ in range(MAXF)]
        self.particles = []
        self.balls = []
        self.held_ball = None
        self.held_penguin = False
        self.snowmen = []
        self.decals = []
        self.foot = {}

        # Araçlar
        self.plow = None
        self.heli = None
        self.sleigh = None
        self.sleigh_timer = float(self.cfg["sleigh_every"])
        self.clean_cd = 0.0

        self._frame_count = 0

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._safe_step)
        self.timer.start(16)

    def _safe_step(self):
        try:
            self.step()
        except Exception:
            self.held_ball = None
            self.held_penguin = False

    def showEvent(self, e):
        super().showEvent(e)
        hwnd = int(self.winId())
        ex = user32.GetWindowLongW(hwnd, -20)
        user32.SetWindowLongW(hwnd, -20, ex | 0x80000 | 0x20)

    # ---------------- YÜZEY VE KAR YIĞINI ----------------
    def _new_flake(self, rand_y=False):
        f = Flake()
        f.x = random.uniform(-40, self.sw + 40)
        f.y = random.uniform(-self.sh, self.sh) if rand_y else random.uniform(-60, -10)
        f.z = random.uniform(0.45, 1.35)
        f.spd = random.uniform(45, 115) * f.z
        f.ph = random.uniform(0, 6.28)
        f.fr = random.uniform(0.8, 2.2)
        f.rot = random.uniform(0, 360)
        f.rs = random.uniform(-70, 70)
        f.crystal = random.random() < 0.14
        f.bucket = min(3, int(f.z * 2.5))
        f.alive = True
        f.rankp = random.random()
        return f

    def _sync_window_positions_fast(self):
        """Çizim anında pencerelerin güncel Win32 koordinatlarını sıfır gecikmeyle okur ve gerçek hareket deltalarını biriktirir."""
        rect = wintypes.RECT()
        for s in self.surfaces:
            if s.key == "ground":
                continue
            hwnd = s.key
            if user32.IsWindow(hwnd) and user32.IsWindowVisible(hwnd):
                if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                    dl = rect.left - s.left
                    dt_y = rect.top - s.top
                    if dl != 0 or dt_y != 0:
                        s.left = rect.left
                        s.top = rect.top
                        s.ivs = [(a + dl, b + dl) for a, b in s.ivs]
                        if hwnd in self.prev_wins:
                            wl, wt, wr, wb = self.prev_wins[hwnd]
                            self.prev_wins[hwnd] = (wl + dl, wt + dt_y, wr + dl, wb + dt_y)
                        prev_dl, prev_dt = self.frame_deltas.get(hwnd, (0, 0))
                        self.frame_deltas[hwnd] = (prev_dl + dl, prev_dt + dt_y)
                        for d in self.decals:
                            if d[4] == hwnd:
                                d[0] = rect.left + d[5]
                                d[1] = rect.top + d[6]

    def _update_surfaces(self, dt):
        my_hwnd = int(self.winId())
        panel_hwnd = int(self.panel.winId()) if hasattr(self, "panel") and self.panel.isVisible() else 0
        wins = enum_windows(my_hwnd, self.sw, self.ground)

        surfs = []
        new_map = {}
        cur_wins = {}
        self.move_info.clear()

        occluders = []
        for w in wins:
            if w.h == panel_hwnd:
                continue
            cur_wins[w.h] = (w.l, w.t, w.r, w.b)

            sync_dl, sync_dt = self.frame_deltas.get(w.h, (0, 0))
            step_dl, step_dt = 0, 0
            if w.h in self.prev_wins:
                pl, pt, pr, pb = self.prev_wins[w.h]
                step_dl = w.l - pl
                step_dt = w.t - pt

            total_dl = sync_dl + step_dl
            total_dt = sync_dt + step_dt
            if abs(total_dl) >= 2 or abs(total_dt) >= 2:
                vx = total_dl / max(dt, 0.004)
                vy = total_dt / max(dt, 0.004)
                sp = math.hypot(vx, vy)
                self.move_info[w.h] = (sp, vx, vy, total_dl, total_dt)

            if w.target:
                ivs = [(max(0, w.l), min(self.sw, w.r))]
                for ol, ot, orr, ob in occluders:
                    if ot <= w.t + 6 and ob >= w.t - 4:
                        ivs = subtract(ivs, ol, orr)
                ivs = [(a, b) for a, b in ivs if b - a >= 24]
                if ivs:
                    width = max(24, w.r - w.l)
                    s = Surface(w.h, w.l, w.t, width, ivs, MAX_WIN)
                    surfs.append(s)
                    new_map[w.h] = s
                    self._ensure_pile(w.h, width)

            occluders.append((w.l, w.t, w.r, w.b))

        self.frame_deltas.clear()

        g_ivs = [(0, self.sw)]
        for ol, ot, orr, ob in occluders:
            if ot <= self.ground + 4 and ob >= self.ground - 12:
                g_ivs = subtract(g_ivs, ol, orr)
        g_ivs = [(a, b) for a, b in g_ivs if b - a >= 10]
        if not g_ivs:
            g_ivs = [(0, self.sw)]
        gs = Surface("ground", 0, self.ground, self.sw, g_ivs, MAX_GROUND)
        surfs.append(gs)
        new_map["ground"] = gs
        self._ensure_pile("ground", self.sw)

        # Kapanan pencerelerin karları ince kar tozu olarak süzülür
        for old_k in list(self.piles.keys()):
            if old_k != "ground" and old_k not in new_map:
                old_s = self.surf_map.get(old_k)
                old_h = self.piles.pop(old_k)
                self.foot.pop(old_k, None)
                if old_s:
                    for i in range(0, len(old_h), 5):
                        val = old_h[i]
                        if val > 1.2:
                            px = old_s.left + i * STEP
                            py = old_s.top - val * 0.5
                            self.powder(px, py, random.uniform(-55, 55), random.uniform(-20, 40),
                                        random.uniform(1.1, 2.0), random.uniform(0.6, 1.1))

        # Pencere hareket ettirilirken yalnızca ince kar tozu dökülür (büyük parça yok) ve penceredeki kar belirgin biçimde azalır
        for k, (sp, vx, vy, dl, dt_y) in self.move_info.items():
            if k not in self.piles or k not in new_map:
                continue
            s = new_map[k]
            h = self.piles[k]
            n_h = len(h)
            if n_h < 6 or abs(dl) < 2:
                continue

            move_factor = min(2.4, max(0.5, abs(dl) / 14.0))

            if dl > 0:
                # Pencere SAĞA hareket ederken SOL uçtaki kar azalır ve ince kar tozu dökülür
                edge_span = min(n_h, 24)
                edge_slice = h[:edge_span]
                max_edge = max(edge_slice) if edge_slice else 0.0
                avg_edge = sum(edge_slice) / float(edge_span)
                if max_edge > 0.8 and avg_edge > 0.35:
                    shed_ratio = min(1.0, avg_edge / 6.0)
                    removed_snow = 0.0
                    for j in range(edge_span):
                        if h[j] > 0.02:
                            taper = 1.0 - (j / float(edge_span)) * 0.75
                            drop = min(h[j], (0.28 + h[j] * 0.065) * move_factor * taper)
                            h[j] = max(0.0, h[j] - drop)
                            removed_snow += drop

                    tail_end = min(n_h, edge_span + 6)
                    for j in range(edge_span, tail_end):
                        if h[j] > 0.02:
                            h[j] = max(0.0, h[j] - 0.08 * move_factor * (1.0 - (j - edge_span) / 6.0))

                    if removed_snow > 0.05:
                        burst = min(8, max(2, int(removed_snow * 0.9 + abs(dl) * 0.25 * shed_ratio + 1.5)))
                        for _ in range(burst):
                            wx = s.left + random.uniform(0.0, min(30.0, s.width * 0.16))
                            wy = s.top - random.uniform(0.3, min(4.5, max_edge * 0.65))
                            self.powder(wx, wy,
                                        random.uniform(-75, -14), random.uniform(22, 95),
                                        random.uniform(0.95, 1.85), random.uniform(0.65, 1.15))

            elif dl < 0:
                # Pencere SOLA hareket ederken SAĞ uçtaki kar azalır ve ince kar tozu dökülür
                edge_span = min(n_h, 24)
                start_idx = max(0, n_h - edge_span)
                edge_slice = h[start_idx:]
                max_edge = max(edge_slice) if edge_slice else 0.0
                avg_edge = sum(edge_slice) / float(edge_span)
                if max_edge > 0.8 and avg_edge > 0.35:
                    shed_ratio = min(1.0, avg_edge / 6.0)
                    removed_snow = 0.0
                    for j in range(start_idx, n_h):
                        if h[j] > 0.02:
                            dist_from_end = (n_h - 1 - j) / float(edge_span)
                            taper = 1.0 - dist_from_end * 0.75
                            drop = min(h[j], (0.28 + h[j] * 0.065) * move_factor * taper)
                            h[j] = max(0.0, h[j] - drop)
                            removed_snow += drop

                    tail_start = max(0, start_idx - 6)
                    for j in range(tail_start, start_idx):
                        if h[j] > 0.02:
                            h[j] = max(0.0, h[j] - 0.08 * move_factor * (1.0 - (start_idx - 1 - j) / 6.0))

                    if removed_snow > 0.05:
                        burst = min(8, max(2, int(removed_snow * 0.9 + abs(dl) * 0.25 * shed_ratio + 1.5)))
                        for _ in range(burst):
                            wx = s.left + s.width - random.uniform(0.0, min(30.0, s.width * 0.16))
                            wy = s.top - random.uniform(0.3, min(4.5, max_edge * 0.65))
                            self.powder(wx, wy,
                                        random.uniform(14, 75), random.uniform(22, 95),
                                        random.uniform(0.95, 1.85), random.uniform(0.65, 1.15))

        self.prev_wins = cur_wins
        self.surfaces = surfs
        self.surf_map = new_map

    def _ensure_pile(self, key, width):
        n = max(2, int(width // STEP) + 1)
        if key not in self.piles:
            self.piles[key] = [0.0] * n
        else:
            cur = self.piles[key]
            if len(cur) < n:
                cur.extend([0.0] * (n - len(cur)))
            elif len(cur) > n:
                del cur[n:]

    def surf_y(self, s, x, span=2):
        h = self.piles.get(s.key)
        if not h:
            return float(s.top)
        idx = int((x - s.left) // STEP)
        lo = max(0, idx - span)
        hi = min(len(h) - 1, idx + span)
        if lo > hi:
            return float(s.top)
        avg = sum(h[lo:hi + 1]) / (hi - lo + 1)
        return s.top - avg

    def covered(self, x, y, skey):
        if skey == "ground":
            return False
        s = self.surf_map.get(skey)
        if not s:
            return True
        return not any(a <= x <= b for a, b in s.ivs)

    def _local_snow_stats(self, s, x, radius_px):
        """Belirtilen noktadaki karın ortalama yüksekliğini, tepe kalınlığını ve toplam hacmini döndürür."""
        h = self.piles.get(s.key)
        if not h:
            return 0.0, 0.0, 0.0
        idx = int((x - s.left) // STEP)
        if not (0 <= idx < len(h)):
            return 0.0, 0.0, 0.0
        rad_idx = max(2, int(radius_px // STEP))
        lo = max(0, idx - rad_idx)
        hi = min(len(h) - 1, idx + rad_idx)
        if lo > hi:
            return 0.0, 0.0, 0.0
        seg = h[lo:hi + 1]
        total = sum(seg)
        avg_h = total / float(len(seg))
        peak_h = max(seg)
        return avg_h, peak_h, total

    def _consume_snow(self, s, x, radius_px, depth_take):
        h = self.piles.get(s.key)
        if not h:
            return 0.0
        idx = int((x - s.left) // STEP)
        rad_idx = max(2, int(radius_px // STEP))
        lo = max(0, idx - rad_idx)
        hi = min(len(h) - 1, idx + rad_idx)
        total_taken = 0.0
        for j in range(lo, hi + 1):
            dist = abs(j - idx) / max(1.0, float(rad_idx))
            if dist <= 1.0 and h[j] > 0.05:
                falloff = 0.5 * (1.0 + math.cos(dist * math.pi))
                want = depth_take * falloff
                actual = min(h[j], want)
                h[j] -= actual
                total_taken += actual

        s_lo = max(1, lo - 2)
        s_hi = min(len(h) - 2, hi + 2)
        for j in range(s_lo, s_hi + 1):
            h[j] = 0.25 * h[j - 1] + 0.5 * h[j] + 0.25 * h[j + 1]

        return total_taken

    def _deposit(self, s, x, amount):
        """Düşen kar tanesini geniş ve pürüzsüz bir yayılımla ekler; tırtıklı dalgalanmayı tamamen önler."""
        h = self.piles.get(s.key)
        if not h:
            return
        idx = int((x - s.left) // STEP)
        if not (0 <= idx < len(h)):
            return

        rad = 14
        lo = max(0, idx - rad)
        hi = min(len(h) - 1, idx + rad)
        for j in range(lo, hi + 1):
            d = (j - idx) / float(rad)
            w = math.exp(-3.2 * d * d) * 0.24
            h[j] = min(float(s.maxh), h[j] + amount * w)

        s_lo = max(1, lo - 2)
        s_hi = min(len(h) - 2, hi + 2)
        for j in range(s_lo, s_hi + 1):
            avg = (h[j - 1] + h[j] + h[j + 1]) / 3.0
            h[j] += (avg - h[j]) * 0.48

    # ---------------- GEÇİCİ KAR İZİ (SPLAT DECAL) ----------------
    def _add_snow_decal(self, x, y, radius, skey=None):
        splats = []
        for _ in range(7):
            ang = random.uniform(0, 6.28)
            dist = random.uniform(0.15, 0.95) * radius
            sr = random.uniform(0.22, 0.52) * radius
            splats.append((math.cos(ang) * dist, math.sin(ang) * dist, sr))
        rel_x, rel_y = 0.0, 0.0
        if skey and skey in self.prev_wins:
            wl, wt, wr, wb = self.prev_wins[skey]
            rel_x = x - wl
            rel_y = y - wt
        self.decals.append([x, y, radius, self.t, skey, rel_x, rel_y, splats])
        if len(self.decals) > 25:
            self.decals.pop(0)

    def _find_window_hit(self, x, y):
        for hwnd, (wl, wt, wr, wb) in self.prev_wins.items():
            if wl <= x <= wr and wt <= y <= wb:
                return hwnd
        return None

    # ---------------- PARÇACIK EFEKTLERİ ----------------
    def powder(self, x, y, vx, vy, r, life, alpha=1.0):
        if len(self.particles) >= MAX_PARTICLES:
            return
        pt = Particle()
        pt.x, pt.y, pt.vx, pt.vy = x, y, vx, vy
        pt.r, pt.age, pt.life = r, 0.0, life
        pt.vol, pt.skip, pt.kind = 0.0, None, 2
        pt.rot, pt.vrot, pt.spr = 0.0, 0.0, self.puff
        self.particles.append(pt)

    def chunk(self, x, y, vx, vy, vol):
        if len(self.particles) >= MAX_PARTICLES:
            return
        pt = Particle()
        pt.x, pt.y, pt.vx, pt.vy = x, y, vx, vy
        pt.r = min(14.0, 4.0 + math.sqrt(max(1.0, vol)))
        pt.age, pt.life = 0.0, 4.0
        pt.vol, pt.skip, pt.kind = vol, None, 1
        pt.rot = random.uniform(0, 360)
        pt.vrot = random.uniform(-240, 240)
        pt.spr = random.choice(self.chunks)
        self.particles.append(pt)

    # ---------------- FARE ETKİLEŞİMİ (WIN32) ----------------
    def _poll_mouse(self, dt):
        pt = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        cx, cy = float(pt.x), float(pt.y)
        vx = (cx - self.prev_cur[0]) / max(dt, 0.001)
        vy = (cy - self.prev_cur[1]) / max(dt, 0.001)
        self.cur_vel = (vx, vy)
        self.prev_cur = (cx, cy)
        self.cur_pos = (cx, cy)

        self.gear_hovered = self.gear_rect.contains(cx, cy)
        lmb = bool(user32.GetAsyncKeyState(0x01) & 0x8000)

        if lmb and not self.prev_lmb:
            if self.gear_hovered:
                if self.panel.isVisible():
                    self.panel.close_panel()
                else:
                    px = max(20, min(self.sw - self.panel.W - 20, int(self.gear_rect.center().x() - self.panel.W / 2)))
                    py = max(20, int(self.gear_rect.top() - self.panel.H - 12))
                    if py < 20:
                        py = 40
                    self.panel.move(px, py)
                    self.panel.show()
                    self.panel.raise_()
            elif not (self.panel.isVisible() and self.panel.geometry().contains(int(cx), int(cy))):
                if self.cfg["penguin_on"] and self.penguin.hit(cx, cy):
                    self.penguin.pick(cx, cy)
                    self.held_penguin = True
                elif self.cfg["snowballs"]:
                    picked = False
                    for b in reversed(self.balls):
                        if not b.dead and math.hypot(cx - b.x, cy - b.y) <= b.r + 10:
                            b.held = True
                            b.rest = False
                            b.skey = None
                            b.sball = None
                            b.gx, b.gy = b.x - cx, b.y - cy
                            b.hist.clear()
                            self.held_ball = b
                            picked = True
                            break
                    if not picked:
                        for s in self.surfaces:
                            if s.left <= cx < s.left + s.width and any(a <= cx <= b for a, b in s.ivs):
                                sy = self.surf_y(s, cx, 2)
                                avg_h, peak_h, avail = self._local_snow_stats(s, cx, 22.0)
                                if abs(cy - sy) < 24 and avg_h >= 3.2 and peak_h >= 3.8 and avail >= 22.0:
                                    taken = self._consume_snow(s, cx, 22.0, 2.8)
                                    if taken >= 7.5:
                                        r_init = 9.5
                                        nb = new_ball(cx, sy - r_init, r_init)
                                        nb.held = True
                                        self.balls.append(nb)
                                        self.held_ball = nb
                                        for _ in range(5):
                                            self.powder(cx + random.uniform(-10, 10), sy - 3,
                                                        random.uniform(-45, 45), random.uniform(-70, -15),
                                                        random.uniform(1.8, 3.2), 0.5)
                                        break

        elif lmb and self.prev_lmb:
            if self.held_penguin:
                self.penguin.hold(cx, cy, self.t)
            elif self.held_ball:
                b = self.held_ball
                b.x = cx + b.gx
                b.y = cy + b.gy
                b.hist.append((self.t, b.x, b.y))
                for s in self.surfaces:
                    if s.left <= b.x < s.left + s.width and any(a <= b.x <= r for a, r in s.ivs):
                        sy = self.surf_y(s, b.x, 2)
                        avg_h, peak_h, avail = self._local_snow_stats(s, b.x, max(14.0, b.r * 1.1))
                        if abs((b.y + b.r) - sy) < 22 and avg_h >= 1.6 and peak_h >= 2.0 and avail >= 8.0:
                            speed = math.hypot(vx, vy)
                            if speed > 30:
                                taken = self._consume_snow(s, b.x, max(14.0, b.r * 1.1), 0.75 * dt * 60)
                                if taken > 0.08:
                                    b.area += taken * 4.2
                                    b.r = min(44.0, math.sqrt(b.area / math.pi))
                                    if random.random() < 0.30:
                                        self.powder(b.x, sy - 2, -vx * 0.12 + random.uniform(-25, 25),
                                                    random.uniform(-45, -10), random.uniform(1.6, 3.0), 0.45)
                            break

        elif not lmb and self.prev_lmb:
            if self.held_penguin:
                self.penguin.release(self.t)
                self.held_penguin = False
            if self.held_ball:
                b = self.held_ball
                b.held = False
                b.vx = 0.0
                b.vy = 0.0
                pts = [h for h in b.hist if self.t - h[0] <= 0.10]
                if len(pts) >= 2 and pts[-1][0] - pts[0][0] > 0.02:
                    dt_h = pts[-1][0] - pts[0][0]
                    raw_vx = (pts[-1][1] - pts[0][1]) / dt_h
                    raw_vy = (pts[-1][2] - pts[0][2]) / dt_h
                    if math.hypot(raw_vx, raw_vy) >= 420.0:
                        b.vx = raw_vx
                        b.vy = raw_vy

                throw_speed = math.hypot(b.vx, b.vy)
                if throw_speed < 420.0:
                    b.vx = 0.0
                    b.vy = 0.0
                    if not self._snap_onto_ball_or_build(b):
                        for s in self.surfaces:
                            if s.left <= b.x < s.left + s.width and any(a <= b.x <= r for a, r in s.ivs):
                                sy = self.surf_y(s, b.x, 2)
                                if abs((b.y + b.r) - sy) <= 36.0:
                                    b.y = sy - b.r * 0.78
                                    b.rest = True
                                    b.skey = s.key
                                    b.rel = b.x - s.left
                                    self._check_vertical_snowman(b)
                                    break
                self.held_ball = None

        self.prev_lmb = lmb

    # ---------------- KARTOPU ÜST ÜSTE KOYMA & KARDAN ADAM ----------------
    def _get_ball_stack(self, base_ball):
        if not base_ball.skey:
            return [base_ball]
        col = [
            o for o in self.balls
            if not o.dead and not o.held and o.rest and o.skey == base_ball.skey
            and abs(o.x - base_ball.x) <= max(o.r, base_ball.r) * 1.1 + 18.0
        ]
        col.sort(key=lambda o: o.y, reverse=True)
        return col

    def _check_vertical_snowman(self, base_ball):
        """Üst üste konulmuş 3 kartopunu kendi birebir yarıçaplarıyla (r0, r1, r2) kardan adama dönüştürür."""
        stack = self._get_ball_stack(base_ball)
        if len(stack) >= 3:
            three = stack[:3]
            s = self.surf_map.get(base_ball.skey)
            if not s:
                return False
            r0, r1, r2 = float(three[0].r), float(three[1].r), float(three[2].r)
            cx = float(three[0].x)
            for item in three:
                item.dead = True
            sm = SimpleSnowman(s.key, cx - s.left, r0, r1, r2, self.t)
            self.snowmen.append(sm)
            base_y = self.surf_y(s, cx, 2)
            for _ in range(24):
                ang = random.uniform(0, 6.28)
                sp = random.uniform(45, 170)
                self.powder(cx, base_y - r0 - r1, math.cos(ang) * sp,
                            math.sin(ang) * sp - 75, random.uniform(2.2, 4.5), 0.85)
            return True
        return False

    def _snap_onto_ball_or_build(self, b):
        for s in self.surfaces:
            if not (s.left <= b.x < s.left + s.width) or not any(a <= b.x <= r for a, r in s.ivs):
                continue
            under = None
            for other in self.balls:
                if other is b or other.dead or other.held or not other.rest or other.skey != s.key:
                    continue
                if abs(other.x - b.x) <= (other.r + b.r) * 1.05 + 16.0:
                    if b.y <= other.y + other.r * 0.6 and (other.y - other.r) - (b.y + b.r) <= 85.0:
                        if under is None or other.y < under.y:
                            under = other
            if under is not None:
                b.x = under.x
                b.y = under.y - under.r - b.r * 0.76
                b.vx = 0.0
                b.vy = 0.0
                b.rest = True
                b.skey = s.key
                b.rel = b.x - s.left
                self._check_vertical_snowman(b)
                return True
        return False

    def _destroy_snowman(self, sm, s, hit_vx=0.0, hit_vy=-120.0):
        """Kardan adama kartopu çarptığında katmanlarını kar parçaları ve toz halinde dağıtır."""
        cx = s.left + sm.rel
        base_y = self.surf_y(s, cx, 2)
        r0, r1, r2 = sm.r0, sm.r1, sm.r2
        y0 = base_y - r0 * 0.78
        y1 = y0 - r0 - r1 * 0.76
        y2 = y1 - r1 - r2 * 0.76

        for cy_c, rad in ((y0, r0), (y1, r1), (y2, r2)):
            for _ in range(14):
                ang = random.uniform(0, 6.28)
                sp = random.uniform(60, 260)
                self.powder(cx + random.uniform(-rad * 0.5, rad * 0.5),
                            cy_c + random.uniform(-rad * 0.5, rad * 0.5),
                            math.cos(ang) * sp + hit_vx * 0.25,
                            math.sin(ang) * sp + hit_vy * 0.2 - 70,
                            random.uniform(2.6, 5.2), random.uniform(0.65, 1.3))
            for _ in range(4):
                self.chunk(cx + random.uniform(-rad * 0.4, rad * 0.4),
                           cy_c,
                           random.uniform(-160, 160) + hit_vx * 0.3,
                           random.uniform(-220, -40),
                           rad * 0.6)

    def _update_balls(self, dt):
        for b in self.balls:
            if b.dead or b.held:
                continue
            if b.rest and b.skey in self.surf_map:
                s = self.surf_map[b.skey]
                b.x = s.left + b.rel
                stack = self._get_ball_stack(b)
                idx_in_stack = stack.index(b) if b in stack else 0
                if idx_in_stack == 0:
                    b.y = self.surf_y(s, b.x, 2) - b.r * 0.78
                else:
                    below = stack[idx_in_stack - 1]
                    b.y = below.y - below.r - b.r * 0.76

                mi = self.move_info.get(b.skey)
                if mi and mi[0] > 520:
                    b.rest = False
                    b.vx, b.vy = mi[1] * 0.35, mi[2] * 0.35 - 140
                continue

            b.rest = False
            prev_vy = b.vy
            b.vy += 1550 * dt
            b.x += b.vx * dt
            b.y += b.vy * dt
            b.ang += b.vx * dt * 2.5

            speed = math.hypot(b.vx, b.vy)

            # Kardan adama kartopu çarpma kontrolü
            if self.snowmen and speed > 160:
                hit_sm = None
                for sm in self.snowmen:
                    s_sm = self.surf_map.get(sm.skey)
                    if not s_sm:
                        continue
                    sm_cx = s_sm.left + sm.rel
                    sm_base = self.surf_y(s_sm, sm_cx, 2)
                    r0, r1, r2 = sm.r0, sm.r1, sm.r2
                    y0 = sm_base - r0 * 0.78
                    y1 = y0 - r0 - r1 * 0.76
                    y2 = y1 - r1 - r2 * 0.76
                    for cy_c, rad in ((y0, r0), (y1, r1), (y2, r2)):
                        if math.hypot(b.x - sm_cx, b.y - cy_c) <= b.r + rad * 1.05:
                            hit_sm = (sm, s_sm)
                            break
                    if hit_sm:
                        break
                if hit_sm is not None:
                    sm_obj, sm_surf = hit_sm
                    self.snowmen.remove(sm_obj)
                    self._destroy_snowman(sm_obj, sm_surf, b.vx, b.vy)
                    self._splat_ball(b, leave_decal=False)
                    continue

            # Havaya fırlatıldığında tepe noktasına ulaşınca havada dağılsın
            if prev_vy < -380 and b.vy >= -40:
                self._splat_ball(b, leave_decal=False)
                continue

            # Ekrana veya açık pencereye doğru fırlatıldığında çarpıp dağılsın ve geçici kar izi bıraksın
            if speed > 680 and abs(b.vx) > 420 and b.vy > -180:
                hit_win = self._find_window_hit(b.x, b.y)
                if hit_win is not None:
                    self._splat_ball(b, leave_decal=True, skey=hit_win)
                    continue
                elif speed > 920:
                    self._splat_ball(b, leave_decal=True, skey=None)
                    continue

            if self.cfg["penguin_on"] and self.penguin.state not in ("fly", "held"):
                if math.hypot(b.x - self.penguin.x, b.y - (self.penguin.y - 18)) < b.r + 18:
                    self.penguin.knock(b.vx * 0.8, b.vy * 0.5)
                    self._splat_ball(b, leave_decal=False)
                    continue

            for s in self.surfaces:
                if not (s.left <= b.x < s.left + s.width) or not any(a <= b.x <= r for a, r in s.ivs):
                    continue
                sy = self.surf_y(s, b.x, 2)
                if b.y + b.r >= sy - 120 and b.vy >= 0:
                    top_target = None
                    for other in self.balls:
                        if other is b or other.dead or other.held or not other.rest or other.skey != s.key:
                            continue
                        if abs(other.x - b.x) < (other.r + b.r) * 0.95:
                            if b.y + b.r >= other.y - other.r and b.y - b.r < other.y:
                                if top_target is None or other.y < top_target.y:
                                    top_target = other

                    if top_target is not None:
                        if speed > 520:
                            self._splat_ball(b, leave_decal=False)
                            break
                        b.x = top_target.x
                        b.y = top_target.y - top_target.r - b.r * 0.76
                        b.vx = b.vy = 0.0
                        b.rest = True
                        b.skey = s.key
                        b.rel = b.x - s.left
                        self._check_vertical_snowman(b)
                        break

                if b.y + b.r >= sy and b.y - b.r < s.top + 14 and b.vy >= 0:
                    if speed > 540:
                        self._splat_ball(b, leave_decal=False)
                        break

                    b.y = sy - b.r * 0.78
                    b.vy = 0.0
                    b.vx *= max(0.0, 1.0 - 11.0 * dt)

                    if abs(b.vx) > 65:
                        avg_h, peak_h, avail = self._local_snow_stats(s, b.x, max(12.0, b.r))
                        if avg_h >= 1.5 and avail >= 8.0:
                            taken = self._consume_snow(s, b.x, max(12.0, b.r), 0.55 * dt * 60)
                            if taken > 0.08:
                                b.area += taken * 4.0
                                b.r = min(44.0, math.sqrt(b.area / math.pi))

                    if abs(b.vx) < 65:
                        b.vx = 0.0
                        b.rest = True
                        b.skey = s.key
                        b.rel = b.x - s.left
                        self._check_vertical_snowman(b)
                    break

            if b.y > self.sh + 100 or b.x < -100 or b.x > self.sw + 100:
                b.dead = True

        self.balls = [b for b in self.balls if not b.dead]

    def _splat_ball(self, b, leave_decal=False, skey=None):
        b.dead = True
        if leave_decal:
            self._add_snow_decal(b.x, b.y, b.r * 1.45, skey)
        for _ in range(18):
            ang = random.uniform(0, 6.28)
            sp = random.uniform(55, 290)
            self.powder(b.x, b.y, math.cos(ang) * sp, math.sin(ang) * sp - 75,
                        random.uniform(2.2, 4.8), random.uniform(0.55, 1.15))

    # ---------------- ANA DÖNGÜ ----------------
    def step(self):
        now = time.perf_counter()
        dt = min(0.05, max(0.001, now - self.last_time))
        self.last_time = now
        self.t += dt

        self._frame_count += 1
        if self._frame_count % 600 == 0:
            if len(self.foot) > 32:
                self.foot.clear()
            gc.collect(0)

        self._poll_mouse(dt)
        self._update_surfaces(dt)

        cx, cy = self.cur_pos
        in_tree = (self.tx <= cx <= self.tx + TREE_W and self.ty <= cy <= self.ty + TREE_H)
        rel_cur = (cx - self.tx, cy - self.ty) if in_tree else None
        self.tree.update(dt, rel_cur, self.cur_vel, self.cfg["tree_wiggle"],
                         lambda lx, ly: self.powder(self.tx + lx, self.ty + ly,
                                                    random.uniform(-25, 25), random.uniform(20, 80),
                                                    random.uniform(2.0, 3.8), 0.9))

        target_amount = self.cfg["amount"] if self.cfg["snow_on"] else 0
        wind_base = math.sin(self.t * 0.45) * 28.0 * self.cfg["wind"]
        spd_mul = self.cfg["speed"]
        acc_on = self.cfg["accumulate"]
        acc_mul = self.cfg["accum_rate"]

        for i, f in enumerate(self.flakes):
            if i >= target_amount:
                continue
            prev_y = f.y
            f.y += f.spd * spd_mul * dt
            f.x += (wind_base * f.z + math.sin(self.t * f.fr + f.ph) * 22.0) * dt
            f.rot += f.rs * dt

            if f.x < -45:
                f.x += self.sw + 90
            elif f.x > self.sw + 45:
                f.x -= self.sw + 90

            landed = False
            if acc_on and f.y > 10:
                for s in self.surfaces:
                    if s.left <= f.x < s.left + s.width and any(a <= f.x <= b for a, b in s.ivs):
                        sy = self.surf_y(s, f.x, 1)
                        if prev_y <= sy + 6 and f.y >= sy - 3 and f.y <= s.top + 20:
                            self._deposit(s, f.x, 3.4 * acc_mul * self.cfg["size"])
                            landed = True
                            break

            if landed or f.y > self.sh + 20:
                self.flakes[i] = self._new_flake(False)

        alive_p = []
        for pt in self.particles:
            pt.age += dt
            if pt.age >= pt.life:
                continue
            pt.vy += (620 if pt.kind == 1 else 260) * dt
            pt.x += pt.vx * dt
            pt.y += pt.vy * dt
            pt.rot += pt.vrot * dt
            if pt.kind == 1 and pt.y >= self.ground:
                for _ in range(4):
                    self.powder(pt.x, self.ground - 3, random.uniform(-90, 90), random.uniform(-110, -20), 3.0, 0.6)
                continue
            if pt.y < self.sh + 40:
                alive_p.append(pt)
        self.particles = alive_p

        if self.cfg["snowballs"]:
            self._update_balls(dt)

        alive_decals = []
        for d in self.decals:
            age = self.t - d[3]
            if age >= 8.0:
                continue
            skey = d[4]
            if skey is not None:
                if skey not in self.prev_wins:
                    continue
                wl, wt, wr, wb = self.prev_wins[skey]
                d[0] = wl + d[5]
                d[1] = wt + d[6]
            d[1] += 3.5 * dt
            if skey is not None:
                d[6] += 3.5 * dt
            alive_decals.append(d)
        self.decals = alive_decals

        self.snowmen = [sm for sm in self.snowmen if sm.skey in self.surf_map]

        if self.cfg["penguin_on"]:
            self.penguin.update(dt)

        for k in list(self.foot.keys()):
            self.foot[k] = [fp for fp in self.foot[k] if self.t - fp[1] < 18.0]

        # Otomatik temizlik
        self.clean_cd = max(0.0, self.clean_cd - dt)
        thr_ratio = self.cfg["clean_thr"] / 100.0
        if self.clean_cd <= 0.0:
            if self.cfg["plow_on"] and self.plow is None:
                gh = self.piles.get("ground")
                if gh and (sum(gh) / max(1, len(gh))) >= MAX_GROUND * thr_ratio:
                    self.call_plow()
                    self.clean_cd = 6.0
            if self.cfg["heli_on"] and self.heli is None:
                dirty_wins = []
                for s in self.surfaces:
                    if s.key != "ground":
                        wh = self.piles.get(s.key)
                        if wh and (sum(wh) / max(1, len(wh))) >= MAX_WIN * thr_ratio:
                            dirty_wins.append(s.key)
                if dirty_wins:
                    self.heli = Heli(self, dirty_wins)
                    self.clean_cd = 6.0

        if self.plow:
            self.plow.update(dt)
            if self.plow.done:
                self.plow = None

        if self.heli:
            self.heli.update(dt)
            if self.heli.done:
                self.heli = None

        if self.cfg["sleigh_on"] and self.sleigh is None:
            self.sleigh_timer -= dt
            if self.sleigh_timer <= 0:
                self.call_sleigh()
                self.sleigh_timer = float(self.cfg["sleigh_every"]) * random.uniform(0.8, 1.2)

        if self.sleigh:
            self.sleigh.update(dt)
            if self.sleigh.done:
                self.sleigh = None

        self.repaint()

    # ---------------- PANEL CALLBACK'LERİ ----------------
    def on_snow_toggle(self, state):
        pass

    def on_penguin_toggle(self, state):
        if state:
            self.penguin.reset()

    def reset_penguin(self):
        self.penguin.reset()

    def call_plow(self):
        if self.plow is None:
            self.plow = Plow(self)

    def call_heli(self):
        if self.heli is None:
            keys = [s.key for s in self.surfaces if s.key != "ground"]
            if keys:
                self.heli = Heli(self, keys)

    def call_sleigh(self):
        if self.sleigh is None:
            self.sleigh = Sleigh(self)

    def clear_snow(self):
        for h in self.piles.values():
            for i in range(len(h)):
                h[i] = 0.0
        self.balls.clear()
        self.snowmen.clear()
        self.decals.clear()
        self.foot.clear()

    def quit_app(self):
        save_cfg(self.cfg)
        QApplication.quit()

    # ---------------- ÇİZİM ----------------
    def _draw_piles(self, p):
        """Yığılan karı dalgalanma olmadan, pürüzsüz ve doğal bir örtü halinde çizer."""
        for s in self.surfaces:
            h = self.piles.get(s.key)
            if not h:
                continue
            n_h = len(h)
            for a, b in s.ivs:
                i0 = max(0, int((a - s.left) // STEP))
                i1 = min(n_h - 1, int((b - s.left) // STEP))
                if i1 - i0 < 2 or max(h[i0:i1 + 1]) < 0.35:
                    continue

                pts = []
                step_k = 4
                indices = [i0] + list(range(i0 + step_k, i1, step_k)) + [i1]
                for idx in indices:
                    x = max(a, min(b, s.left + idx * STEP))
                    lo = max(i0, idx - 6)
                    hi = min(i1, idx + 6)
                    avg_h = sum(h[lo:hi + 1]) / (hi - lo + 1)
                    pts.append(QPointF(x, s.top - avg_h))

                if len(pts) < 2:
                    continue

                ridge = QPainterPath(pts[0])
                if len(pts) == 2:
                    ridge.lineTo(pts[1])
                else:
                    for k in range(1, len(pts) - 1):
                        mid_x = (pts[k].x() + pts[k + 1].x()) * 0.5
                        mid_y = (pts[k].y() + pts[k + 1].y()) * 0.5
                        ridge.quadTo(pts[k], QPointF(mid_x, mid_y))
                    ridge.lineTo(pts[-1])

                fill_path = QPainterPath(ridge)
                fill_path.lineTo(QPointF(b, s.top + 1.5))
                fill_path.lineTo(QPointF(a, s.top + 1.5))
                fill_path.closeSubpath()

                max_local = max(h[i0:i1 + 1])
                grad = QLinearGradient(0, s.top - max_local, 0, s.top + 1)
                grad.setColorAt(0.0, QColor(255, 255, 255, 252))
                grad.setColorAt(0.55, QColor(238, 246, 255, 245))
                grad.setColorAt(1.0, QColor(205, 222, 245, 240))

                p.setPen(Qt.NoPen)
                p.setBrush(QBrush(grad))
                p.drawPath(fill_path)

                p.setPen(QPen(QColor(255, 255, 255, 255), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.setBrush(Qt.NoBrush)
                p.drawPath(ridge)

    def _draw_decals(self, p):
        if not self.decals:
            return
        p.setPen(Qt.NoPen)
        for x, y, r, born, skey, rx, ry, splats in self.decals:
            age = self.t - born
            fade = max(0.0, 1.0 - (age / 8.0) ** 1.6)
            alpha_main = int(215 * fade)
            alpha_sub = int(185 * fade)
            if alpha_main <= 2:
                continue
            p.setBrush(QColor(246, 250, 255, alpha_main))
            p.drawEllipse(QPointF(x, y), r * 0.78, r * 0.72)
            p.setBrush(QColor(232, 242, 255, alpha_sub))
            for dx, dy, sr in splats:
                p.drawEllipse(QPointF(x + dx, y + dy), sr, sr * 0.9)

    def _draw_snowmen(self, p):
        """3D hacimli gölgelendirme, örgülü bere, çizgili atkı, dal kollar, düğmeler ve gülümseyen yüzlü kardan adam."""
        for sm in self.snowmen:
            s = self.surf_map.get(sm.skey)
            if not s:
                continue
            cx = s.left + sm.rel
            if not any(a <= cx <= b for a, b in s.ivs):
                continue
            base_y = self.surf_y(s, cx, 2)
            r0, r1, r2 = sm.r0, sm.r1, sm.r2
            y0 = base_y - r0 * 0.78
            y1 = y0 - r0 - r1 * 0.76
            y2 = y1 - r1 - r2 * 0.76
            sway = math.sin(self.t * 2.2 + sm.born) * 1.4

            p.save()

            p.setPen(Qt.NoPen)
            p.setBrush(QColor(35, 55, 95, 55))
            p.drawEllipse(QPointF(cx, base_y + 1.0), r0 * 1.15, max(3.0, r0 * 0.24))

            for idx_b, (cy_c, rad) in enumerate(((y0, r0), (y1, r1), (y2, r2))):
                bx = cx + (sway * 0.35 if idx_b == 1 else (sway * 0.75 if idx_b == 2 else 0.0))
                grad = QRadialGradient(bx - rad * 0.32, cy_c - rad * 0.35, rad * 1.38)
                grad.setColorAt(0.0, QColor(255, 255, 255))
                grad.setColorAt(0.58, QColor(244, 249, 255))
                grad.setColorAt(0.88, QColor(214, 229, 248))
                grad.setColorAt(1.0, QColor(186, 208, 236))

                p.setPen(QPen(QColor(178, 202, 232, 210), 1.3))
                p.setBrush(QBrush(grad))
                p.drawEllipse(QPointF(bx, cy_c), rad, rad)

                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 255, 255, 165))
                p.drawEllipse(QPointF(bx - rad * 0.34, cy_c - rad * 0.34), rad * 0.26, rad * 0.18)

            bx1 = cx + sway * 0.35
            bx2 = cx + sway * 0.75

            arm_pen = QPen(QColor(96, 56, 28), max(2.2, r1 * 0.14), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(arm_pen)
            lx_s, ly_s = bx1 - r1 * 0.85, y1 - r1 * 0.12
            lx_e, ly_e = bx1 - r1 * 1.92, y1 - r1 * 0.72 + sway * 0.6
            p.drawLine(QPointF(lx_s, ly_s), QPointF(lx_e, ly_e))
            p.drawLine(QPointF(lx_e + r1 * 0.24, ly_e + r1 * 0.14), QPointF(lx_e - r1 * 0.12, ly_e - r1 * 0.28))
            p.drawLine(QPointF(lx_e + r1 * 0.20, ly_e + r1 * 0.12), QPointF(lx_e - r1 * 0.26, ly_e + r1 * 0.08))
            rx_s, ry_s = bx1 + r1 * 0.85, y1 - r1 * 0.12
            rx_e, ry_e = bx1 + r1 * 1.92, y1 - r1 * 0.72 - sway * 0.6
            p.drawLine(QPointF(rx_s, ry_s), QPointF(rx_e, ry_e))
            p.drawLine(QPointF(rx_e - r1 * 0.24, ry_e + r1 * 0.14), QPointF(rx_e + r1 * 0.12, ry_e - r1 * 0.28))
            p.drawLine(QPointF(rx_e - r1 * 0.20, ry_e + r1 * 0.12), QPointF(rx_e + r1 * 0.26, ry_e + r1 * 0.08))

            p.setPen(Qt.NoPen)
            btn_r = max(2.1, r1 * 0.13)
            for dy in (-r1 * 0.34, 0.04 * r1, r1 * 0.42):
                p.setBrush(QColor(28, 32, 40))
                p.drawEllipse(QPointF(bx1, y1 + dy), btn_r, btn_r)
                p.setBrush(QColor(220, 232, 248, 170))
                p.drawEllipse(QPointF(bx1 - btn_r * 0.28, y1 + dy - btn_r * 0.28), btn_r * 0.32, btn_r * 0.32)

            scarf_y = y2 + r2 * 0.66
            scarf_w = r2 * 1.82
            scarf_h = max(5.2, r2 * 0.36)
            p.setPen(QPen(QColor(150, 20, 32), 1.0))
            p.setBrush(QColor(218, 36, 48))
            p.drawRoundedRect(QRectF(bx2 - scarf_w * 0.5, scarf_y, scarf_w, scarf_h), 3.5, 3.5)

            p.setPen(Qt.NoPen)
            p.setBrush(QColor(252, 252, 255, 225))
            for sx_off in (-scarf_w * 0.28, 0.0, scarf_w * 0.28):
                p.drawRect(QRectF(bx2 + sx_off - 1.5, scarf_y + 0.6, 3.0, scarf_h - 1.2))

            tail_x = bx2 + r2 * 0.28
            tail_y = scarf_y + scarf_h * 0.7
            tail_w = max(5.5, r2 * 0.36)
            tail_h = max(12.0, r1 * 0.85)
            p.setPen(QPen(QColor(150, 20, 32), 1.0))
            p.setBrush(QColor(218, 36, 48))
            p.drawRoundedRect(QRectF(tail_x, tail_y, tail_w, tail_h), 2.5, 2.5)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(252, 252, 255, 225))
            p.drawRect(QRectF(tail_x + 0.6, tail_y + tail_h * 0.35, tail_w - 1.2, 2.6))
            p.drawRect(QRectF(tail_x + 0.6, tail_y + tail_h * 0.68, tail_w - 1.2, 2.6))

            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 130, 150, 115))
            cheek_r = max(2.2, r2 * 0.16)
            p.drawEllipse(QPointF(bx2 - r2 * 0.48, y2 + r2 * 0.06), cheek_r * 1.2, cheek_r * 0.85)
            p.drawEllipse(QPointF(bx2 + r2 * 0.48, y2 + r2 * 0.06), cheek_r * 1.2, cheek_r * 0.85)

            eye_r = max(2.0, r2 * 0.13)
            for ex_s in (-1, 1):
                ex = bx2 + ex_s * r2 * 0.33
                ey = y2 - r2 * 0.24
                p.setBrush(QColor(24, 26, 34))
                p.drawEllipse(QPointF(ex, ey), eye_r, eye_r)
                p.setBrush(QColor(255, 255, 255))
                p.drawEllipse(QPointF(ex - eye_r * 0.3, ey - eye_r * 0.3), eye_r * 0.36, eye_r * 0.36)

            mouth_r = max(1.2, r2 * 0.065)
            p.setBrush(QColor(32, 34, 42))
            for m_ang in (-0.65, -0.32, 0.0, 0.32, 0.65):
                mx = bx2 + math.sin(m_ang) * r2 * 0.36
                my = y2 + r2 * 0.22 + math.cos(m_ang) * r2 * 0.16
                p.drawEllipse(QPointF(mx, my), mouth_r, mouth_r)

            nose_grad = QLinearGradient(bx2, y2 - r2 * 0.08, bx2 + r2 * 1.05, y2 + r2 * 0.14)
            nose_grad.setColorAt(0.0, QColor(255, 148, 36))
            nose_grad.setColorAt(1.0, QColor(224, 86, 12))
            p.setPen(QPen(QColor(185, 68, 10), 0.9))
            p.setBrush(QBrush(nose_grad))
            nose = QPolygonF([
                QPointF(bx2, y2 - r2 * 0.08),
                QPointF(bx2 + r2 * 1.05, y2 + r2 * 0.06),
                QPointF(bx2, y2 + r2 * 0.16)
            ])
            p.drawPolygon(nose)

            brim_w = r2 * 2.05
            brim_h = max(4.2, r2 * 0.24)
            hat_w = r2 * 1.32
            hat_h = r2 * 0.88
            hat_top_y = y2 - r2 * 0.88 - hat_h

            p.setPen(QPen(QColor(20, 22, 28), 1.0))
            p.setBrush(QColor(34, 37, 45))
            p.drawRoundedRect(QRectF(bx2 - hat_w * 0.5, hat_top_y, hat_w, hat_h + 2.0), 3, 3)

            p.setPen(Qt.NoPen)
            p.setBrush(QColor(218, 36, 48))
            p.drawRect(QRectF(bx2 - hat_w * 0.5 + 0.5, y2 - r2 * 0.88 - max(4.0, r2 * 0.22), hat_w - 1.0, max(4.0, r2 * 0.22)))

            p.setPen(QPen(QColor(20, 22, 28), 1.0))
            p.setBrush(QColor(30, 33, 40))
            p.drawRoundedRect(QRectF(bx2 - brim_w * 0.5, y2 - r2 * 0.90, brim_w, brim_h), 3, 3)

            holly_x = bx2 + hat_w * 0.34
            holly_y = y2 - r2 * 0.92
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(42, 148, 68))
            p.drawEllipse(QPointF(holly_x - 3.5, holly_y - 2.5), 4.5, 2.4)
            p.drawEllipse(QPointF(holly_x + 3.0, holly_y - 3.5), 4.2, 2.2)
            p.setBrush(QColor(235, 38, 48))
            p.drawEllipse(QPointF(holly_x, holly_y - 1.5), 2.3, 2.3)
            p.drawEllipse(QPointF(holly_x + 2.8, holly_y - 0.8), 2.1, 2.1)

            p.restore()

    def _draw_footprints(self, p):
        if not self.cfg["footprints"]:
            return
        p.setPen(Qt.NoPen)
        for skey, fps in self.foot.items():
            s = self.surf_map.get(skey)
            if not s:
                continue
            for rel, born, d, side in fps:
                age = self.t - born
                alpha = int(110 * max(0.0, 1.0 - age / 18.0))
                if alpha <= 0:
                    continue
                x = s.left + rel
                if not any(a <= x <= b for a, b in s.ivs):
                    continue
                y = self.surf_y(s, x, 1) + 1.0
                p.setBrush(QColor(175, 195, 225, alpha))
                p.drawEllipse(QPointF(x, y + side * 1.2), 3.6, 1.5)

    def _draw_balls(self, p):
        for b in self.balls:
            if b.rest and b.skey and self.covered(b.x, b.y, b.skey):
                continue
            p.save()
            p.translate(b.x, b.y)
            p.rotate(b.ang)
            p.setPen(QPen(QColor(195, 212, 238), 1.2))
            p.setBrush(QColor(250, 252, 255))
            p.drawEllipse(QPointF(0, 0), b.r, b.r)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(225, 236, 250, 160))
            for ang, dist, rad in b.clumps:
                p.drawEllipse(QPointF(math.cos(ang) * b.r * dist, math.sin(ang) * b.r * dist),
                              b.r * rad, b.r * rad)
            p.restore()

    def paintEvent(self, e):
        self._sync_window_positions_fast()

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        # 1. Yılbaşı Ağacı
        p.save()
        p.setClipRect(QRectF(0, 0, self.sw, self.ground))
        self.tree.draw(p, int(self.tx), int(self.ty), self.cfg["lights"], self.glows, self.star_glow)
        p.restore()

        # 2. Geçici Kar İzleri
        self._draw_decals(p)

        # 3. Yığılan Karlar ve Ayak İzleri
        if self.cfg["accumulate"]:
            self._draw_piles(p)
            self._draw_footprints(p)

        # 4. Ayarlar Dişlisi
        gear_pm = self.gear_hover if self.gear_hovered else self.gear_normal
        p.drawPixmap(int(self.gear_rect.x()), int(self.gear_rect.y()), gear_pm)

        # 5. Kardan Adamlar ve Kartopları
        if self.cfg["snowballs"]:
            self._draw_snowmen(p)
            self._draw_balls(p)

        # 6. Minik Penguen
        if self.cfg["penguin_on"]:
            self.penguin.draw(p)

        # 7. Araçlar
        if self.sleigh:
            self.sleigh.draw(p)
        if self.heli:
            self.heli.draw(p)
        if self.plow:
            self.plow.draw(p)

        # 8. Kar Taneleri
        if self.cfg["snow_on"]:
            sz_mul = self.cfg["size"]
            amt = self.cfg["amount"]
            for i in range(min(amt, len(self.flakes))):
                f = self.flakes[i]
                if f.crystal:
                    p.save()
                    p.translate(f.x, f.y)
                    p.rotate(f.rot)
                    sc = 0.42 * f.z * sz_mul
                    p.scale(sc, sc)
                    p.drawPixmap(-18, -18, self.crystal)
                    p.restore()
                else:
                    pm = self.dots[f.bucket]
                    w = pm.width() * sz_mul
                    p.drawPixmap(QRectF(f.x - w / 2, f.y - w / 2, w, w), pm, QRectF(pm.rect()))

        # 9. Toz ve Kar Kütlesi Parçacıkları
        for pt in self.particles:
            u = pt.age / pt.life
            p.setOpacity(max(0.0, 1.0 - u))
            if pt.kind == 1:
                p.save()
                p.translate(pt.x, pt.y)
                p.rotate(pt.rot)
                p.drawPixmap(-18, -18, pt.spr)
                p.restore()
            else:
                s = pt.r * 3.2
                p.drawPixmap(QRectF(pt.x - s / 2, pt.y - s / 2, s, s), pt.spr, QRectF(pt.spr.rect()))
        p.setOpacity(1.0)
        p.end()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    ov = Overlay()
    ov.show()
    sys.exit(app.exec_())