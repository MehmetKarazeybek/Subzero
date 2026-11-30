# -*- coding: utf-8 -*-
"""Yılbaşı temalı, sekmeli ayarlar penceresi. Altta logo.png + 'ZeyX tarafından geliştirilmiştir'."""
from ky_common import *
from PyQt5.QtCore import QTimer
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSlider, QCheckBox,
                             QPushButton, QStackedWidget, QFrame)

STYLE = """
QLabel{color:#f4ecd8;font-size:12px;background:transparent;}
QLabel#sec{color:#ffd75e;font-size:11px;font-weight:bold;letter-spacing:1px;}
QLabel#pill{color:#2a1a00;background:#ffd75e;border-radius:8px;padding:1px 8px;font-size:11px;font-weight:bold;}
QLabel#credit{color:#ffe9a8;font-size:11px;font-style:italic;}
QFrame#card{background:rgba(0,0,0,70);border:1px solid rgba(255,215,94,70);border-radius:14px;}
QSlider::groove:horizontal{height:6px;background:rgba(0,0,0,120);border-radius:3px;}
QSlider::sub-page:horizontal{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #ff6b6b,stop:1 #ffd75e);border-radius:3px;}
QSlider::handle:horizontal{background:qradialgradient(cx:0.4,cy:0.35,radius:0.8,fx:0.4,fy:0.35,stop:0 #fff6c8,stop:1 #e6b422);border:2px solid #8a5a00;width:14px;height:14px;margin:-6px 0;border-radius:9px;}
QPushButton#tab{background:rgba(0,0,0,80);color:#e8dcc0;border:1px solid rgba(255,215,94,90);border-radius:12px;padding:8px 4px;font-size:12px;font-weight:bold;}
QPushButton#tab:hover{background:rgba(255,255,255,30);}
QPushButton#tab:checked{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #e8374e,stop:1 #a8152a);color:white;border:1px solid #ffd75e;}
QPushButton#pri{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #e8374e,stop:1 #a8152a);color:white;border:1px solid #ffd75e;border-radius:10px;padding:8px;font-weight:bold;font-size:12px;}
QPushButton#pri:hover{background:#f0475d;}
QPushButton#sec{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #2e8a55,stop:1 #1b5a37);color:white;border:1px solid rgba(255,215,94,160);border-radius:10px;padding:8px;font-weight:bold;font-size:12px;}
QPushButton#sec:hover{background:#38a064;}
QPushButton#dng{background:rgba(120,10,25,200);color:#ffd9d9;border:1px solid rgba(255,120,120,200);border-radius:10px;padding:8px;font-weight:bold;font-size:12px;}
QPushButton#dng:hover{background:#b01830;}
QPushButton#x{background:rgba(0,0,0,110);color:#ffd75e;border:1px solid rgba(255,215,94,150);border-radius:13px;font-size:12px;}
QPushButton#x:hover{background:#c8192b;color:white;}
"""


class Switch(QCheckBox):
    """iOS tarzı açma/kapama anahtarı."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(48, 26)
        self.setCursor(Qt.PointingHandCursor)

    def hitButton(self, pos):
        return True

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on = self.isChecked()
        g = QLinearGradient(0, 0, 48, 0)
        if on:
            g.setColorAt(0, QColor(214, 40, 58))
            g.setColorAt(1, QColor(255, 130, 70))
        else:
            g.setColorAt(0, QColor(18, 44, 32))
            g.setColorAt(1, QColor(30, 62, 46))
        p.setBrush(QBrush(g))
        p.setPen(QPen(QColor(255, 215, 94, 220 if on else 100), 1.4))
        p.drawRoundedRect(QRectF(1.5, 3, 45, 20), 10, 10)
        x = 27 if on else 3
        kg = QRadialGradient(x + 8, 10, 12)
        kg.setColorAt(0, QColor(255, 255, 255))
        kg.setColorAt(1, QColor(225, 215, 190))
        p.setBrush(QBrush(kg))
        p.setPen(QPen(QColor(0, 0, 0, 90), 1))
        p.drawEllipse(QPointF(x + 9, 13), 9, 9)
        p.end()


class Panel(QWidget):
    W, H = 430, 740

    def __init__(self, ov):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.ov = ov
        self.cfg = ov.cfg
        self.sliders, self.checks = {}, {}
        self.drag = None
        self.tick = 0
        self.setFixedSize(self.W, self.H)
        self.setStyleSheet(STYLE)
        rnd = random.Random(3)
        self.flakes = [(rnd.uniform(20, self.W - 20), rnd.uniform(70, self.H - 20), rnd.uniform(9, 18))
                       for _ in range(16)]

        root = QVBoxLayout(self)
        root.setContentsMargins(26, 66, 26, 18)
        root.setSpacing(10)

        tabs = QHBoxLayout()
        tabs.setSpacing(8)
        self.tabbtn = []
        for i, n in enumerate(("❄  Kar", "🚜  Araçlar", "🎅  Eğlence")):
            b = QPushButton(n)
            b.setObjectName("tab")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _, k=i: self.show_tab(k))
            tabs.addWidget(b)
            self.tabbtn.append(b)
        root.addLayout(tabs)

        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)
        self.stack.addWidget(self.page_snow())
        self.stack.addWidget(self.page_vehicles())
        self.stack.addWidget(self.page_fun())

        row = QHBoxLayout()
        row.setSpacing(8)
        self.button(row, "❄  Karı Temizle", ov.clear_snow, "sec")
        self.button(row, "↺  Sıfırla", self.reset_defaults, "sec")
        root.addLayout(row)
        self.button(root, "⏻  Uygulamayı Kapat", ov.quit_app, "dng")

        # ---- alt bilgi: logo + imza ----
        foot = QHBoxLayout()
        foot.setSpacing(10)
        foot.addStretch(1)
        logo = QLabel()
        logo.setStyleSheet("background:transparent;")
        pm = QPixmap()
        for pth in (os.path.join(HERE, "logo.png"), os.path.join(os.getcwd(), "logo.png")):
            if os.path.exists(pth):
                pm = QPixmap(pth)
                break
        if pm.isNull():                                  # logo.png yoksa küçük bir yıldız çiz
            pm = QPixmap(30, 30)
            pm.fill(Qt.transparent)
            q = QPainter(pm)
            q.setRenderHint(QPainter.Antialiasing)
            pts = []
            for k in range(10):
                a = math.radians(-90 + k * 36)
                rr = 14 if k % 2 == 0 else 6
                pts.append(QPointF(15 + math.cos(a) * rr, 15 + math.sin(a) * rr))
            q.setBrush(QColor(255, 205, 70))
            q.setPen(QPen(QColor(170, 115, 15), 1))
            q.drawPolygon(QPolygonF(pts))
            q.end()
        logo.setPixmap(pm.scaledToHeight(30, Qt.SmoothTransformation))
        foot.addWidget(logo)
        cr = QLabel("ZeyX tarafından geliştirilmiştir")
        cr.setObjectName("credit")
        foot.addWidget(cr)
        foot.addStretch(1)
        root.addLayout(foot)

        x = QPushButton("✕", self)
        x.setObjectName("x")
        x.setGeometry(self.W - 48, 24, 26, 26)
        x.setCursor(Qt.PointingHandCursor)
        x.clicked.connect(self.close_panel)

        self.show_tab(0)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.blink)
        self.timer.start(450)

    # ---------------- sayfalar ----------------
    def page(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(10)
        return w, v

    def page_snow(self):
        w, v = self.page()
        c = self.card(v, "KAR YAĞIŞI")
        self.switch(c, "Kar yağışı", "snow_on", self.ov.on_snow_toggle)
        self.slider(c, "Kar miktarı", 50, MAXF, "amount", 1.0, "{:.0f} tane")
        self.slider(c, "Düşme hızı", 3, 30, "speed", 10.0, "{:.1f}x")
        self.slider(c, "Rüzgâr", 0, 30, "wind", 10.0, "{:.1f}x")
        self.slider(c, "Kar tanesi boyutu", 6, 20, "size", 10.0, "{:.1f}x")
        c = self.card(v, "YIĞILMA")
        self.switch(c, "Kar yığılması", "accumulate")
        self.slider(c, "Yığılma hızı", 3, 40, "accum_rate", 10.0, "{:.1f}x")
        self.switch(c, "Kartopu / kardan adam yapma", "snowballs")
        v.addStretch(1)
        return w

    def page_vehicles(self):
        w, v = self.page()
        c = self.card(v, "OTOMATİK TEMİZLİK")
        self.slider(c, "Kar bu seviyeye gelince temizle", 15, 100, "clean_thr", 1.0, "%{:.0f}")
        self.switch(c, "Kar küreme makinesi (altta)", "plow_on")
        self.switch(c, "Helikopter (pencere üstleri)", "heli_on")
        c = self.card(v, "ŞİMDİ ÇAĞIR")
        r = QHBoxLayout()
        r.setSpacing(8)
        self.button(r, "🚜  Kar Küreme", self.ov.call_plow, "pri")
        self.button(r, "🚁  Helikopter", self.ov.call_heli, "pri")
        c.addLayout(r)
        v.addStretch(1)
        return w

    def page_fun(self):
        w, v = self.page()
        c = self.card(v, "NOEL BABA")
        self.switch(c, "Kızaklı Noel Baba geçişi", "sleigh_on")
        self.slider(c, "Ortalama geçiş aralığı", 20, 300, "sleigh_every", 1.0, "{:.0f} sn")
        self.button(c, "🎅  Şimdi Geçsin", self.ov.call_sleigh, "pri")
        c = self.card(v, "PENGUEN")
        self.switch(c, "Karda gezen penguen", "penguin_on", self.ov.on_penguin_toggle)
        self.switch(c, "Ayak izleri", "footprints")
        self.button(c, "🐧  Pengueni Yeniden Bırak", self.ov.reset_penguin, "sec")
        c = self.card(v, "YILBAŞI AĞACI")
        self.switch(c, "Işıklar", "lights")
        self.switch(c, "Fareyle dallar sallansın", "tree_wiggle")
        v.addStretch(1)
        return w

    # ---------------- yardımcı bileşenler ----------------
    def card(self, lay, title):
        f = QFrame()
        f.setObjectName("card")
        v = QVBoxLayout(f)
        v.setContentsMargins(14, 10, 14, 12)
        v.setSpacing(8)
        t = QLabel(title)
        t.setObjectName("sec")
        v.addWidget(t)
        lay.addWidget(f)
        return v

    def slider(self, lay, text, lo, hi, key, div, fmt):
        box = QVBoxLayout()
        box.setSpacing(4)
        top = QHBoxLayout()
        lab, pill = QLabel(text), QLabel()
        pill.setObjectName("pill")
        top.addWidget(lab)
        top.addStretch(1)
        top.addWidget(pill)
        sl = QSlider(Qt.Horizontal)
        sl.setRange(lo, hi)
        sl.setValue(int(round(self.cfg[key] * div)))

        def upd(v):
            val = v / float(div)
            self.cfg[key] = int(round(val)) if isinstance(DEFAULTS[key], int) else val
            pill.setText(fmt.format(val))

        sl.valueChanged.connect(upd)
        upd(sl.value())
        self.sliders[key] = (sl, div)
        box.addLayout(top)
        box.addWidget(sl)
        lay.addLayout(box)

    def switch(self, lay, text, key, cb=None):
        row = QHBoxLayout()
        row.addWidget(QLabel(text))
        row.addStretch(1)
        sw = Switch()
        sw.setChecked(bool(self.cfg[key]))

        def f(state):
            self.cfg[key] = bool(state)
            if cb:
                cb(bool(state))

        sw.stateChanged.connect(f)
        self.checks[key] = sw
        row.addWidget(sw)
        lay.addLayout(row)

    def button(self, lay, text, fn, kind):
        b = QPushButton(text)
        b.setObjectName(kind)
        b.setCursor(Qt.PointingHandCursor)
        b.clicked.connect(fn)
        lay.addWidget(b)

    def show_tab(self, k):
        self.stack.setCurrentIndex(k)
        for i, b in enumerate(self.tabbtn):
            b.setChecked(i == k)

    def blink(self):
        self.tick += 1
        if self.isVisible():
            self.update()

    def close_panel(self):
        self.hide()
        save_cfg(self.cfg)

    def reset_defaults(self):
        for key, (sl, div) in self.sliders.items():
            sl.setValue(int(round(DEFAULTS[key] * div)))
        for key, c in self.checks.items():
            c.setChecked(bool(DEFAULTS[key]))
        for k, v in DEFAULTS.items():
            self.cfg[k] = v
        save_cfg(self.cfg)

    # ---------------- çizim ----------------
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        W, H = self.W, self.H
        for k in range(6):                                           # yumuşak gölge
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 16))
            p.drawRoundedRect(QRectF(8 - k, 14 - k + 4, W - 16 + 2 * k, H - 22 + 2 * k), 22 + k, 22 + k)
        r = QRectF(8, 14, W - 16, H - 22)
        g = QLinearGradient(0, 0, 0, H)
        g.setColorAt(0, QColor(20, 92, 56))
        g.setColorAt(0.5, QColor(12, 64, 40))
        g.setColorAt(1, QColor(6, 34, 22))
        p.setBrush(QBrush(g))
        p.setPen(QPen(QColor(200, 25, 43), 4))
        p.drawRoundedRect(r, 22, 22)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(255, 215, 94, 170), 1.2))
        p.drawRoundedRect(r.adjusted(7, 7, -7, -7), 16, 16)
        p.setPen(QColor(255, 255, 255, 26))                          # silik kar taneleri
        f = QFont()
        for x, y, s in self.flakes:
            f.setPixelSize(int(s))
            p.setFont(f)
            p.drawText(QRectF(x - 12, y - 12, 24, 24), Qt.AlignCenter, "❄")
        # kar örtüsü (üst kenar)
        rnd = random.Random(11)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 245))
        x = 26.0
        while x < W - 26:
            rr = rnd.uniform(4, 8)
            p.drawEllipse(QPointF(x, 15 + rnd.uniform(-1, 2)), rr, rr * 0.8)
            x += rr * 1.3
        # ışık zinciri
        n = (W - 70) // 30
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(10, 10, 10), 1.6))
        for i in range(n):
            x0 = 35 + i * 30
            path = QPainterPath(QPointF(x0, 24))
            path.quadTo(QPointF(x0 + 15, 38), QPointF(x0 + 30, 24))
            p.drawPath(path)
        for i in range(n + 1):
            x = 35 + i * 30
            col = LIGHT_COLORS[i % len(LIGHT_COLORS)]
            on = (i + self.tick) % 3 != 0
            gl = make_glow(28, col, 1.0 if on else 0.35)
            p.drawPixmap(int(x - 14), 12, gl)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(col[0], col[1], col[2], 255 if on else 120))
            p.drawEllipse(QPointF(x, 26), 3.6, 5.0)
        # başlık
        tf = QFont("Segoe UI", 15)
        tf.setBold(True)
        p.setFont(tf)
        p.setPen(QColor(0, 0, 0, 120))
        p.drawText(QRectF(1, 41, W, 28), Qt.AlignCenter, "🎄  KIŞ AYARLARI  🎄")
        p.setPen(QColor(255, 215, 94))
        p.drawText(QRectF(0, 40, W, 28), Qt.AlignCenter, "🎄  KIŞ AYARLARI  🎄")
        p.end()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and e.pos().y() < 66:
            self.drag = e.globalPos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self.drag is not None:
            self.move(e.globalPos() - self.drag)

    def mouseReleaseEvent(self, e):
        self.drag = None
