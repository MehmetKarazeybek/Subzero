# -*- coding: utf-8 -*-
"""Yılbaşı ağacı (tasarım aynı). Her dal ayrı bir katman olduğundan fare üzerinde gezinince
dallar kök noktalarından yaylanarak sallanır, ağır sallanınca dallardan kar dökülür."""
from ky_common import *

AA = QPainter.Antialiasing | QPainter.SmoothPixmapTransform


class Tree:
    NR = 36

    def __init__(self):
        W, H = TREE_W, TREE_H
        rng = random.Random(7)
        cx = W / 2.0
        TOP, BOT = 52.0, H - 70.0
        NR = self.NR
        self.t = 0.0
        self.moving = False
        self.lights = []

        def rad(y):
            f = max(0.0, min(1.0, (y - TOP) / (BOT - TOP)))
            return 8 + 120 * f * (0.82 + 0.18 * ((f * 7) % 1))

        def rowy(i):
            return TOP + (BOT - TOP) * i / (NR - 1.0)

        # ---- sabit taban: gölge, gövde, etek, koyu çekirdek ----
        base = QPixmap(W, H)
        base.fill(Qt.transparent)
        p = QPainter(base)
        p.setRenderHints(AA)
        g = QRadialGradient(cx, H - 14, 150)
        g.setColorAt(0, QColor(0, 0, 0, 90))
        g.setColorAt(1, QColor(0, 0, 0, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(QRectF(cx - 150, H - 40, 300, 56))
        tg = QLinearGradient(cx - 12, 0, cx + 12, 0)
        tg.setColorAt(0, QColor(60, 35, 20))
        tg.setColorAt(0.5, QColor(105, 65, 35))
        tg.setColorAt(1, QColor(50, 30, 16))
        p.setBrush(QBrush(tg))
        p.drawRect(QRectF(cx - 12, BOT - 20, 24, 90))
        sg = QRadialGradient(cx, H - 32, 95)
        sg.setColorAt(0, QColor(190, 25, 35))
        sg.setColorAt(1, QColor(110, 10, 20))
        p.setBrush(QBrush(sg))
        p.setPen(QPen(QColor(250, 250, 250), 5))
        p.drawEllipse(QRectF(cx - 92, H - 54, 184, 44))
        cg = QLinearGradient(0, TOP, 0, BOT + 20)
        cg.setColorAt(0, QColor(8, 36, 18))
        cg.setColorAt(1, QColor(6, 28, 14))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(cg))
        p.drawPolygon(QPolygonF([QPointF(cx, TOP - 6), QPointF(cx + 98, BOT + 14), QPointF(cx - 98, BOT + 14)]))
        p.end()

        # ---- dal katmanları ----
        layers, idx = [], {}
        for i in range(NR):
            for side in (-1, 1):
                pm = QPixmap(150, 130)
                pm.fill(Qt.transparent)
                lp = QPainter(pm)
                lp.setRenderHints(AA)
                lx = cx - 140 if side < 0 else cx - 10
                ly = rowy(i) - 30
                lp.translate(-lx, -ly)
                idx[(i, side)] = len(layers)
                layers.append(dict(pm=pm, p=lp, lx=lx, ly=ly, px=cx, py=rowy(i), side=side,
                                   mx=cx + side * rad(rowy(i)) * 0.55, my=rowy(i) + 14,
                                   L=max(20.0, rad(rowy(i)) * 0.9), a=0.0, w=0.0))

        def draw_branch(lp, x0, y0, dr, L, droop, f):
            steps = max(4, int(L / 4.5))
            px, py = x0, y0
            for k in range(1, steps + 1):
                t = k / float(steps)
                x = x0 + dr * L * t
                y = y0 + droop * L * (t ** 1.5) + math.sin(t * 3 + x0) * 1.2
                ang = math.atan2(y - py, x - px)
                lp.setPen(QPen(QColor(58, 38, 24), max(1.0, 2.4 * (1 - t))))
                lp.drawLine(QPointF(px, py), QPointF(x, y))
                for _ in range(4):
                    side = rng.choice((-1, 1))
                    a = ang + side * rng.uniform(0.45, 1.25)
                    nl = rng.uniform(6, 12) * (1 - 0.3 * t) + 3
                    col = QColor.fromHsv(rng.randint(100, 138), rng.randint(170, 235),
                                         int(38 + rng.random() * 40 + t * 35 + f * 14))
                    lp.setPen(QPen(col, 1.3))
                    lp.drawLine(QPointF(x, y), QPointF(x + math.cos(a) * nl, y + math.sin(a) * nl))
                if t > 0.18 and rng.random() < 0.55:
                    lp.setPen(Qt.NoPen)
                    lp.setBrush(QColor(rng.randint(236, 250), rng.randint(242, 252), 255, rng.randint(190, 245)))
                    lp.drawEllipse(QRectF(x - 3, y - 3.2, rng.uniform(4, 9), rng.uniform(2, 3.6)))
                px, py = x, y

        for i in range(NR):
            f = i / (NR - 1.0)
            y = rowy(i)
            r = rad(y)
            for side in (-1, 1):
                lp = layers[idx[(i, side)]]["p"]
                for b in range(3):
                    L = max(16, r * rng.uniform(0.72, 1.05) * (1.0 if b < 2 else 0.55))
                    droop = 0.22 + 0.16 * f + rng.uniform(-0.05, 0.05) + (0.22 if b == 2 else 0)
                    draw_branch(lp, cx + rng.uniform(-3, 3), y + rng.uniform(-4, 4) + b * 3, side, L, droop, f)

        def lay_of(x, y):
            i = int(round((y - TOP) / (BOT - TOP) * (NR - 1)))
            i = max(0, min(NR - 1, i))
            return idx[(i, -1 if x < cx else 1)]

        # altın zincir + ışık yuvaları
        for s in range(8):
            f = 0.2 + s * 0.095
            y = TOP + (BOT - TOP) * f
            w = rad(y) * 0.86
            sag = 16 + 6 * f
            n = max(6, int(2 * w / 5))
            for k in range(n + 1):
                t = k / float(n)
                x = cx - w + 2 * w * t
                yy = y + sag * math.sin(math.pi * t) + (t - 0.5) * 8 * (1 if s % 2 else -1)
                li = lay_of(x, yy)
                lp = layers[li]["p"]
                lp.setPen(Qt.NoPen)
                bg = QRadialGradient(x - 0.7, yy - 0.7, 3)
                bg.setColorAt(0, QColor(255, 245, 190))
                bg.setColorAt(1, QColor(190, 135, 30))
                lp.setBrush(QBrush(bg))
                lp.drawEllipse(QPointF(x, yy), 2.2, 2.2)
                if k % 5 == 2:
                    self.lights.append((x, yy + 4, rng.randrange(len(LIGHT_COLORS)),
                                        rng.uniform(0, 6.28), rng.uniform(1.6, 3.4), li))
                    lp.setBrush(QColor(20, 50, 25))
                    lp.drawEllipse(QPointF(x, yy + 2), 1.6, 2.4)

        # süs topları
        palette = [QColor(200, 20, 35), QColor(230, 180, 50), QColor(30, 90, 190),
                   QColor(190, 195, 205), QColor(150, 20, 120), QColor(20, 140, 100)]
        for _ in range(26):
            y = TOP + (BOT - TOP) * rng.uniform(0.14, 0.95)
            x = cx + rng.uniform(-1, 1) * rad(y) * 0.74
            r = rng.uniform(6.5, 9)
            c = rng.choice(palette)
            lp = layers[lay_of(x, y)]["p"]
            lp.setPen(QPen(QColor(210, 180, 90), 1))
            lp.drawLine(QPointF(x, y - r - 5), QPointF(x, y - r))
            lp.setPen(Qt.NoPen)
            lp.setBrush(QColor(215, 180, 80))
            lp.drawRect(QRectF(x - 2.5, y - r - 3, 5, 4))
            bg = QRadialGradient(QPointF(x - r * 0.3, y - r * 0.35), r * 1.4)
            bg.setColorAt(0, c.lighter(185))
            bg.setColorAt(0.45, c)
            bg.setColorAt(1, c.darker(230))
            lp.setBrush(QBrush(bg))
            lp.drawEllipse(QPointF(x, y), r, r)
            lp.setBrush(QColor(255, 255, 255, 215))
            lp.drawEllipse(QPointF(x - r * 0.38, y - r * 0.42), r * 0.22, r * 0.16)

        for l in layers:
            l["p"].end()

        # ---- tepe: sürgün + yıldız ----
        tpm = QPixmap(100, 90)
        tpm.fill(Qt.transparent)
        tp = QPainter(tpm)
        tp.setRenderHints(AA)
        tlx, tly = cx - 50, TOP - 56
        tp.translate(-tlx, -tly)
        for _ in range(26):
            a = math.radians(-90 + rng.uniform(-42, 42))
            nl = rng.uniform(10, 26)
            col = QColor.fromHsv(rng.randint(105, 135), rng.randint(170, 230), rng.randint(60, 120))
            tp.setPen(QPen(col, 1.4))
            tp.drawLine(QPointF(cx, TOP + 4), QPointF(cx + math.cos(a) * nl, TOP + 4 + math.sin(a) * nl))
        sx, sy = cx, TOP - 6
        pts = []
        for k in range(10):
            a = math.radians(-90 + k * 36)
            rr = 21 if k % 2 == 0 else 8.8
            pts.append(QPointF(sx + math.cos(a) * rr, sy + math.sin(a) * rr))
        sg2 = QLinearGradient(sx - 20, sy - 20, sx + 20, sy + 20)
        sg2.setColorAt(0, QColor(255, 244, 170))
        sg2.setColorAt(0.5, QColor(250, 200, 60))
        sg2.setColorAt(1, QColor(200, 140, 20))
        tp.setBrush(QBrush(sg2))
        tp.setPen(QPen(QColor(170, 115, 15), 1))
        tp.drawPolygon(QPolygonF(pts))
        tp.end()
        layers.append(dict(pm=tpm, lx=tlx, ly=tly, px=cx, py=TOP + 20, side=0, mx=cx, my=TOP, L=40.0,
                           a=0.0, w=0.0))
        self.star = (sx, sy)

        # ---- ön: hediyeler ----
        front = QPixmap(W, H)
        front.fill(Qt.transparent)
        p = QPainter(front)
        p.setRenderHints(AA)

        def present(x, y, w, h, col, rib):
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 70))
            p.drawEllipse(QRectF(x - 3, y + h - 4, w + 6, 8))
            g2 = QLinearGradient(x, y, x + w, y + h)
            g2.setColorAt(0, col.lighter(130))
            g2.setColorAt(1, col.darker(150))
            p.setBrush(QBrush(g2))
            p.setPen(QPen(col.darker(180), 1))
            p.drawRect(QRectF(x, y, w, h))
            p.setPen(Qt.NoPen)
            p.setBrush(rib)
            p.drawRect(QRectF(x + w / 2 - 3, y, 6, h))
            p.drawRect(QRectF(x, y + h / 2 - 3, w, 6))
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(rib, 2.2))
            p.drawEllipse(QRectF(x + w / 2 - 11, y - 9, 11, 9))
            p.drawEllipse(QRectF(x + w / 2, y - 9, 11, 9))

        present(cx - 118, H - 50, 38, 32, QColor(30, 90, 200), QColor(240, 210, 90))
        present(cx - 80, H - 38, 26, 24, QColor(200, 30, 50), QColor(245, 245, 245))
        present(cx + 74, H - 46, 40, 34, QColor(40, 150, 90), QColor(230, 40, 50))
        present(cx + 48, H - 34, 24, 22, QColor(150, 40, 150), QColor(245, 215, 100))
        p.end()

        self.base, self.front, self.layers = base, front, layers
        self.top_layer = len(layers) - 1
        # sabit bileşik (hareket yokken tek çizim)
        st = QPixmap(W, H)
        st.fill(Qt.transparent)
        p = QPainter(st)
        p.setRenderHints(AA)
        p.drawPixmap(0, 0, base)
        for l in layers:
            p.drawPixmap(int(l["lx"]), int(l["ly"]), l["pm"])
        p.drawPixmap(0, 0, front)
        p.end()
        self.static = st
        for k, l in enumerate(layers):
            l["ph"] = k * 0.7

    # ---------------- fizik ----------------
    def update(self, dt, cur, vel, active, emit):
        """cur: imlecin ağaç koordinatındaki konumu (None = uzakta); vel: imleç hızı (px/s)."""
        self.t += dt
        sp = math.hypot(vel[0], vel[1]) if cur else 0.0
        moving = False
        for l in self.layers:
            if l["side"] == 0:
                continue
            a, w = l["a"], l["w"]
            if cur and active and sp > 40:
                d = math.hypot(cur[0] - l["mx"], cur[1] - l["my"])
                if d < 85:
                    f = (1 - d / 85.0) ** 2
                    tgt = (vel[1] * l["side"] / l["L"] * 0.6 +
                           f * sp * 0.0012 * l["side"] * (1 if cur[1] < l["my"] else -1))
                    w += (tgt - w) * min(1.0, 14 * dt) * f
            w += (-58.0 * a - 4.2 * w) * dt
            a += w * dt
            a = max(-0.4, min(0.4, a))
            l["a"], l["w"] = a, w
            if abs(a) > 0.0012 or abs(w) > 0.012:
                moving = True
                if abs(w) > 2.3 and random.random() < dt * 9:
                    tx = l["px"] + l["side"] * l["L"] * 0.85
                    emit(tx + random.uniform(-6, 6), l["my"] + random.uniform(0, 10))
            else:
                l["a"] = l["w"] = 0.0
        self.moving = moving

    def xf(self, li, x, y):
        l = self.layers[li]
        if not self.moving or l["a"] == 0.0:
            return x, y
        c, s = math.cos(l["a"]), math.sin(l["a"])
        dx, dy = x - l["px"], y - l["py"]
        return l["px"] + dx * c - dy * s, l["py"] + dx * s + dy * c

    def draw(self, p, tx, ty, lights_on, glows, star_glow):
        if not self.moving:
            p.drawPixmap(tx, ty, self.static)
        else:
            p.drawPixmap(tx, ty, self.base)
            for l in self.layers:
                if l["a"] == 0.0:
                    p.drawPixmap(int(tx + l["lx"]), int(ty + l["ly"]), l["pm"])
                else:
                    p.save()
                    p.translate(tx + l["px"], ty + l["py"])
                    p.rotate(math.degrees(l["a"]))
                    p.drawPixmap(int(l["lx"] - l["px"]), int(l["ly"] - l["py"]), l["pm"])
                    p.restore()
            p.drawPixmap(tx, ty, self.front)
        if lights_on:
            p.setCompositionMode(QPainter.CompositionMode_Plus)
            for lx, ly, ci, ph, sp, li in self.lights:
                a = 0.5 + 0.5 * math.sin(self.t * sp + ph)
                x, y = self.xf(li, lx, ly)
                gl = glows[ci]
                p.setOpacity(0.25 + 0.75 * a)
                p.drawPixmap(int(tx + x - gl.width() / 2), int(ty + y - gl.height() / 2), gl)
            p.setOpacity(0.55 + 0.35 * math.sin(self.t * 1.7))
            sx, sy = self.star
            p.drawPixmap(int(tx + sx - star_glow.width() / 2), int(ty + sy - star_glow.height() / 2), star_glow)
            p.setOpacity(1.0)
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
