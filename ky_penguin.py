# -*- coding: utf-8 -*-
"""Minik sevimli penguen: kar yığınlarında yürür (ayak izi bırakır), göbeğinin üstünde kayar,
yuvarlanır. Fareyle tutulup atılabilir; kartopu çarparsa yuvarlanarak savrulur."""
from ky_common import *

AA = QPainter.Antialiasing | QPainter.SmoothPixmapTransform


class Penguin:
    R = 22.0
    SCALE = 1.4

    def __init__(self, ov):
        self.ov = ov
        self.hist = deque(maxlen=12)
        self.reset()

    def reset(self):
        ov = self.ov
        # Açık bir yüzey aralığı seç ki penguen boşluğa düşüp sonsuz döngüye girmesin
        valid_xs = []
        gs = ov.surf_map.get("ground") if hasattr(ov, "surf_map") else None
        if gs and gs.ivs:
            for a, b in gs.ivs:
                if b - a >= 30:
                    valid_xs.append((a + 15, b - 15))
        if valid_xs:
            lo, hi = random.choice(valid_xs)
            self.x = random.uniform(lo, hi)
        else:
            self.x = random.uniform(ov.sw * 0.15, ov.sw * 0.85)
        self.y = -40.0
        self.vx = self.vy = 0.0
        self.dir = 1
        self.state = "fly"
        self.skey = None
        self.rel = 0.0
        self.ts = 0.0
        self.phase = 0.0
        self.rot = 0.0
        self.vrot = 0.0
        self.blink = random.uniform(1, 4)
        self.stepd = 0.0
        self.idle_t = 1.0
        self.walk_t = 5.0
        self.gx = self.gy = 0.0

    # ---------------- fare ----------------
    def hit(self, x, y):
        return self.state != "fly" and (x - self.x) ** 2 + (y - (self.y - 22)) ** 2 <= 28 * 28

    def pick(self, cx, cy):
        self.state = "held"
        self.skey = None
        self.gx, self.gy = self.x - cx, self.y - cy
        self.hist.clear()
        self.rot = 0.0

    def hold(self, cx, cy, t):
        self.x, self.y = cx + self.gx, cy + self.gy
        self.hist.append((t, self.x, self.y))
        self.rot = math.sin(t * 9) * 8

    def release(self, t):
        pts = [h for h in self.hist if t - h[0] <= 0.12]
        vx = vy = 0.0
        if len(pts) >= 2 and pts[-1][0] - pts[0][0] > 0.015:
            dt = pts[-1][0] - pts[0][0]
            vx, vy = (pts[-1][1] - pts[0][1]) / dt, (pts[-1][2] - pts[0][2]) / dt
        sp = math.hypot(vx, vy)
        if sp > 2400:
            vx, vy = vx * 2400 / sp, vy * 2400 / sp
        self.start_fly(vx, vy, math.copysign(random.uniform(300, 600), vx or 1) if sp > 450 else 0.0)

    def knock(self, vx, vy):
        self.start_fly(vx, vy - 250, math.copysign(random.uniform(400, 650), vx or 1))

    def start_fly(self, vx, vy, vrot=0.0):
        self.state = "fly"
        self.skey = None
        self.vx, self.vy, self.vrot = vx, vy, vrot
        if abs(vx) > 10:
            self.dir = 1 if vx > 0 else -1

    # ---------------- davranış ----------------
    def to_idle(self):
        self.state = "idle"
        self.ts = 0.0
        self.idle_t = random.uniform(1.5, 4.5)

    def height_at(self, s, x):
        h = self.ov.piles.get(s.key)
        if not h:
            return 0.0
        i = int((x - s.left) // STEP)
        return h[max(0, min(len(h) - 1, i))]

    def choose(self, s):
        x = s.left + self.rel
        r = random.random()
        self.ts = 0.0
        if r < 0.58:
            hl, hr = self.height_at(s, x - 50), self.height_at(s, x + 50)
            self.dir = 1 if hr > hl + 0.6 else (-1 if hl > hr + 0.6 else random.choice((-1, 1)))
            self.state, self.walk_t = "walk", random.uniform(3, 8)
        elif r < 0.76:
            self.dir = random.choice((-1, 1))
            self.state, self.vx = "slide", self.dir * 165.0
        elif r < 0.9:
            self.dir = random.choice((-1, 1))
            self.state, self.vx = "roll", self.dir * 130.0
            self.vrot = abs(self.vx) / self.R * 57.3
        else:
            self.to_idle()

    def footprint(self):
        ov = self.ov
        if not ov.cfg["footprints"] or self.skey is None:
            return
        L = ov.foot.setdefault(self.skey, [])
        L.append((self.rel + 4 * self.dir, ov.t, self.dir, 1 if len(L) % 2 else -1))
        if len(L) > 80:
            L.pop(0)

    def update(self, dt):
        ov = self.ov
        self.ts += dt
        self.blink -= dt
        if self.blink < -0.14:
            self.blink = random.uniform(2, 5)
        st = self.state
        if st == "held":
            self.phase += dt * 14
            return
        if st == "fly":
            self.fly(dt)
            return
        s = ov.surf_map.get(self.skey)
        if s is None or not (0 <= self.rel < s.width) or not s.ivs:
            self.start_fly(0, -60, random.choice((-1, 1)) * 250)
            return
        mi = ov.move_info.get(self.skey)
        if mi and mi[0] > 350:
            self.start_fly(mi[1] * 0.4, mi[2] * 0.4 - 120, random.choice((-1, 1)) * 300)
            return
        if st == "idle":
            if self.ts > self.idle_t:
                self.choose(s)
        elif st == "walk":
            v = 36.0 * self.dir
            self.rel += v * dt
            self.phase += dt * 10
            self.stepd += abs(v) * dt
            if self.stepd >= 11.0:
                self.stepd = 0.0
                self.footprint()
            if self.ts > self.walk_t:
                self.to_idle()
        elif st == "slide":
            sp = max(0.0, abs(self.vx) - 75 * dt)
            self.vx = math.copysign(sp, self.vx)
            self.rel += self.vx * dt
            self.rot = min(90.0, self.rot + 420 * dt)
            if sp < 14:
                self.state, self.ts = "getup", 0.0
        elif st == "roll":
            sp = max(0.0, abs(self.vx) - 55 * dt)
            self.vx = math.copysign(sp, self.vx)
            self.rel += self.vx * dt
            self.rot += self.vrot * dt
            if sp < 22:
                self.rot %= 360
                if self.rot > 180:
                    self.rot -= 360
                self.state, self.ts = "getup", 0.0
        elif st == "getup":
            self.rot *= max(0.0, 1 - 7 * dt)
            if abs(self.rot) < 2:
                self.rot = 0.0
                self.to_idle()
        x = s.left + self.rel
        if not any(a + 5 <= x <= b - 5 for a, b in s.ivs):
            if self.state in ("slide", "roll"):
                self.start_fly(self.vx, -90, self.vrot if self.state == "roll" else 120)
                return
            self.dir = -self.dir
            self.rel += self.dir * 6
            x = s.left + self.rel
        self.x = x
        self.y = ov.surf_y(s, x, 3) + 1.5

    def fly(self, dt):
        ov = self.ov
        self.vy += 1700 * dt
        py = self.y
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.rot += self.vrot * dt
        if self.x < 16:
            self.x, self.vx = 16, abs(self.vx) * 0.5
        elif self.x > ov.sw - 16:
            self.x, self.vx = ov.sw - 16, -abs(self.vx) * 0.5

        if self.vy >= 0:
            for s in ov.surfaces:
                if not (s.left <= self.x < s.left + s.width) or not any(a <= self.x <= b for a, b in s.ivs):
                    continue
                sy = ov.surf_y(s, self.x, 3) + 1.5
                # Süpürme kontrolü: hızlı düşerken yüzeyi asla ıskalamaz
                if py <= sy + 8 and self.y >= sy - 2 and self.y < s.top + 28:
                    speed = math.hypot(self.vx, self.vy)
                    self.skey, self.rel, self.y = s.key, self.x - s.left, sy
                    if abs(self.vx) > 10:
                        self.dir = 1 if self.vx > 0 else -1
                    self.rot %= 360
                    if self.rot > 180:
                        self.rot -= 360
                    if speed > 560:
                        self.state, self.vx = "roll", self.vx * 0.8
                        self.vrot = max(abs(self.vx), 80) / self.R * 57.3
                    else:
                        self.state, self.ts, self.vx = "getup", 0.0, 0.0
                    return

        # Ekranın en altına gelirse zemine doğrudan oturt (sonsuz düşüşü kesin engeller)
        if self.y >= ov.ground:
            gs = ov.surf_map.get("ground")
            if gs and gs.ivs:
                best_x = self.x
                if not any(a <= self.x <= b for a, b in gs.ivs):
                    a, b = random.choice(gs.ivs)
                    best_x = (a + b) * 0.5
                self.x = best_x
                self.skey = "ground"
                self.rel = self.x - gs.left
                self.y = ov.surf_y(gs, self.x, 3) + 1.5
                self.state, self.ts, self.vx, self.vy, self.rot, self.vrot = "getup", 0.0, 0.0, 0.0, 0.0, 0.0
            else:
                self.reset()

    # ---------------- çizim ----------------
    def flipper(self, p, x, y, ang, col):
        p.save()
        p.translate(x, y)
        p.rotate(ang)
        p.setPen(Qt.NoPen)
        p.setBrush(col)
        p.drawEllipse(QRectF(-2.6, 0, 5.2, 12.5))
        p.restore()

    def draw(self, p):
        ov = self.ov
        if self.skey and self.skey != "ground" and ov.covered(self.x, self.y, self.skey):
            return
        st = self.state
        sc = self.SCALE
        if st not in ("fly", "held"):
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(40, 60, 100, 70))
            p.drawEllipse(QPointF(self.x, self.y + 1.0), 11 * sc, 2.6 * sc)
        p.save()
        p.translate(self.x, self.y - 16 * sc)
        p.scale(self.dir * sc, sc)
        ph = self.phase
        p.rotate(self.rot + (6 * math.sin(ph) if st == "walk" else 0))
        p.setPen(Qt.NoPen)
        air = st in ("fly", "held")
        for k, fx in enumerate((-4.6, 4.6)):
            lift = max(0.0, math.sin(ph + k * math.pi)) * 3.0 if st == "walk" else 0.0
            sw = 0.0
            if air:
                sw = math.sin(ph * 0.8 + k * 1.6) * 3
                lift = 2 + abs(sw) * 0.3
            p.setBrush(lin_c(255, 160, 40))
            p.drawEllipse(QPointF(fx + sw, 15.2 - lift), 4.3, 2.1)
        p.setBrush(QColor(22, 26, 38))
        p.drawPolygon(QPolygonF([QPointF(-9, 9), QPointF(-15.5, 15), QPointF(-6, 14)]))
        if st == "slide":
            fa = 75.0
        elif st == "roll":
            fa = 30.0
        elif air:
            fa = 55 + 30 * math.sin(ph * 2)
        else:
            fa = 12 + 20 * math.sin(ph) if st == "walk" else 10 + 2 * math.sin(ov.t * 2)
        self.flipper(p, -2.5, -5, -fa * 0.4, QColor(14, 17, 26))
        g = QLinearGradient(-10, 0, 10, 0)
        g.setColorAt(0, QColor(52, 60, 84))
        g.setColorAt(0.4, QColor(26, 30, 44))
        g.setColorAt(1, QColor(14, 16, 26))
        p.setBrush(QBrush(g))
        p.setPen(QPen(QColor(8, 10, 16), 0.8))
        p.drawEllipse(QRectF(-10.5, -17, 21, 33))
        p.setPen(Qt.NoPen)
        bg = QLinearGradient(0, -6, 0, 15)
        bg.setColorAt(0, QColor(252, 252, 254))
        bg.setColorAt(1, QColor(204, 214, 232))
        p.setBrush(QBrush(bg))
        p.drawEllipse(QRectF(-1.2, -5, 11.8, 20))
        p.setBrush(QColor(250, 250, 253))
        p.drawEllipse(QRectF(1.2, -13.6, 9.2, 10))
        p.setBrush(QColor(255, 140, 155, 100))
        p.drawEllipse(QPointF(3.4, -8.2), 2.6, 1.7)
        if self.blink > 0:
            p.setBrush(QColor(255, 255, 255))
            p.drawEllipse(QPointF(5.4, -11.6), 2.5, 2.7)
            p.setBrush(QColor(12, 12, 16))
            p.drawEllipse(QPointF(5.9, -11.4), 1.6, 1.8)
            p.setBrush(QColor(255, 255, 255))
            p.drawEllipse(QPointF(6.4, -12.0), 0.6, 0.6)
        else:
            p.setPen(QPen(QColor(12, 12, 16), 1.2))
            p.drawLine(QPointF(3.4, -11.4), QPointF(7.4, -11.4))
            p.setPen(Qt.NoPen)
        bk = QLinearGradient(0, -10, 0, -6)
        bk.setColorAt(0, QColor(255, 176, 46))
        bk.setColorAt(1, QColor(228, 108, 10))
        p.setBrush(QBrush(bk))
        p.drawPolygon(QPolygonF([QPointF(9.4, -10.2), QPointF(16, -8.3), QPointF(9.4, -6.0)]))
        self.flipper(p, -0.8, -5, fa, QColor(24, 28, 42))
        p.restore()


def lin_c(r, g, b):
    return QColor(r, g, b)