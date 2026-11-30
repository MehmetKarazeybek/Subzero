# -*- coding: utf-8 -*-
"""Araçlar: kar küreme makinesi (altta), helikopter (pencere üstleri), kızaklı Noel Baba."""
from ky_common import *

AA = QPainter.Antialiasing | QPainter.SmoothPixmapTransform


def lin(x0, y0, x1, y1, *stops):
    g = QLinearGradient(x0, y0, x1, y1)
    for pos, col in stops:
        g.setColorAt(pos, col)
    return QBrush(g)


# =============================== KAR KÜREME MAKİNESİ ===============================
_PLOW = {}


def plow_sprite():
    if "s" in _PLOW:
        return _PLOW["s"]
    pm = QPixmap(272, 112)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHints(AA)
    p.setPen(QPen(QColor(20, 20, 24), 1))
    p.setBrush(QColor(38, 40, 46))
    p.drawRect(QRectF(14, 70, 200, 10))
    # arka kasa (tuz serpici)
    p.setPen(QPen(QColor(120, 60, 5), 1.2))
    p.setBrush(lin(0, 40, 0, 70, (0, QColor(255, 168, 40)), (1, QColor(210, 96, 8))))
    p.drawPolygon(QPolygonF([QPointF(8, 40), QPointF(124, 40), QPointF(128, 70), QPointF(10, 70)]))
    p.setPen(QPen(QColor(150, 75, 5), 1))
    for x in range(26, 122, 16):
        p.drawLine(QPointF(x, 42), QPointF(x + 1, 68))
    p.setPen(QPen(QColor(255, 215, 150), 2))
    p.drawLine(QPointF(8, 40), QPointF(124, 40))
    # teker yuvaları
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(16, 16, 18))
    for cx in (44, 76, 190):
        p.drawEllipse(QPointF(cx, 85), 21, 21)
    # kabin
    cab = QPainterPath(QPointF(128, 70))
    cab.lineTo(128, 30)
    cab.quadTo(QPointF(128, 22), QPointF(136, 22))
    cab.lineTo(162, 22)
    cab.lineTo(181, 46)
    cab.lineTo(181, 70)
    cab.closeSubpath()
    p.setPen(QPen(QColor(120, 60, 5), 1.2))
    p.setBrush(lin(0, 22, 0, 70, (0, QColor(255, 182, 52)), (1, QColor(214, 100, 8))))
    p.drawPath(cab)
    p.setPen(QPen(QColor(30, 40, 60), 1.2))
    p.setBrush(lin(0, 27, 0, 44, (0, QColor(150, 205, 235)), (1, QColor(40, 80, 120))))
    p.drawPolygon(QPolygonF([QPointF(138, 28), QPointF(160, 28), QPointF(174, 45), QPointF(138, 45)]))
    p.setPen(QPen(QColor(255, 255, 255, 150), 1.4))
    p.drawLine(QPointF(142, 31), QPointF(154, 31))
    p.setPen(QPen(QColor(130, 65, 5), 1))
    p.drawLine(QPointF(152, 47), QPointF(152, 68))
    p.drawLine(QPointF(156, 55), QPointF(163, 55))
    p.setPen(QPen(QColor(25, 25, 28), 2))
    p.drawLine(QPointF(132, 38), QPointF(124, 42))       # ayna
    # kaput + ızgara + farlar
    p.setPen(QPen(QColor(120, 60, 5), 1.2))
    p.setBrush(lin(0, 48, 0, 70, (0, QColor(255, 175, 45)), (1, QColor(205, 95, 8))))
    p.drawPolygon(QPolygonF([QPointF(181, 48), QPointF(212, 54), QPointF(214, 71), QPointF(181, 71)]))
    p.setPen(QPen(QColor(210, 214, 220), 1))
    p.setBrush(QColor(60, 62, 68))
    p.drawRect(QRectF(207, 56, 7, 14))
    for y in (59, 62, 65, 68):
        p.drawLine(QPointF(207, y), QPointF(214, y))
    p.setPen(QPen(QColor(90, 70, 10), 1))
    p.setBrush(lin(0, 0, 1, 1, (0, QColor(255, 250, 200)), (1, QColor(250, 210, 80))))
    p.drawEllipse(QRectF(204, 51, 9, 7))
    # tampon
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(30, 30, 34))
    p.drawRect(QRectF(176, 71, 42, 8))
    p.setBrush(QColor(255, 210, 40))
    for x in range(178, 216, 10):
        p.drawPolygon(QPolygonF([QPointF(x, 71), QPointF(x + 5, 71), QPointF(x + 2, 79), QPointF(x - 3, 79)]))
    # kar küreme bıçağı (V-bıçak): taşıyıcı kollar + kavisli levha
    p.setPen(QPen(QColor(50, 52, 58), 4))
    p.drawLine(QPointF(196, 74), QPointF(236, 84))
    p.drawLine(QPointF(200, 66), QPointF(232, 56))
    blade = QPainterPath(QPointF(222, 30))
    blade.quadTo(QPointF(244, 34), QPointF(254, 72))
    blade.lineTo(258, 101)
    blade.lineTo(246, 103)
    blade.quadTo(QPointF(238, 80), QPointF(222, 56))
    blade.closeSubpath()
    p.setPen(QPen(QColor(110, 80, 0), 1.4))
    p.setBrush(lin(222, 30, 258, 100, (0, QColor(255, 220, 70)), (1, QColor(230, 170, 10))))
    p.drawPath(blade)
    p.setClipPath(blade)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(25, 25, 28))
    for k in range(-3, 9):
        x = 216 + k * 14
        p.drawPolygon(QPolygonF([QPointF(x, 28), QPointF(x + 7, 28), QPointF(x + 25, 110), QPointF(x + 18, 110)]))
    p.setClipping(False)
    p.setPen(QPen(QColor(190, 195, 205), 2.4))                # çelik kesici kenar
    p.drawLine(QPointF(247, 102), QPointF(258, 101))
    # tavan ışık barı
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(40, 40, 44))
    p.drawRect(QRectF(144, 17, 20, 5))
    p.setBrush(QColor(255, 170, 20))
    p.drawEllipse(QRectF(146, 11, 7, 7))
    p.drawEllipse(QRectF(155, 11, 7, 7))
    # egzoz
    p.setBrush(QColor(70, 72, 80))
    p.drawRect(QRectF(121, 14, 4, 28))
    p.end()
    _PLOW["s"] = pm
    return pm


class Plow:
    def __init__(self, ov):
        self.ov = ov
        self.x = -20.0                # bıçağın ön ucu
        self.v = 205.0
        self.heap = 0.0
        self.wa = 0.0
        self.t = 0.0
        self.smoke = []
        self.done = False
        self.spr = plow_sprite()
        self.beacon = make_glow(70, (255, 160, 20))
        self.beam = None

    def update(self, dt):
        ov = self.ov
        self.t += dt
        nx = self.x + self.v * dt
        h = ov.piles.get("ground")
        if h:
            lo, hi = max(0, int((self.x + 6) // STEP)), min(len(h) - 1, int((nx + 18) // STEP))
            got = 0.0
            for i in range(lo, hi + 1):
                if h[i] > 0.3:
                    got += (h[i] - 0.3) * STEP
                    h[i] = 0.3
            if got:
                self.heap += got
                ov.pdirty.add("ground")
        self.x = nx
        self.wa += self.v * dt / 17.0
        if self.heap > 0.5:                                  # kar bıçaktan fırlar
            thr = self.heap * 0.9 * dt
            self.heap -= thr
            for _ in range(min(7, int(thr / 5) + (1 if random.random() < 0.6 else 0))):
                ov.powder(self.x + 6 + random.uniform(0, 12), ov.ground - random.uniform(14, 34),
                          self.v * 0.5 + random.uniform(10, 240), random.uniform(-330, -90),
                          random.uniform(2.5, 5.8), random.uniform(0.6, 1.3), 0.85)
        if random.random() < dt * 14:                        # egzoz dumanı
            self.smoke.append([self.x - 256 + 123, ov.ground - 103 + 12, 0.0])
        for s in self.smoke:
            s[2] += dt
            s[1] -= 26 * dt
            s[0] -= 18 * dt
        self.smoke = [s for s in self.smoke if s[2] < 1.4]
        if self.x > ov.sw + 300:
            self.done = True

    def wheel(self, p, cx, cy):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(22, 22, 24))
        p.drawEllipse(QPointF(cx, cy), 18, 18)
        p.setPen(QPen(QColor(56, 56, 60), 2))
        for k in range(12):
            a = self.wa + k * math.pi / 6
            p.drawLine(QPointF(cx + math.cos(a) * 15.2, cy + math.sin(a) * 15.2),
                       QPointF(cx + math.cos(a) * 18, cy + math.sin(a) * 18))
        g = QRadialGradient(cx - 3, cy - 3, 12)
        g.setColorAt(0, QColor(220, 224, 232))
        g.setColorAt(1, QColor(110, 114, 124))
        p.setBrush(QBrush(g))
        p.setPen(QPen(QColor(60, 60, 66), 1))
        p.drawEllipse(QPointF(cx, cy), 10.5, 10.5)
        p.setPen(QPen(QColor(70, 72, 80), 1.6))
        for k in range(5):
            a = self.wa * 1.0 + k * 2 * math.pi / 5
            p.drawLine(QPointF(cx, cy), QPointF(cx + math.cos(a) * 9, cy + math.sin(a) * 9))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(50, 52, 58))
        p.drawEllipse(QPointF(cx, cy), 3.2, 3.2)

    def draw(self, p):
        ov = self.ov
        gy = ov.ground
        sx, sy = self.x - 256, gy - 103 + 1
        for sm in self.smoke:                                 # egzoz
            u = sm[2] / 1.4
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(90, 92, 100, int(110 * (1 - u))))
            p.drawEllipse(QPointF(sm[0], sm[1]), 3 + u * 9, 3 + u * 9)
        p.setCompositionMode(QPainter.CompositionMode_Plus)   # far ışığı
        hx, hy = sx + 210, sy + 55
        beam = QPolygonF([QPointF(hx, hy), QPointF(hx + 300, hy - 40), QPointF(hx + 300, hy + 60)])
        g = QLinearGradient(hx, hy, hx + 300, hy)
        g.setColorAt(0, QColor(255, 240, 180, 95))
        g.setColorAt(1, QColor(255, 240, 180, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawPolygon(beam)
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        p.drawPixmap(int(sx), int(sy), self.spr)
        for cx in (44, 76, 190):
            self.wheel(p, sx + cx, sy + 85)
        if self.heap > 0.5:                                   # bıçağın önündeki kar yığını
            w = min(86.0, 8 + math.sqrt(self.heap) * 1.5)
            hh = min(38.0, 2 + math.sqrt(self.heap) * 0.55)
            x0 = self.x - 4
            path = QPainterPath(QPointF(x0, gy))
            path.lineTo(x0, gy - hh * 0.8)
            path.cubicTo(QPointF(x0 + w * 0.15, gy - hh * 1.15), QPointF(x0 + w * 0.5, gy - hh * 0.8),
                         QPointF(x0 + w, gy))
            path.closeSubpath()
            p.setPen(QPen(QColor(150, 170, 205, 160), 1))
            p.setBrush(lin(0, gy - hh, 0, gy, (0, QColor(255, 255, 255)), (1, QColor(198, 214, 238))))
            p.drawPath(path)
        a = 0.25 + 0.75 * (1.0 if math.sin(self.t * 9) > 0 else 0.0)
        p.setCompositionMode(QPainter.CompositionMode_Plus)
        p.setOpacity(a)
        p.drawPixmap(int(sx + 154 - 35), int(sy + 14 - 35), self.beacon)
        p.setOpacity(1.0)
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)


# =============================== HELİKOPTER ===============================
_HELI = {}


def heli_sprite():
    if "s" in _HELI:
        return _HELI["s"]
    # Sprite sağa (+X) bakar şekilde çizilir; burun sağda (x=166), kuyruk solda (x=14)
    pm = QPixmap(184, 80)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHints(AA)

    # Kuyruk bomu (sol tarafta)
    p.setPen(QPen(QColor(90, 12, 16), 1))
    p.setBrush(lin(0, 26, 0, 42, (0, QColor(200, 34, 38)), (1, QColor(120, 14, 20))))
    p.drawPolygon(QPolygonF([QPointF(84, 26), QPointF(16, 31), QPointF(13, 37), QPointF(84, 43)]))
    # Dikey kuyruk yüzgeci
    p.drawPolygon(QPolygonF([QPointF(28, 32), QPointF(13, 10), QPointF(7, 12), QPointF(14, 37)]))
    # Yatay dengeleyici
    p.setBrush(QColor(150, 20, 26))
    p.drawPolygon(QPolygonF([QPointF(38, 37), QPointF(18, 39), QPointF(26, 46)]))

    # Ana gövde (burun sağda, kokpit camı önde)
    body = QPainterPath(QPointF(166, 40))
    body.quadTo(QPointF(166, 16), QPointF(128, 14))
    body.lineTo(88, 16)
    body.quadTo(QPointF(56, 22), QPointF(54, 40))
    body.quadTo(QPointF(58, 58), QPointF(88, 60))
    body.lineTo(144, 60)
    body.quadTo(QPointF(166, 58), QPointF(166, 40))
    p.setPen(QPen(QColor(90, 12, 16), 1.2))
    p.setBrush(lin(0, 14, 0, 60, (0, QColor(238, 62, 60)), (0.55, QColor(190, 28, 34)), (1, QColor(128, 16, 22))))
    p.drawPath(body)

    # Beyaz şerit
    p.setClipPath(body)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(250, 250, 252))
    p.drawPolygon(QPolygonF([QPointF(50, 36), QPointF(170, 44), QPointF(170, 50), QPointF(50, 42)]))
    p.setClipping(False)

    # Kokpit ön camı (sağ tarafta, buruna doğru eğimli)
    p.setPen(QPen(QColor(30, 44, 70), 1.2))
    p.setBrush(lin(0, 20, 0, 40, (0, QColor(150, 205, 240)), (1, QColor(24, 46, 92))))
    p.drawPolygon(QPolygonF([QPointF(126, 18), QPointF(152, 23), QPointF(163, 38), QPointF(126, 38)]))
    # Cam parlaması
    p.setPen(QPen(QColor(255, 255, 255, 180), 1.6))
    p.drawLine(QPointF(131, 22), QPointF(146, 25))
    # Yan kapı çizgisi ve camı
    p.setPen(QPen(QColor(100, 14, 18), 1))
    p.drawLine(QPointF(114, 18), QPointF(114, 57))
    p.setBrush(lin(0, 20, 0, 36, (0, QColor(135, 190, 230)), (1, QColor(24, 46, 92))))
    p.drawRoundedRect(QRectF(94, 21, 16, 15), 3, 3)

    # Motor kaportası ve rotor mili
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(64, 66, 74))
    p.drawRoundedRect(QRectF(92, 6, 52, 12), 4, 4)
    p.setBrush(QColor(40, 42, 48))
    p.drawRect(QRectF(115, 2, 5, 6))

    # İniş kızakları
    sk = QPen(QColor(52, 54, 60), 3)
    sk.setCapStyle(Qt.RoundCap)
    p.setPen(sk)
    p.drawLine(QPointF(72, 72), QPointF(160, 72))
    p.drawLine(QPointF(160, 72), QPointF(168, 65))
    p.drawLine(QPointF(72, 72), QPointF(64, 66))
    p.setPen(QPen(QColor(52, 54, 60), 2.4))
    p.drawLine(QPointF(88, 58), QPointF(84, 72))
    p.drawLine(QPointF(140, 58), QPointF(144, 72))

    # Kuyruk yazısı
    p.setPen(QPen(QColor(255, 255, 255, 230), 1))
    f = p.font()
    f.setPixelSize(8)
    f.setBold(True)
    p.setFont(f)
    p.drawText(QRectF(26, 27, 46, 10), Qt.AlignCenter, "ZeyX")
    p.end()
    _HELI["s"] = pm
    return pm


class Heli:
    def __init__(self, ov, keys):
        self.ov = ov
        self.keys = list(keys)
        self.x, self.y = -230.0, ov.sh * 0.18
        self.vx = self.vy = 0.0
        self.dir = 1
        self.ph = 0.0
        self.t = 0.0
        self.state = "goto"
        self.cur = self.next_target()
        if self.cur is None:
            self.state = "out"
        self.sx = 0.0
        self.cleaning = False
        self.beam = None
        self.done = False
        self.spr = heli_sprite()
        self.beacon = make_glow(26, (255, 40, 40))

    def next_target(self):
        while self.keys:
            k = self.keys.pop(0)
            s = self.ov.surf_map.get(k)
            if s and s.ivs:
                return k
        return None

    def clean(self, s, hx, dt):
        ov = self.ov
        h = ov.piles.get(s.key)
        if not h:
            return
        R = 135.0
        lo = max(0, int((hx - R - s.left) // STEP))
        hi = min(len(h) - 1, int((hx + R - s.left) // STEP))
        if lo > hi:
            return
        rem = 0.0
        for i in range(lo, hi + 1):
            dx = abs(s.left + i * STEP - hx) / R
            if dx >= 1 or h[i] <= 0.05:
                continue
            d = h[i] * (1 - math.exp(-14.0 * (1 - dx * dx) * dt))
            h[i] -= d
            rem += d * STEP
        if rem > 0.3:
            ov.pdirty.add(s.key)
            for _ in range(min(9, int(rem / 3) + 1)):
                x = hx + random.uniform(-R, R)
                side = 1 if x >= hx else -1
                ov.powder(x, s.top - random.uniform(1, 10), side * random.uniform(120, 400),
                          random.uniform(-220, -30), random.uniform(2.2, 5.5), random.uniform(0.7, 1.5), 0.85)

    def update(self, dt):
        ov = self.ov
        self.t += dt
        self.ph += dt * 42
        self.cleaning = False
        tx, ty = self.x, self.y
        if self.state == "out":
            tx, ty = ov.sw + 320, ov.sh * 0.1
        else:
            s = ov.surf_map.get(self.cur) if self.cur else None
            if s is None or not s.ivs:
                self.cur = self.next_target()
                self.state = "goto" if self.cur else "out"
                s = None
            if s is not None:
                lo, hi = min(a for a, b in s.ivs), max(b for a, b in s.ivs)
                hy = max(45.0, s.top - s.maxh - 74 + math.sin(self.t * 1.7) * 3)
                if self.state == "goto":
                    tx, ty = lo + 10, hy
                    if abs(self.x - tx) < 16 and abs(self.y - ty) < 16:
                        self.state, self.sx = "sweep", tx
                else:
                    self.sx += 280 * dt
                    tx, ty = self.sx, hy
                    self.clean(s, self.x, dt)
                    self.cleaning = True
                    self.beam = (self.x, s.top - 4)
                    if self.sx > hi + 40:
                        self.cur = self.next_target()
                        self.state = "goto" if self.cur else "out"
        self.vx += (max(-1, min(1, (tx - self.x) / 150.0)) * 460 - self.vx) * min(1.0, 2.0 * dt)
        self.vy += (max(-1, min(1, (ty - self.y) / 90.0)) * 290 - self.vy) * min(1.0, 2.2 * dt)
        self.x += self.vx * dt
        self.y += self.vy * dt
        if abs(self.vx) > 25:
            self.dir = 1 if self.vx > 0 else -1
        if self.state == "out" and self.x > ov.sw + 260:
            self.done = True

    def draw(self, p):
        if self.cleaning and self.beam:
            bx, by = self.beam
            ax, ay = self.x + 18 * self.dir, self.y + 56
            p.setCompositionMode(QPainter.CompositionMode_Plus)
            g = QLinearGradient(ax, ay, ax, by)
            g.setColorAt(0, QColor(255, 250, 220, 90))
            g.setColorAt(1, QColor(255, 250, 220, 10))
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(g))
            p.drawPolygon(QPolygonF([QPointF(ax - 3, ay), QPointF(ax + 3, ay), QPointF(bx + 60, by), QPointF(bx - 60, by)]))
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        p.save()
        p.translate(self.x, self.y)
        if self.dir < 0:
            p.scale(-1, 1)
        p.rotate(max(-10.0, min(10.0, abs(self.vx) * 0.03)))
        # Gövdeyi rotor miline göre hizala (mil x=117 -> merkez 0)
        p.drawPixmap(-117, -6, self.spr)
        # Ana rotor
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(215, 224, 238, 34))
        p.drawEllipse(QPointF(0, 0), 100, 6.5)
        for k in (0, 1):
            a = self.ph + k * math.pi
            p.setPen(QPen(QColor(28, 28, 32, 210), 2.6))
            p.drawLine(QPointF(0, 0), QPointF(math.cos(a) * 96, math.sin(a) * 6))
        # Kuyruk rotoru (sol tarafta x = -104)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(215, 224, 238, 46))
        p.drawEllipse(QPointF(-104, 16), 11, 11)
        a = self.ph * 1.7
        p.setPen(QPen(QColor(28, 28, 32, 200), 2))
        p.drawLine(QPointF(-104 + math.cos(a) * 11, 16 + math.sin(a) * 11),
                   QPointF(-104 - math.cos(a) * 11, 16 - math.sin(a) * 11))
        # Kuyruk ikaz ışığı
        p.setCompositionMode(QPainter.CompositionMode_Plus)
        blink = math.sin(self.t * 6) > 0.3
        p.setOpacity(1.0 if blink else 0.25)
        p.drawPixmap(int(-110 - 13), int(6 - 13), self.beacon)
        p.setOpacity(1.0)
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        p.restore()


# =============================== NOEL BABA + KIZAK ===============================
def reindeer(p, ph, rudolph, t):
    leg = QPen(QColor(96, 58, 32), 6)
    leg.setCapStyle(Qt.RoundCap)
    for hx, off, front in ((-24, 0.0, False), (-12, 0.5, False), (18, 0.25, True), (28, 0.75, True)):
        a = math.sin(ph + off * 6.283)
        th = (1 if front else -1) * math.radians(50 + 32 * a)
        th2 = th + (1 if front else -1) * math.radians(36)
        kx, ky = hx + math.sin(th) * 18, 10 + math.cos(th) * 18
        fx, fy = kx + math.sin(th2) * 17, ky + math.cos(th2) * 17
        p.setPen(leg)
        p.drawLine(QPointF(hx, 10), QPointF(kx, ky))
        leg.setWidthF(4.2)
        p.setPen(leg)
        p.drawLine(QPointF(kx, ky), QPointF(fx, fy))
        leg.setWidthF(6)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(30, 22, 18))
        p.drawEllipse(QPointF(fx, fy), 3.4, 2.4)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(240, 225, 200))                         # kuyruk
    p.drawEllipse(QPointF(-38, -9), 6, 5)
    g = QLinearGradient(0, -16, 0, 18)                         # gövde
    g.setColorAt(0, QColor(160, 104, 60))
    g.setColorAt(1, QColor(104, 62, 34))
    p.setBrush(QBrush(g))
    p.drawEllipse(QRectF(-37, -17, 76, 36))
    p.setBrush(QColor(232, 208, 172, 190))                     # karın + göğüs
    p.drawEllipse(QRectF(-28, 2, 58, 15))
    p.drawEllipse(QRectF(24, -10, 17, 22))
    neck = QPolygonF([QPointF(26, -10), QPointF(46, -36), QPointF(56, -30), QPointF(38, 8)])
    p.setBrush(lin(0, -36, 0, 8, (0, QColor(150, 96, 56)), (1, QColor(112, 68, 38))))
    p.drawPolygon(neck)
    p.save()                                                   # kafa
    p.translate(57, -34)
    p.rotate(18)
    p.setBrush(lin(0, -9, 0, 9, (0, QColor(158, 102, 58)), (1, QColor(110, 66, 36))))
    p.drawEllipse(QRectF(-13, -8, 26, 16))
    p.setBrush(QColor(236, 214, 182))
    p.drawEllipse(QRectF(6, -3, 14, 10))
    p.setBrush(QColor(110, 66, 38))
    p.save()
    p.translate(-7, -8)
    p.rotate(-50)
    p.drawEllipse(QRectF(-3, -9, 7, 11))
    p.restore()
    p.setBrush(QColor(255, 255, 255))
    p.drawEllipse(QRectF(1, -5, 5, 5))
    p.setBrush(QColor(20, 14, 12))
    p.drawEllipse(QRectF(2.5, -4.2, 2.8, 3.4))
    p.setBrush(QColor(255, 40, 40) if rudolph else QColor(40, 26, 22))
    p.drawEllipse(QPointF(19.5, 1.5), 3.4, 3.1)
    p.restore()
    ant = QPen(QColor(214, 188, 146), 2.6)                    # boynuzlar
    ant.setCapStyle(Qt.RoundCap)
    for dx, sc in ((0, 1.0), (5, 0.8)):
        p.setPen(ant)
        path = QPainterPath(QPointF(52 + dx, -43))
        path.quadTo(QPointF(44 + dx, -62 * sc), QPointF(34 + dx, -74 * sc))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        for tx, ty, ex, ey in ((47, -52, 53, -64), (42, -60, 36, -70), (38, -68, 45, -78)):
            p.drawLine(QPointF(tx + dx, ty * sc), QPointF(ex + dx, ey * sc))
    p.setPen(QPen(QColor(196, 24, 36), 3.4))                  # koşum + çan
    p.drawLine(QPointF(24, -15), QPointF(27, 15))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(246, 206, 70))
    p.drawEllipse(QPointF(27, 17), 3.4, 3.4)


def draw_sleigh_body(p):
    p.setPen(QPen(QColor(236, 196, 84), 3.6))                  # kızak ayakları
    p.setBrush(Qt.NoBrush)
    run = QPainterPath(QPointF(-92, 46))
    run.lineTo(52, 46)
    run.quadTo(QPointF(76, 46), QPointF(78, 24))
    p.drawPath(run)
    p.drawLine(QPointF(-60, 46), QPointF(-60, 30))
    p.drawLine(QPointF(20, 46), QPointF(20, 30))
    body = QPainterPath(QPointF(-98, -16))
    body.quadTo(QPointF(-92, 28), QPointF(-70, 32))
    body.lineTo(40, 32)
    body.quadTo(QPointF(68, 30), QPointF(76, 0))
    body.quadTo(QPointF(54, 12), QPointF(40, 8))
    body.lineTo(-70, 8)
    body.quadTo(QPointF(-86, 8), QPointF(-98, -16))
    p.setPen(QPen(QColor(120, 10, 20), 1.4))
    p.setBrush(lin(0, -16, 0, 32, (0, QColor(228, 44, 52)), (1, QColor(138, 14, 26))))
    p.drawPath(body)
    p.setPen(QPen(QColor(244, 204, 86), 2.2))
    p.setBrush(Qt.NoBrush)
    p.drawPath(body.translated(0, 0.5))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(110, 70, 36))                            # hediye çuvalı + hediyeler
    p.drawEllipse(QRectF(-94, -34, 34, 44))
    p.setBrush(QColor(86, 52, 26))
    p.drawEllipse(QRectF(-84, -38, 16, 9))
    for x, y, w, h, c in ((-86, -48, 14, 12, QColor(40, 100, 220)), (-70, -44, 12, 10, QColor(40, 170, 90)),
                          (-78, -58, 10, 10, QColor(240, 200, 60))):
        p.setBrush(c)
        p.drawRect(QRectF(x, y, w, h))
        p.setBrush(QColor(255, 255, 255, 220))
        p.drawRect(QRectF(x + w / 2 - 1, y, 2, h))
    p.setBrush(lin(0, -30, 0, 8, (0, QColor(232, 40, 48)), (1, QColor(140, 14, 26))))   # Noel Baba
    p.drawRoundedRect(QRectF(-54, -30, 30, 38), 9, 9)
    p.setBrush(QColor(24, 24, 26))
    p.drawRect(QRectF(-54, -8, 30, 5))
    p.setBrush(QColor(246, 206, 70))
    p.drawRect(QRectF(-43, -9, 8, 7))
    arm = QPen(QColor(210, 30, 40), 8)
    arm.setCapStyle(Qt.RoundCap)
    p.setPen(arm)
    p.drawLine(QPointF(-30, -22), QPointF(-6, -12))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(24, 24, 26))
    p.drawEllipse(QPointF(-4, -11), 4.5, 4.5)
    p.setBrush(QColor(242, 204, 174))
    p.drawEllipse(QPointF(-37, -41), 10, 10)
    p.setBrush(QColor(255, 255, 255))                          # sakal
    p.drawEllipse(QRectF(-36, -38, 17, 18))
    p.drawEllipse(QRectF(-34, -44, 14, 7))
    p.setBrush(QColor(236, 150, 140))
    p.drawEllipse(QPointF(-28, -40), 2.4, 2.1)
    p.setBrush(QColor(20, 20, 24))
    p.drawEllipse(QPointF(-31, -45), 1.3, 1.3)
    hat = QPainterPath(QPointF(-48, -46))
    hat.quadTo(QPointF(-40, -70), QPointF(-60, -58))
    hat.quadTo(QPointF(-30, -62), QPointF(-26, -46))
    hat.closeSubpath()
    p.setBrush(QColor(214, 34, 44))
    p.drawPath(hat)
    p.setBrush(QColor(255, 255, 255))
    p.drawEllipse(QRectF(-50, -52, 26, 8))
    p.drawEllipse(QPointF(-60, -58), 5.5, 5.5)


class Sleigh:
    N = 4
    GAP = 112

    def __init__(self, ov):
        self.ov = ov
        self.x = -90.0
        self.v = 300.0
        self.t = 0.0
        self.base = ov.sh * random.uniform(0.09, 0.2)
        self.trail = []
        self.done = False
        self.dust = make_glow(18, (255, 226, 130))
        self.nose = make_glow(46, (255, 40, 40))

    def pose(self, i):
        x = self.x - i * self.GAP
        ph = self.t * 1.6 - i * 0.55
        return x, self.base + 15 * math.sin(ph), math.degrees(math.atan2(15 * 1.6 * math.cos(ph), self.v))

    def update(self, dt):
        self.t += dt
        self.x += self.v * dt
        sx, sy, _ = self.pose(self.N + 0.75)
        for _ in range(3):
            self.trail.append([sx - 90 + random.uniform(-6, 6), sy + random.uniform(-10, 40),
                               random.uniform(-40, -5), random.uniform(-20, 40), 0.0, random.uniform(0.8, 1.8),
                               random.uniform(0.5, 1.3)])
        for d in self.trail:
            d[0] += d[2] * dt
            d[1] += d[3] * dt
            d[3] += 40 * dt
            d[4] += dt
        self.trail = [d for d in self.trail if d[4] < d[5]]
        if self.x - (self.N + 1) * self.GAP - 160 > self.ov.sw:
            self.done = True

    def draw(self, p):
        p.setCompositionMode(QPainter.CompositionMode_Plus)    # sihirli toz izi
        for x, y, vx, vy, age, life, sz in self.trail:
            p.setOpacity(max(0.0, 1 - age / life))
            s = 14 * sz
            p.drawPixmap(QRectF(x - s / 2, y - s / 2, s, s), self.dust, QRectF(self.dust.rect()))
        p.setOpacity(1.0)
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        collars = []
        for i in range(self.N + 1):                            # geyikler (arkadan öne)
            j = self.N - i
            x, y, ang = self.pose(j)
            p.save()
            p.translate(x, y)
            p.rotate(ang * 0.5)
            reindeer(p, self.t * 9 - j * 0.9, j == 0, self.t)
            p.restore()
            collars.append((x + 28, y + 4))
        sx, sy, ang = self.pose(self.N + 0.75)
        rein = QPen(QColor(190, 30, 40), 1.6)                  # dizginler
        p.setPen(rein)
        p.setBrush(Qt.NoBrush)
        pts = collars[::-1]
        for k in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[k], pts[k + 1]
            path = QPainterPath(QPointF(x0, y0))
            path.quadTo(QPointF((x0 + x1) / 2, (y0 + y1) / 2 + 12), QPointF(x1, y1))
            p.drawPath(path)
        lx, ly = pts[-1]
        path = QPainterPath(QPointF(lx, ly))
        path.quadTo(QPointF((lx + sx) / 2, (ly + sy) / 2 + 20), QPointF(sx - 4, sy - 11))
        p.drawPath(path)
        p.save()
        p.translate(sx, sy)
        p.rotate(ang * 0.5)
        draw_sleigh_body(p)
        p.restore()
        x0, y0, a0 = self.pose(0)                              # Rudolph'un parlayan burnu
        p.setCompositionMode(QPainter.CompositionMode_Plus)
        p.setOpacity(0.75 + 0.25 * math.sin(self.t * 7))
        c, s = math.cos(math.radians(a0 * 0.5)), math.sin(math.radians(a0 * 0.5))
        nx, ny = 57 + 19.5 * 0.95 - 3, -34 + 8
        p.drawPixmap(int(x0 + nx * c - ny * s - 23), int(y0 + nx * s + ny * c - 23), self.nose)
        p.setOpacity(1.0)
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)