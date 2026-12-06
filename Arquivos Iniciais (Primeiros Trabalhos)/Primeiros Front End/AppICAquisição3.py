import sys
import os
import csv
import tempfile
import numpy as np
import pyqtgraph as pg
import matplotlib as mpl
from cycler import cycler
from scipy.signal import welch, csd, lfilter, windows, find_peaks
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QPropertyAnimation, QEasingCurve, QPointF
from PyQt6.QtGui import QColor, QPalette, QPixmap, QPainter, QPolygonF
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QFormLayout,
                             QLabel, QPushButton, QComboBox, QCheckBox, QSpinBox, QDoubleSpinBox,
                             QListWidget, QListWidgetItem, QAbstractItemView, QScrollArea, QFileDialog,
                             QMessageBox, QFrame, QStackedWidget, QToolBox, QTabWidget, QProgressBar,
                             QTextEdit, QButtonGroup, QGraphicsDropShadowEffect, QGraphicsOpacityEffect)
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT

try:
    import nidaqmx
    from nidaqmx.constants import AcquisitionType
    HAS_DAQ = True
except ImportError:
    HAS_DAQ = False

try:
    import sounddevice as sd
    HAS_SD = True
except Exception:
    sd = None
    HAS_SD = False

BG, PANEL, CARD, CARD2 = '#0b0f14', '#0f151d', '#141b25', '#1a2330'
BORDER, BORDER2, TEXT, MUTED = '#243041', '#3a4a5f', '#dbe3ec', '#8493a5'
ACC, ACC2, OK, WARN, BAD = '#3ea6ff', '#7c5cff', '#2ecc8f', '#ffb020', '#ff5d6c'
C1, C2, C3, C4 = ACC, '#ff6b81', OK, WARN
P0 = 20e-6
DRAWER_W = 360

pg.setConfigOptions(background=CARD, foreground=MUTED, antialias=False)
mpl.rcParams.update({
    'figure.facecolor': CARD, 'axes.facecolor': '#111823', 'axes.edgecolor': BORDER2,
    'axes.labelcolor': MUTED, 'axes.titlecolor': TEXT, 'axes.titlesize': 10, 'axes.titleweight': 'bold',
    'axes.labelsize': 9, 'xtick.color': MUTED, 'ytick.color': MUTED, 'xtick.labelsize': 8,
    'ytick.labelsize': 8, 'text.color': TEXT, 'grid.color': '#2a3a4e', 'legend.facecolor': CARD,
    'legend.edgecolor': BORDER, 'legend.labelcolor': TEXT, 'savefig.facecolor': CARD,
    'axes.spines.top': False, 'axes.spines.right': False,
    'axes.prop_cycle': cycler(color=[C1, C2, C3, C4, ACC2]),
})

QSS = """
- { font-family: 'Segoe UI','Inter','Helvetica Neue',Arial,sans-serif; font-size: 13px; color: @TEXT@; }
QWidget { background: transparent; }
QMainWindow, QWidget#root { background: @BG@; }
QFrame#header { background: @PANEL@; border-bottom: 1px solid @BORDER@; }
QFrame#drawer { background: @PANEL@; border-right: 1px solid @BORDER@; }
QFrame#card { background: @CARD@; border: 1px solid @BORDER@; border-radius: 16px; }
QLabel#logo { font-size: 17px; font-weight: 800; letter-spacing: 1px; }
QLabel#sub { color: @MUTED@; font-size: 11px; }
QLabel#h2 { color: @MUTED@; font-size: 11px; font-weight: 700; letter-spacing: 1.5px; }
QLabel#hint { color: @MUTED@; font-size: 11px; }
QLabel#empty { color: @MUTED@; font-size: 15px; }
QLabel#chip { background: @CARD2@; border: 1px solid @BORDER@; border-radius: 12px; padding: 4px 12px; font-size: 12px; font-weight: 600; }
QLabel#level { background: #0e141b; border: 1px solid @BORDER@; border-radius: 10px; padding: 6px 10px; font-weight: 600; }
QPushButton { background: @CARD2@; border: 1px solid @BORDER@; border-radius: 10px; padding: 8px 14px; font-weight: 600; }
QPushButton:hover { background: #223044; border-color: @ACC@; }
QPushButton:pressed { background: #121b27; }
QPushButton:disabled { color: #566273; background: #10161e; border-color: #1a2330; }
QPushButton:checked { background: #1d2d42; border-color: @ACC@; color: @ACC@; }
QPushButton#primary { border: none; color: white; background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 @ACC@, stop:1 @ACC2@); }
QPushButton#primary:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #62b8ff, stop:1 #9378ff); }
QPushButton#primary:disabled { background: #1a2330; color: #566273; }
QPushButton#recD { border: none; color: white; background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #ff6b81, stop:1 #e0405a); }
QPushButton#recD:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #ff8396, stop:1 #ee5a72); }
QPushButton#recD:disabled { background: #1a2330; color: #566273; }
QPushButton#recS { border: none; color: white; background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #ffb020, stop:1 #f2760f); }
QPushButton#recS:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #ffc24d, stop:1 #ff8a2b); }
QPushButton#recS:disabled { background: #1a2330; color: #566273; }
QPushButton#nav { background: transparent; border: 1px solid transparent; border-radius: 16px; padding: 8px 22px; color: @MUTED@; }
QPushButton#nav:hover { color: @TEXT@; border-color: @BORDER@; }
QPushButton#nav:checked { background: #1d2d42; color: @TEXT@; border: 1px solid @ACC@; }
QPushButton#gear:checked { background: #1d2d42; border-color: @ACC@; color: @ACC@; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox { background: #0e141b; border: 1px solid @BORDER@; border-radius: 8px; padding: 6px 10px; min-height: 20px; selection-background-color: @ACC@; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border: 1px solid @ACC@; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox::down-arrow { image: url(@ARROW_DOWN@); width: 12px; height: 12px; }
QComboBox QAbstractItemView { background: @CARD@; border: 1px solid @BORDER@; border-radius: 8px; selection-background-color: #22344a; outline: 0; padding: 4px; }
QAbstractSpinBox::up-button { subcontrol-origin: border; subcontrol-position: top right; width: 22px; border: none; background: transparent; }
QAbstractSpinBox::down-button { subcontrol-origin: border; subcontrol-position: bottom right; width: 22px; border: none; background: transparent; }
QAbstractSpinBox::up-arrow { image: url(@ARROW_UP@); width: 10px; height: 10px; }
QAbstractSpinBox::down-arrow { image: url(@ARROW_DOWN@); width: 10px; height: 10px; }
QCheckBox { spacing: 8px; }
QCheckBox::indicator { width: 18px; height: 18px; border-radius: 5px; border: 1px solid @BORDER2@; background: #0e141b; }
QCheckBox::indicator:checked { background: @ACC@; border-color: @ACC@; image: url(@CHECK@); }
QListWidget { background: #0e141b; border: 1px solid @BORDER@; border-radius: 12px; padding: 6px; outline: 0; }
QListWidget::item { padding: 8px 10px; border-radius: 8px; margin: 2px 0; }
QListWidget::item:hover { background: #16212e; }
QListWidget::item:selected { background: #1d2d42; }
QScrollArea { background: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #2a3a4e; border-radius: 4px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: @ACC@; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: #2a3a4e; border-radius: 4px; min-width: 30px; }
QScrollBar::handle:horizontal:hover { background: @ACC@; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QToolBox::tab { background: @CARD2@; border: 1px solid @BORDER@; border-radius: 10px; padding: 10px 12px; font-weight: 700; }
QToolBox::tab:hover { border-color: @ACC@; }
QToolBox::tab:selected { background: #1d2d42; color: @ACC@; border-color: @ACC@; }
QTabWidget::pane { background: @CARD@; border: 1px solid @BORDER@; border-radius: 16px; top: -1px; }
QTabBar { background: transparent; }
QTabBar::tab { background: transparent; padding: 8px 16px; margin: 6px 2px 4px 2px; border-radius: 9px; color: @MUTED@; font-weight: 600; }
QTabBar::tab:selected { background: #1d2d42; color: @TEXT@; }
QTabBar::tab:hover:!selected { background: #141c27; color: @TEXT@; }
QProgressBar { background: #0e141b; border: 1px solid @BORDER@; border-radius: 8px; max-height: 14px; text-align: center; font-size: 10px; color: @TEXT@; }
QProgressBar::chunk { border-radius: 7px; background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 @ACC@, stop:1 @ACC2@); }
QTextEdit#diag { background: transparent; border: none; }
QToolTip { background: @CARD@; color: @TEXT@; border: 1px solid @BORDER@; border-radius: 6px; padding: 6px; }
QStatusBar { background: transparent; color: @MUTED@; }
QToolButton { background: transparent; border: none; border-radius: 6px; padding: 3px; }
QToolButton:hover { background: #1d2d42; }
QToolButton:checked { background: #2a4a6e; }
"""

def make_icons():
    d = tempfile.mkdtemp(prefix="acoustic_ui_")
    out = {}
    def tri(name, up):
        pm = QPixmap(12, 12)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor(MUTED))
        p.setPen(Qt.PenStyle.NoPen)
        pts = [QPointF(2, 8), QPointF(10, 8), QPointF(6, 3)] if up else [QPointF(2, 4), QPointF(10, 4), QPointF(6, 9)]
        p.drawPolygon(QPolygonF(pts))
        p.end()
        path = os.path.join(d, name)
        pm.save(path)
        out[name] = path.replace("\\", "/")

    tri("up.png", True)
    tri("down.png", False)
    pm = QPixmap(14, 14)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = p.pen()
    pen.setColor(QColor('white'))
    pen.setWidthF(2.2)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.drawPolyline(QPolygonF([QPointF(3, 7.5), QPointF(6, 10.5), QPointF(11, 4)]))
    p.end()
    path = os.path.join(d, "check.png")
    pm.save(path)
    out["check.png"] = path.replace("\\", "/")
    return out


def apply_theme(app):
    app.setStyle("Fusion")
    pal = QPalette()
    R = QPalette.ColorRole
    for role, col in ((R.Window, BG), (R.WindowText, TEXT), (R.Base, '#0e141b'), (R.AlternateBase, CARD),
                      (R.Text, TEXT), (R.Button, CARD2), (R.ButtonText, TEXT), (R.ToolTipBase, CARD),
                      (R.ToolTipText, TEXT), (R.Highlight, ACC), (R.HighlightedText, '#ffffff'),
                      (R.PlaceholderText, MUTED)):
        pal.setColor(role, QColor(col))
    app.setPalette(pal)
    ic = make_icons()
    qss = QSS
    tokens = dict(BG=BG, PANEL=PANEL, CARD=CARD, CARD2=CARD2, BORDER=BORDER, BORDER2=BORDER2, TEXT=TEXT,
                  MUTED=MUTED, ACC=ACC, ACC2=ACC2, ARROW_DOWN=ic["down.png"], ARROW_UP=ic["up.png"],
                  CHECK=ic["check.png"])
    for k, v in tokens.items():
        qss = qss.replace(f"@{k}@", v)
    app.setStyleSheet(qss)


def dsb(v, lo=0.0, hi=1e6, dec=3, step=None, suf=""):
    s = QDoubleSpinBox()
    s.setRange(lo, hi)
    s.setDecimals(dec)
    s.setValue(v)
    if step:
        s.setSingleStep(step)
    if suf:
        s.setSuffix(suf)
    return s


def row(form, txt, w):
    form.addRow(txt, w)
    return w


def btn(txt, fn, name=None, h=None):
    b = QPushButton(txt)
    b.clicked.connect(lambda _=False: fn())
    if name:
        b.setObjectName(name)
    if h:
        b.setMinimumHeight(h)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


def shadow(w, blur=36, dy=8, a=150):
    e = QGraphicsDropShadowEffect(w)
    e.setBlurRadius(blur)
    e.setOffset(0, dy)
    e.setColor(QColor(0, 0, 0, a))
    w.setGraphicsEffect(e)


def card(title=None, shade=False):
    f = QFrame()
    f.setObjectName("card")
    v = QVBoxLayout(f)
    v.setContentsMargins(16, 14, 16, 16)
    v.setSpacing(10)
    if title:
        l = QLabel(title.upper())
        l.setObjectName("h2")
        v.addWidget(l)
    if shade:
        shadow(f)
    return f, v


def form_page(pairs, hint=None):
    w = QWidget()
    f = QFormLayout(w)
    f.setContentsMargins(4, 8, 4, 8)
    f.setVerticalSpacing(8)
    f.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
    for t, x in pairs:
        if t is None:
            f.addRow(x)
        else:
            row(f, t, x)
    if hint:
        l = QLabel(hint)
        l.setObjectName("hint")
        l.setWordWrap(True)
        f.addRow(l)
    return w


class FadeStack(QStackedWidget):
    def fade_to(self, i):
        if i == self.currentIndex():
            return
        self.setCurrentIndex(i)
        w = self.currentWidget()
        eff = QGraphicsOpacityEffect(w)
        w.setGraphicsEffect(eff)
        a = QPropertyAnimation(eff, b"opacity", self)
        a.setDuration(280)
        a.setStartValue(0.0)
        a.setEndValue(1.0)
        a.setEasingCurve(QEasingCurve.Type.OutCubic)
        a.finished.connect(lambda w=w: w.setGraphicsEffect(None))
        self._anim = a
        a.start()


class AcousticProcessor:
    P0 = 20e-6
    I0 = 1e-12
    OCT_IS = [125, 250, 500, 1000, 2000, 4000]
    THIRD = [125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000]
    THIRD_C = [50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000]
    OCT_INT = [63, 125, 250, 500, 1000, 2000, 4000, 8000]

    @staticmethod
    def _db(x, ref):
        return 10 * np.log10(np.abs(x) / ref + 1e-12)

    @staticmethod
    def _band(f, y, centers, frac, op='mean'):
        r = 2 ** (1 / (2 * frac))
        out = []
        for fc in centers:
            m = (f >= fc / r) & (f < fc * r)
            if not m.any():
                out.append(np.nan if op == 'mean' else 0.0)
            else:
                out.append(y[m].mean() if op == 'mean' else y[m].sum())
        return np.array(out)

    @staticmethod
    def _avg(lst, fs, n):
        g11 = g22 = g12 = 0
        for x in lst:
            f, a = welch(x[0], fs, 'hann', n, n // 2)
            _, b = welch(x[1], fs, 'hann', n, n // 2)
            _, c = csd(x[0], x[1], fs, 'hann', n, n // 2)
            g11, g22, g12 = g11 + a, g22 + b, g12 + c
        k = len(lst)
        return f, g11 / k, g22 / k, g12 / k

    def calibrate_channel(self, sig, fs, ref_db=114.0, f_cal=1000.0):
        x = np.asarray(sig, float)
        x = x - x.mean()
        n = len(x)
        w = windows.flattop(n)
        X = np.abs(np.fft.rfft(x * w)) * 2 / (w.sum() + 1e-12)

        def amp(fr):
            k = int(round(fr * n / fs))
            if k + 4 >= len(X):
                return 0.0
            return X[max(k - 3, 0):k + 4].max()

        a1 = amp(f_cal)
        p_ref = self.P0 * 10 ** (ref_db / 20)
        sens = (a1 / np.sqrt(2)) * 1000 / p_ref
        harm = np.sqrt(sum(amp(h * f_cal) ** 2 for h in range(2, 6)))
        return sens, 100 * harm / (a1 + 1e-12)

    def process_in_situ(self, direct_list, swapped_list, p):
        fs, nfft, l, d, c = p['fs'], p['nfft'], p['l'], p['d'], p['c']
        n = min([nfft] + [x.shape[1] for x in direct_list + swapped_list])
        f, d11, d22, d12 = self._avg(direct_list, fs, n)
        _, s11, s22, s12 = self._avg(swapped_list, fs, n)
        Hd = d12 / (d11 + 1e-12)
        Hs = s12 / (s11 + 1e-12)
        H = np.sqrt(np.abs(Hd) / (np.abs(Hs) + 1e-12)) * np.exp(1j * np.angle(Hd * np.conj(Hs)) / 2)
        gd = np.abs(d12) ** 2 / (d11 * d22 + 1e-12)
        gs = np.abs(s12) ** 2 / (s11 * s22 + 1e-12)
        gam = np.clip(np.minimum(gd, gs), 0, 1)
        m = (f > 0) & (f <= 4000)
        f, H, gam = f[m], H[m], gam[m]
        k = 2 * np.pi * f / c
        x1 = l + d
        HI, HR = np.exp(-1j * k * d), np.exp(1j * k * d)
        R = (H - HI) / (HR - H + 1e-12) * np.exp(2j * k * x1)
        z = (1 + R) / (1 - R + 1e-12)
        alpha = np.clip(1 - np.abs(R) ** 2, 0, 1)
        fo, ft = np.array(self.OCT_IS), np.array(self.THIRD)
        ao = self._band(f, alpha, fo, 1)
        at = self._band(f, alpha, ft, 3)
        mpe = mape = None
        ref = p.get('ref_curve')
        if ref is not None and len(ref) > 1:
            r = np.interp(fo, ref[:, 0], ref[:, 1])
            e = (ao - r) / (np.abs(r) + 1e-12) * 100
            mpe, mape = np.nanmean(e), np.nanmean(np.abs(e))
        return dict(f=f, gamma2_crit=gam, z=z, alpha=alpha, f_oct=fo, alpha_oct=ao, f_third=ft,
                    alpha_third=at, mpe=mpe, mape=mape, ref=ref)

    def process_intensity(self, direct_list, swapped_list, p):
        fs = int(p.get('fs', 16384))
        nfft = int(p.get('nfft', 4096))
        d = float(p.get('d', 0.01))
        rho = float(p.get('rho', 1.225))
        l_cube = float(p.get('l_cube', 0.5))
        dr = float(p.get('dr', 0.1))

        direct_data = np.hstack(direct_list)
        swapped_data = np.hstack(swapped_list)

        p1, p2 = direct_data[0], direct_data[1]
        p1s, p2s = swapped_data[0], swapped_data[1]

        f, G11 = csd(p1, p1, fs=fs, window='hann', nperseg=nfft)
        _, G22 = csd(p2, p2, fs=fs, window='hann', nperseg=nfft)
        _, G12 = csd(p1, p2, fs=fs, window='hann', nperseg=nfft)
        _, G11s = csd(p1s, p1s, fs=fs, window='hann', nperseg=nfft)
        _, G22s = csd(p2s, p2s, fs=fs, window='hann', nperseg=nfft)
        _, G12s = csd(p1s, p2s, fs=fs, window='hann', nperseg=nfft)

        G11_corr = (G11 + G11s) / 2.0
        G22_corr = (G22 + G22s) / 2.0
        G12_corr = np.sqrt(G12 * np.conj(G12s))

        coe_1 = np.abs(G12)**2 / (G11 * G22 + 1e-12)
        coe_s = np.abs(G12s)**2 / (G11s * G22s + 1e-12)
        coe_corr = (coe_1 + coe_s) / 2.0
        fase_g12_corr = np.angle(G12_corr, deg=True)

        df = f[1] - f[0]
        w = 2 * np.pi * f
        w[0] = np.finfo(float).eps

        I = np.imag(G12_corr) / (rho * d * w)
        I[f < 15] = 0
        I_bin = I * df

        f_centre = np.array([20, 25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400,
                             500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000,
                             6300, 8000])
        f_min = f_centre / (2**(1/6))
        f_max = f_centre * (2**(1/6))

        I_oct = np.zeros(len(f_centre))
        for i in range(len(f_centre)):
            idx = (f >= f_min[i]) & (f < f_max[i])
            if np.any(idx):
                I_oct[i] = np.sum(I_bin[idx])
            else:
                I_oct[i] = self.I0

        spl = 10 * np.log10(G11_corr / (self.P0**2) + 1e-12)
        I_db = 10 * np.log10(np.abs(I_bin) / self.I0 + 1e-12)

        S = 4 * ((0.5 * l_cube + dr)**2 + 2 * (0.5 * l_cube + dr) * (l_cube + dr))
        Lw = 10 * np.log10(np.abs(I_oct) / self.I0 + 1e-12) + 10 * np.log10(S)
        I_total = np.sum(I_oct)
        Lw_total = 10 * np.log10(np.abs(I_total) / self.I0 + 1e-12) + 10 * np.log10(S)

        return {
            'f': f, 'spl': spl, 'I_db': I_db, 'gamma2': coe_corr, 'phase': fase_g12_corr,
            'f_oct': f_centre, 'Lw': Lw, 'Lw_total': Lw_total, 'S': S
        }

    def process_validation(self, data, p):
        fs = p['fs']
        nfft = p['nfft']
        d = p['d']
        rho = p['rho']
        s1 = p['s1'] * 1000  # converter V para mV se aplicável, no dict do app passamos o fator exato
        s2 = p['s2'] * 1000  # mantido consistência do scaler

        # Escala density Welch
        def welch_cruzado(c1, c2):
            f, g11 = csd(c1, c1, fs=fs, window='hann', nperseg=nfft, scaling='density')
            _, g22 = csd(c2, c2, fs=fs, window='hann', nperseg=nfft, scaling='density')
            _, g12 = csd(c1, c2, fs=fs, window='hann', nperseg=nfft, scaling='density')
            return f, g11.real, g22.real, g12

        # Processar Ref
        f, g_ref_L, _, _ = welch_cruzado(data['ref_L'], data['ref_L'])
        _, g_ref_R, _, _ = welch_cruzado(data['ref_R'], data['ref_R'])

        def process_sonda(c1, c2, c1s, c2s):
            _, g11, g22, g12 = welch_cruzado(c1, c2)
            _, g11s, g22s, g12s = welch_cruzado(c1s, c2s)
            
            g11_corr = (g11 + g11s) / 2.0
            g22_corr = (g22 + g22s) / 2.0
            g12_corr = np.sqrt(g12 * np.conj(g12s))
            g_sonda = (g11_corr + g22_corr) / 2.0
            
            w = 2 * np.pi * f
            w[0] = np.finfo(float).eps
            I = (1.0 / (rho * d * w)) * np.imag(g12_corr)
            I[f < 15] = 0.0
            
            coe = ((np.abs(g12)**2 / (g11*g22 + 1e-12)) + (np.abs(g12s)**2 / (g11s*g22s + 1e-12))) / 2.0
            fase = np.angle(g12_corr, deg=True)
            return g_sonda, I, coe, fase

        G_sonda_CL, I_CL, coe_CL, fase_CL = process_sonda(data['CL_c1'], data['CL_c2'], data['CL_c1s'], data['CL_c2s'])
        G_sonda_CR, I_CR, coe_CR, fase_CR = process_sonda(data['CR_c1'], data['CR_c2'], data['CR_c1s'], data['CR_c2s'])
        
        df = f[1] - f[0]
        fc = np.array(self.THIRD_C)
        L_ref_CL, L_ref_CR = np.zeros(len(fc)), np.zeros(len(fc))
        L_sonda_CL, L_sonda_CR = np.zeros(len(fc)), np.zeros(len(fc))
        L_I_CL, L_I_CR = np.zeros(len(fc)), np.zeros(len(fc))
        
        for i, f_c in enumerate(fc):
            idx = (f >= f_c * 2**(-1/6)) & (f < f_c * 2**(1/6))
            if not np.any(idx): continue
            L_ref_CL[i] = 10 * np.log10(np.sum(g_ref_L[idx] * df) / self.P0**2 + 1e-12)
            L_ref_CR[i] = 10 * np.log10(np.sum(g_ref_R[idx] * df) / self.P0**2 + 1e-12)
            L_sonda_CL[i] = 10 * np.log10(np.sum(G_sonda_CL[idx] * df) / self.P0**2 + 1e-12)
            L_sonda_CR[i] = 10 * np.log10(np.sum(G_sonda_CR[idx] * df) / self.P0**2 + 1e-12)
            L_I_CL[i] = 10 * np.log10(np.abs(np.sum(I_CL[idx] * df)) / self.I0 + 1e-12)
            L_I_CR[i] = 10 * np.log10(np.abs(np.sum(I_CR[idx] * df)) / self.I0 + 1e-12)

        # Globais
        val = (f >= 50) & (f <= 2000)
        globais = {
            'ref_CL': 10 * np.log10(np.sum(g_ref_L[val]*df)/self.P0**2 + 1e-12),
            'ref_CR': 10 * np.log10(np.sum(g_ref_R[val]*df)/self.P0**2 + 1e-12),
            'sonda_CL': 10 * np.log10(np.sum(G_sonda_CL[val]*df)/self.P0**2 + 1e-12),
            'sonda_CR': 10 * np.log10(np.sum(G_sonda_CR[val]*df)/self.P0**2 + 1e-12),
            'I_CL': 10 * np.log10(np.abs(np.sum(I_CL[val]*df))/self.I0 + 1e-12),
            'I_CR': 10 * np.log10(np.abs(np.sum(I_CR[val]*df))/self.I0 + 1e-12),
        }

        return {
            'f': f, 'df': df, 'fc': fc,
            'g_ref_CL': g_ref_L, 'g_ref_CR': g_ref_R,
            'g_sonda_CL': G_sonda_CL, 'g_sonda_CR': G_sonda_CR,
            'I_CL': I_CL, 'I_CR': I_CR,
            'coe_CL': coe_CL, 'coe_CR': coe_CR, 'fase_CL': fase_CL, 'fase_CR': fase_CR,
            'L_ref_CL': L_ref_CL, 'L_ref_CR': L_ref_CR,
            'L_sonda_CL': L_sonda_CL, 'L_sonda_CR': L_sonda_CR,
            'L_I_CL': L_I_CL, 'L_I_CR': L_I_CR,
            'delta_CL': L_sonda_CL - L_I_CL, 'delta_CR': L_sonda_CR - L_I_CR,
            'globais': globais
        }


class DAQWorker(QThread):
    data = pyqtSignal(np.ndarray)
    recorded = pyqtSignal(np.ndarray)
    error = pyqtSignal(str)

    def __init__(self, p):
        super().__init__()
        self.fs = int(p.get('fs', 16384))
        self.chunk_size = int(p.get('chunk', 4096))
        self.use_mock = p.get('mock', False)
        self.device_name = p.get('device', None)
        self.total_samples = p.get('rec_n')
        self.running = False
        self.is_recording = (self.total_samples is not None)
        self.record_buffer = []
        self.samples_recorded = 0

    def _handle_recording(self, chunk):
        if self.is_recording:
            self.record_buffer.append(chunk)
            self.samples_recorded += chunk.shape[1]
            if self.samples_recorded >= self.total_samples:
                self.is_recording = False
                try:
                    full_record = np.hstack(self.record_buffer)[:, :self.total_samples]
                    self.recorded.emit(full_record)
                except Exception as e:
                    self.error.emit(f"Erro ao processar bloco: {str(e)}")
                finally:
                    self.record_buffer = []
                    self.running = False

    def run(self):
        self.running = True
        if self.use_mock:
            t_total = 0
            while self.running:
                t = np.arange(t_total, t_total + self.chunk_size) / self.fs
                sig1 = 0.5 * np.sin(2 * np.pi * 1000 * t) + np.random.normal(0, 0.05, self.chunk_size)
                sig2 = 0.5 * np.sin(2 * np.pi * 1000 * t + 0.1) + np.random.normal(0, 0.05, self.chunk_size)
                chunk = np.vstack((sig1, sig2))
                self.data.emit(chunk)
                self._handle_recording(chunk)
                t_total += self.chunk_size
                self.msleep(int(1000 * self.chunk_size / self.fs))
        else:
            try:
                import sounddevice as sd
                channels = 2
                try:
                    sd.check_input_settings(channels=channels, samplerate=self.fs)
                except Exception:
                    channels = 1

                def audio_callback(indata, frames, time_info, status):
                    data_in = indata.T.copy()
                    if channels == 1:
                        data_in = np.vstack((data_in, data_in))
                    self.data.emit(data_in)
                    self._handle_recording(data_in)

                with sd.InputStream(samplerate=self.fs, channels=channels,
                                    blocksize=self.chunk_size, callback=audio_callback):
                    while self.running:
                        self.msleep(100)
            except Exception as e:
                self.error.emit(f"Erro na captura de áudio: {str(e)}")

    def stop(self):
        self.running = False
        self.wait()


def compute_extras(dl, sl, fs, nfft):
    n = min([nfft] + [x.shape[1] for x in dl + sl])
    f, d11, d22, d12 = AcousticProcessor._avg(dl, fs, n)
    _, s11, s22, s12 = AcousticProcessor._avg(sl, fs, n)
    e = 1e-30
    return dict(f=f, df=f[1] - f[0], d11=d11, d22=d22, d12=d12, s11=s11, s22=s22, s12=s12,
                H1d=d12 / (d11 + e), H2d=d22 / (np.conj(d12) + e),
                H1s=s12 / (s11 + e), H2s=s22 / (np.conj(s12) + e))

def noise_profile(f, G, fs):
    f, G = np.asarray(f), np.asarray(G)
    m = (f >= 100) & (f <= min(4000.0, 0.9 * fs / 2))
    if m.sum() < 8:
        return None
    fm = f[m]
    x, y = np.log2(fm), 10 * np.log10(G[m] + 1e-30)
    keep = np.ones(len(x), bool)
    c = np.polyfit(x, y, 1)
    for _ in range(4):
        nk = (y - np.polyval(c, x)) < 8.0
        if nk.sum() < 8 or (nk == keep).all():
            break
        keep = nk
        c = np.polyfit(x[keep], y[keep], 1)
    r = y - np.polyval(c, x)
    pk, _ = find_peaks(r, height=10, prominence=8)
    pk = sorted(pk, key=lambda i: -r[i])[:3]
    return dict(slope=float(c[0]), tones=[(float(fm[i]), float(r[i])) for i in pk],
                f1=float(fm[0]), f2=float(fm[-1]))

def profile_items(pr):
    s = pr['slope']
    rng = f"{pr['f1']:.0f}–{pr['f2']:.0f} Hz"
    if s > 1.5:
        it = ('warn', f"Espectro ascendente ({s:+.1f} dB/oitava em {rng}): perfil tipo ruído azul ou resposta de microfone deficiente.")
    elif s > -1.0:
        it = ('info', f"Identificado perfil de <b>Ruído Branco</b>: PSD aproximadamente plana ({s:+.1f} dB/oitava em {rng}).")
    elif s > -2.0:
        it = ('info', f"Perfil intermediário entre Ruído Branco e Rosa ({s:+.1f} dB/oitava em {rng}).")
    elif s >= -4.5:
        it = ('ok', f"Identificado perfil de <b>Ruído Rosa</b>: decaimento de ~{abs(s):.1f} dB por oitava em {rng}.")
    elif s >= -7.5:
        it = ('warn', f"Perfil de <b>Ruído Marrom/Browniano</b>: decaimento de ~{abs(s):.1f} dB por oitava em {rng}.")
    else:
        it = ('warn', f"Predomínio extremo de baixas frequências ({s:+.1f} dB/oitava): possível ruído de fundo ou rumble.")
    out = [it]
    t = pr['tones']
    if t:
        if t[0][1] >= 25 and len(t) == 1:
            out.append(('info', f"Sinal dominado por <b>tom puro em {t[0][0]:.0f} Hz</b> (+{t[0][1]:.0f} dB sobre o piso espectral)."))
        else:
            lst = ", ".join(f"{a:.0f} Hz (+{b:.0f} dB)" for a, b in t)
            out.append(('info', f"Componentes tonais acima do piso espectral: {lst}."))
    else:
        out.append(('ok', "Sem componentes tonais proeminentes (>10 dB sobre o piso espectral)."))
    return out

def bands_above(f, g, thr, fmin, fmax):
    sel = (f >= fmin) & (f <= fmax)
    m = (g >= thr) & sel
    idx = np.where(m)[0]
    if len(idx) == 0:
        return [], 0.0
    groups = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)
    segs = sorted([(float(f[g_[0]]), float(f[g_[-1]])) for g_ in groups], key=lambda s: -(s[1] - s[0]))
    return segs, m.sum() / max(1, sel.sum())

def fmt_seg(s):
    return f"{s[0]:.0f}–{s[1]:.0f} Hz" if s[1] - s[0] > 1 else f"{s[0]:.0f} Hz"

def coherence_items(f, g, fmin, fmax, label):
    segs, frac = bands_above(f, g, 0.9, fmin, fmax)
    if frac >= 0.6:
        return [('ok', f"{label} alta (γ² ≥ 0,9) em {100 * frac:.0f}% da faixa {fmin:.0f}–{fmax:.0f} Hz.")]
    if frac >= 0.1:
        lst = ", ".join(fmt_seg(s) for s in segs[:3])
        return [('info', f"{label} alta (γ² ≥ 0,9) em {100 * frac:.0f}% da faixa: {lst}. Fora delas, a estimativa é menos confiável.")]
    if segs:
        return [('warn', f"{label} baixa na maior parte da faixa; apenas {fmt_seg(segs[0])} atinge γ² ≥ 0,9.")]
    return [('bad', f"{label} baixa em toda a faixa (γ² < 0,9): resultados pouco confiáveis. Verifique o posicionamento.")]

def level_items(dl, sl):
    D, S = np.hstack(dl), np.hstack(sl)
    r = lambda a: np.sqrt(np.mean(a ** 2)) + 1e-30
    out = []
    dd = 20 * np.log10(r(D[0]) / r(D[1]))
    if abs(dd) > 1.5:
        out.append(('warn', f"Desbalanço de {dd:+.1f} dB entre Mic 1 e Mic 2 na tomada direta."))
    else:
        out.append(('ok', f"Níveis equilibrados entre os microfones (Δ = {dd:+.1f} dB)."))
    cf = 20 * np.log10(np.max(np.abs(D[0])) / r(D[0]))
    if cf > 15:
        out.append(('warn', f"Fator de crista alto ({cf:.1f} dB): há transientes/impulsos no registro."))
    else:
        out.append(('ok', f"Sinal estacionário (fator de crista {cf:.1f} dB)."))
    return out

def analyze_results(mode, r, fs=16384, dl=None, sl=None, ex=None, p=None):
    it = []
    if mode == 'C':
        # Analise de Modos C
        g = r['globais']
        it.append(('info', f"Integração Global (50-2000 Hz): Mic Ref (CL) = {g['ref_CL']:.2f} dB, Mic Ref (CR) = {g['ref_CR']:.2f} dB."))
        it.append(('info', f"Sonda Média: CL = {g['sonda_CL']:.2f} dB, CR = {g['sonda_CR']:.2f} dB."))
        it.append(('info', f"Intensidade Ativa: CL = {g['I_CL']:.2f} dB, CR = {g['I_CR']:.2f} dB."))
        delta_m = np.nanmean(r['delta_CR'])
        if delta_m > 7:
            it.append(('warn', f"Reatividade Alta: ΔpI médio no campo reverberante = {delta_m:.1f} dB (excede limite ISO de 7 dB)."))
        else:
            it.append(('ok', f"Reatividade aceitável no campo reverberante: ΔpI médio = {delta_m:.1f} dB."))
        return it

    pr = noise_profile(ex['f'], 0.5 * (ex['d11'] + ex['d22']), fs)
    if pr:
        it += profile_items(pr)
    f = r['f']
    if mode == 'A':
        it += coherence_items(f, r['gamma2_crit'], 100, 4000, "Coerência")
    else:
        it += coherence_items(f, r['gamma2'], 20, min(8000.0, fs / 2), "Coerência")
    it += level_items(dl, sl)
    return it

def live_items(x, fs):
    rms = float(np.sqrt(np.mean(x ** 2)))
    if rms < 1e-6:
        return [('warn', "Sem sinal detectável no Mic 1.")]
    out = [('info', f"Nível global Mic 1: {20 * np.log10(rms / P0):.1f} dB SPL.")]
    f, G = welch(x, fs, nperseg=1024)
    pr = noise_profile(f, G, fs)
    if pr:
        out += profile_items(pr)
    cf = 20 * np.log10(np.max(np.abs(x)) / rms)
    out.append(('warn' if cf > 15 else 'ok', f"Fator de crista {cf:.1f} dB."))
    return out

def diag_html(items):
    if not items:
        return f"<p style='color:{MUTED}'>Aguardando dados…</p>"
    col = {'ok': OK, 'info': ACC, 'warn': WARN, 'bad': BAD}
    return "".join(f"<p style='margin:0 0 10px 0; line-height:140%'><span style='color:{col[l]}'>●</span>&nbsp; {t}</p>"
                   for l, t in items)


# ----------------------------------------------------------------------------
# Gráficos Modo C (Validação)
# ----------------------------------------------------------------------------
def pc_ref_spec(ax, c):
    r = c['res']
    ax.plot(r['f'], 10*np.log10(r['g_ref_CL']/P0**2 + 1e-12), color=C1, lw=1.2, label='Campo Livre (Outdoor)')
    ax.plot(r['f'], 10*np.log10(r['g_ref_CR']/P0**2 + 1e-12), color=C2, lw=1.2, label='Reverberante (Indoor)')
    ax.set(xlim=(0, 8100), xlabel='Frequência (Hz)', ylabel='NPS (dB)', title='Microfone de Referência')

def pc_sonda_spec(ax, c):
    r = c['res']
    ax.plot(r['f'], 10*np.log10(r['g_sonda_CL']/P0**2 + 1e-12), color=C1, lw=1.2, label='Campo Livre')
    ax.plot(r['f'], 10*np.log10(r['g_sonda_CR']/P0**2 + 1e-12), color=C2, lw=1.2, label='Reverberante')
    ax.set(xlim=(0, 8100), xlabel='Frequência (Hz)', ylabel='NPS (dB)', title='Pressão Sonora (Sonda Corrigida)')

def pc_int_spec(ax, c):
    r = c['res']
    ax.plot(r['f'], 10*np.log10(np.abs(r['I_CL']*r['df'])/1e-12 + 1e-12), color=C1, lw=1.2, label='Campo Livre')
    ax.plot(r['f'], 10*np.log10(np.abs(r['I_CR']*r['df'])/1e-12 + 1e-12), color=C2, lw=1.2, label='Reverberante')
    ax.set(xlim=(0, 8000), xlabel='Frequência (Hz)', ylabel='LI (dB)', title='Intensidade Sonora Ativa')

def pc_coh(ax, c):
    r = c['res']
    ax.plot(r['f'], r['coe_CL'], color=C1, lw=1.2, label='Campo Livre')
    ax.plot(r['f'], r['coe_CR'], color=C2, lw=1.2, label='Reverberante')
    ax.set(xlim=(0, 8100), ylim=(0, 1.05), xlabel='Frequência (Hz)', ylabel='Coerência', title='Coerência da Sonda')

def pc_fase(ax, c):
    r = c['res']
    ax.plot(r['f'], r['fase_CL'], color=C1, lw=1.2, label='Campo Livre')
    ax.plot(r['f'], r['fase_CR'], color=C2, lw=1.2, label='Reverberante')
    ax.set(xlim=(0, 8100), xlabel='Frequência (Hz)', ylabel='Fase (Graus)', title='Fase CSD Corrigida')

def pc_oct_ref(ax, c):
    r = c['res']
    ax.semilogx(r['fc'], r['L_ref_CL'], 'o-', color=C1, lw=1.2, label='Campo Livre')
    ax.semilogx(r['fc'], r['L_ref_CR'], 'o-', color=C2, lw=1.2, label='Reverberante')
    ax.set_xticks(r['fc'])
    ax.set_xticklabels([str(int(v)) for v in r['fc']], rotation=45, fontsize=8)
    ax.set(xlim=(40, 6000), xlabel='Frequência (Hz)', ylabel='NPS (dB)', title='1/3 Oitava: Pressão (Referência)')

def pc_oct_sonda(ax, c):
    r = c['res']
    ax.semilogx(r['fc'], r['L_sonda_CL'], 'o-', color=C1, lw=1.2, label='Campo Livre')
    ax.semilogx(r['fc'], r['L_sonda_CR'], 'o-', color=C2, lw=1.2, label='Reverberante')
    ax.set_xticks(r['fc'])
    ax.set_xticklabels([str(int(v)) for v in r['fc']], rotation=45, fontsize=8)
    ax.set(xlim=(40, 6000), xlabel='Frequência (Hz)', ylabel='NPS (dB)', title='1/3 Oitava: Pressão (Sonda)')

def pc_oct_int(ax, c):
    r = c['res']
    ax.semilogx(r['fc'], r['L_I_CL'], 'o-', color=C1, lw=1.2, label='Campo Livre')
    ax.semilogx(r['fc'], r['L_I_CR'], 'o-', color=C2, lw=1.2, label='Reverberante')
    ax.set_xticks(r['fc'])
    ax.set_xticklabels([str(int(v)) for v in r['fc']], rotation=45, fontsize=8)
    ax.set(xlim=(40, 6000), xlabel='Frequência (Hz)', ylabel='LI (dB)', title='1/3 Oitava: Intensidade Sonora')

def pc_delta_pi(ax, c):
    r = c['res']
    fc = r['fc']
    x = np.arange(len(fc))
    w = 0.35
    ax.bar(x - w/2, r['delta_CL'], width=w, color=C1, label='Campo Livre')
    ax.bar(x + w/2, r['delta_CR'], width=w, color=C2, label='Reverberante')
    ax.axhline(7, color=C3, ls='--', lw=1.5, label='Límite ISO 9614 (7 dB)')
    ax.set_xticks(x)
    ax.set_xticklabels([str(int(v)) for v in fc], rotation=45, fontsize=8)
    ax.set(xlabel='Banda (Hz)', ylabel='ΔpI [dB]', title='Indicador de Reatividade (ΔpI = Lp - LI)')

# (Gráficos Modo A e B mantidos internamente na Main Window)

def tab_specs(mode):
    if mode == 'C':
        return [
            ("Visão Geral", 3, [pc_sonda_spec, pc_int_spec, pc_delta_pi, pc_coh, pc_fase, pc_oct_ref]),
            ("Espectros (Banda Estreita)", 2, [pc_ref_spec, pc_sonda_spec, pc_int_spec, pc_coh]),
            ("Análise 1/3 Oitava", 2, [pc_oct_ref, pc_oct_sonda, pc_oct_int, pc_delta_pi])
        ]
    return [("Espaço Reservado", 1, [])] # Subscreve na classe principal

# ----------------------------------------------------------------------------
# Janela principal
# ----------------------------------------------------------------------------

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Acoustics Lab — Absorção In Situ (Takahashi) & Intensidade Sonora (Fahy)")
        self.resize(1480, 900)
        self.proc = AcousticProcessor()
        self.worker = None
        self.takes = []
        self.val_data = None
        self.cnt = {'D': 0, 'S': 0}
        self.cur = ('D', 0.0)
        self.ref = None
        self.res = None
        self.res_mode = 'A'
        self.fs_run = 16384
        self.buf = np.zeros((2, 32768))
        self.filled = 0
        self.rec_total = 0
        self.rec_got = 0
        self._dn = 0

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self.build_header())
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        self.build_drawer()
        body.addWidget(self.drawer)
        self.stack = FadeStack()
        self.stack.addWidget(self.build_tab1())
        self.stack.addWidget(self.build_tab2())
        body.addWidget(self.stack, 1)
        outer.addLayout(body, 1)

        self.anim = QPropertyAnimation(self.drawer, b"maximumWidth", self)
        self.anim.setDuration(260)
        self.anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.anim.finished.connect(lambda: self.drawer.setVisible(self.drawer.maximumWidth() > 0))
        self.on_mode()
        self.on_src()

    def build_header(self):
        h = QFrame()
        h.setObjectName("header")
        l = QHBoxLayout(h)
        l.setContentsMargins(18, 10, 18, 10)
        l.setSpacing(12)
        logo_box = QVBoxLayout()
        logo_box.setSpacing(0)
        a = QLabel("◉ ACOUSTICS LAB")
        a.setObjectName("logo")
        b = QLabel("Absorção in situ · Intensidade sonora · Validação")
        b.setObjectName("sub")
        logo_box.addWidget(a)
        logo_box.addWidget(b)
        l.addLayout(logo_box)
        l.addStretch(1)
        self.nav = QButtonGroup(self)
        self.nav.setExclusive(True)
        for i, t in enumerate(("Aquisição / Importação", "Resultados")):
            b = QPushButton(t)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            self.nav.addButton(b, i)
            l.addWidget(b)
        self.nav.button(0).setChecked(True)
        self.nav.idClicked.connect(lambda i: self.stack.fade_to(i))
        l.addStretch(1)
        self.cb_mode = QComboBox()
        self.cb_mode.setMinimumWidth(330)
        self.cb_mode.addItems([
            "Modo A: Absorção In Situ [Side-by-Side]", 
            "Modo B: Intensidade Sonora [Face-to-Face]",
            "Modo C: Validação Sonda (CL vs CR)"
        ])
        self.cb_mode.currentIndexChanged.connect(self.on_mode)
        l.addWidget(self.cb_mode)
        self.lb_src = QLabel()
        self.lb_src.setObjectName("chip")
        l.addWidget(self.lb_src)
        self.bt_gear = QPushButton("⚙  Configurações")
        self.bt_gear.setObjectName("gear")
        self.bt_gear.setCheckable(True)
        self.bt_gear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.bt_gear.toggled.connect(self.toggle_drawer)
        l.addWidget(self.bt_gear)
        return h

    def build_drawer(self):
        self.drawer = QFrame()
        self.drawer.setObjectName("drawer")
        self.drawer.setMinimumWidth(0)
        self.drawer.setMaximumWidth(0)
        self.drawer.hide()
        lay = QVBoxLayout(self.drawer)
        lay.setContentsMargins(0, 0, 0, 0)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget()
        iv = QVBoxLayout(inner)
        iv.setContentsMargins(14, 16, 14, 14)
        t = QLabel("CONFIGURAÇÕES")
        t.setObjectName("h2")
        iv.addWidget(t)
        tb = QToolBox()
        iv.addWidget(tb)
        iv.addStretch(1)
        sc.setWidget(inner)
        lay.addWidget(sc)

        self.ck_sim = QCheckBox("Modo Simulação (Mock DAQ)")
        self.ck_sim.setChecked(True)
        self.ck_sim.toggled.connect(self.on_src)
        if not HAS_SD:
            self.ck_sim.setEnabled(False)
        self.cb_dev = QComboBox()
        self.cb_dev.addItem("Padrão do sistema", None)
        if HAS_SD:
            try:
                for i, d in enumerate(sd.query_devices()):
                    if d['max_input_channels'] > 0:
                        self.cb_dev.addItem(f"{i}: {d['name']}", i)
            except Exception: pass
        self.sp_fs = QSpinBox()
        self.sp_fs.setRange(1000, 100000)
        self.sp_fs.setValue(16384)
        self.cb_nfft = QComboBox()
        self.cb_nfft.addItems(["1024", "2048", "4096", "8192", "16384"])
        self.cb_nfft.setCurrentText("4096")
        self.sp_dur = dsb(10, 0.5, 600, 1, 1, " s")
        tb.addItem(form_page([(None, self.ck_sim), ("Dispositivo", self.cb_dev), ("fs (Hz)", self.sp_fs),
                              ("N_FFT", self.cb_nfft), ("Duração (s)", self.sp_dur)]), "Aquisição (Modos A e B)")

        self.sp_l = dsb(0.05, 0, 10, 4, 0.01, " m")
        self.sp_d = dsb(0.01, 0.001, 10, 4, 0.005, " m")
        self.sp_c = dsb(343, 100, 2000, 1, 1, " m/s")
        self.sp_rho = dsb(1.225, 0.1, 10, 3, 0.01, " kg/m³")
        self.sp_lc = dsb(0.5, 0.01, 10, 3, 0.05, " m")
        self.sp_dr = dsb(0.1, 0, 10, 3, 0.01, " m")
        tb.addItem(form_page([("Espaçamento d (m)", self.sp_d), ("Vel. Som c (m/s)", self.sp_c),
                              ("Densidade ρ (kg/m³)", self.sp_rho), ("l (m) — Modo A", self.sp_l), 
                              ("l_cube (m) — Modo B", self.sp_lc), ("dr (m) — Modo B", self.sp_dr)]), "Geometria & Meio")

        self.sp_s1 = dsb(19.9549, 0.001, 1e5, 4, 0.1, " mV/Pa")
        self.sp_s2 = dsb(21.6398, 0.001, 1e5, 4, 0.1, " mV/Pa")
        self.lb_thd1 = QLabel("-- %")
        self.lb_thd2 = QLabel("-- %")
        cal = form_page([("Sensibilidade Mic 1", self.sp_s1), ("THD Mic 1", self.lb_thd1),
                         ("Sensibilidade Mic 2", self.sp_s2), ("THD Mic 2", self.lb_thd2)])
        hb = QHBoxLayout()
        hb.addWidget(btn("Calibrar Mic 1", lambda: self.cal(0)))
        hb.addWidget(btn("Calibrar Mic 2", lambda: self.cal(1)))
        cal.layout().addRow(hb)
        tb.addItem(cal, "Calibração de Microfones")

    def build_tab1(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(20, 18, 20, 12)
        v.setSpacing(16)
        
        # Container DAQ (Modos A e B)
        self.w_daq = QWidget()
        v_daq = QVBoxLayout(self.w_daq)
        v_daq.setContentsMargins(0,0,0,0)
        
        ctrl = QHBoxLayout()
        ctrl.setSpacing(16)
        c1, cv = card("Controle de aquisição", shade=True)
        self.bt_mon = btn("▶  Iniciar Monitoramento", self.toggle_mon, "primary", 56)
        self.bt_d = btn("●  Gravar DIRETA", lambda: self.rec('D'), "recD", 56)
        self.bt_s = btn("●  Gravar TROCADA", lambda: self.rec('S'), "recS", 56)
        bl = QHBoxLayout()
        for b in (self.bt_mon, self.bt_d, self.bt_s): bl.addWidget(b, 1)
        cv.addLayout(bl)
        self.pb = QProgressBar(); self.pb.setRange(0, 100); self.pb.setValue(0)
        cv.addWidget(self.pb)
        al = QHBoxLayout()
        self.lb_alert = QLabel("Sem aquisição")
        self.lb_alert.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.set_alert(None)
        self.lb_l1 = QLabel("Mic 1: -- dB"); self.lb_l2 = QLabel("Mic 2: -- dB")
        for l in (self.lb_l1, self.lb_l2): l.setObjectName("level"); l.setAlignment(Qt.AlignmentFlag.AlignCenter)
        al.addWidget(self.lb_alert, 2); al.addWidget(self.lb_l1, 1); al.addWidget(self.lb_l2, 1)
        cv.addLayout(al); cv.addStretch(1)
        ctrl.addWidget(c1, 3)

        c2, lv = card("Tomadas salvas", shade=True)
        self.lst = QListWidget()
        lv.addWidget(self.lst, 1)
        hb = QHBoxLayout()
        hb.addWidget(btn("Remover Selecionada", self.rm_sel))
        hb.addWidget(btn("Limpar Tudo", self.clear_all))
        lv.addLayout(hb)
        lv.addWidget(btn("Salvar Brutos (.npz)", self.save_npz))
        ctrl.addWidget(c2, 2)
        c1.setMinimumHeight(235); c2.setMinimumHeight(235)
        c1.setMaximumHeight(280); c2.setMaximumHeight(280)
        v_daq.addLayout(ctrl)

        pl = QHBoxLayout()
        self.pw1 = self.make_plot("Sinais no tempo", "Tempo (ms)", "Pressão (Pa)")
        self.cv1 = self.pw1.plot(pen=pg.mkPen(C1, width=1.6), name='p1(t)')
        self.cv2 = self.pw1.plot(pen=pg.mkPen(C2, width=1.6), name='p2(t)')
        self.pw2 = self.make_plot("FFT em tempo real", "Frequência (Hz)", "Nível (dB)")
        self.pw2.setXRange(0, 8000, padding=0)
        self.cf1 = self.pw2.plot(pen=pg.mkPen(C1, width=1.4), name='Mic 1')
        self.cf2 = self.pw2.plot(pen=pg.mkPen(C2, width=1.4), name='Mic 2')
        for p_ in (self.pw1, self.pw2):
            f, fv = card(); fv.setContentsMargins(8, 8, 8, 8); fv.addWidget(p_)
            pl.addWidget(f, 3)
        c3, dv = card("Diagnóstico", shade=True)
        self.tx_live = QTextEdit(); self.tx_live.setObjectName("diag"); self.tx_live.setReadOnly(True)
        dv.addWidget(self.tx_live)
        c3.setMinimumWidth(290); c3.setMaximumWidth(340)
        pl.addWidget(c3, 0)
        v_daq.addLayout(pl, 1)
        
        # Container Import (Modo C)
        self.w_import = QWidget()
        v_imp = QVBoxLayout(self.w_import)
        v_imp.setAlignment(Qt.AlignmentFlag.AlignCenter)
        c_imp, cv_imp = card("Diretório de Ensaios (Modo C)", shade=True)
        c_imp.setFixedWidth(600)
        cv_imp.setSpacing(20)
        cv_imp.addWidget(QLabel("Para o Modo de Validação, selecione a pasta que contém os 10 ficheiros .txt padrão do ensaio:"))
        self.lb_path = QLabel("Nenhuma pasta selecionada.")
        self.lb_path.setStyleSheet(f"color: {ACC}; font-weight: bold; background: #0e141b; padding: 10px; border-radius: 6px;")
        cv_imp.addWidget(self.lb_path)
        cv_imp.addWidget(btn("Selecionar Pasta...", self.load_validation_folder, "primary", 50))
        v_imp.addWidget(c_imp)

        v.addWidget(self.w_daq)
        v.addWidget(self.w_import)
        return w

    def make_plot(self, title, xl, yl):
        pw = pg.PlotWidget()
        pw.setTitle(title, color=TEXT, size="11pt")
        pw.addLegend(offset=(8, 8))
        pw.showGrid(x=True, y=True, alpha=0.15)
        pw.setLabel('bottom', xl)
        pw.setLabel('left', yl)
        pw.setFrameShape(QFrame.Shape.NoFrame)
        return pw

    def build_tab2(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(20, 18, 20, 12)
        v.setSpacing(16)
        bar, bl = card(shade=True)
        bl.setContentsMargins(14, 10, 14, 10)
        hb = QHBoxLayout()
        hb.addWidget(btn("▶  Executar Processamento", self.run_proc, "primary", 40))
        hb.addWidget(btn("Carregar Referência (.csv)", self.load_ref, None, 40))
        hb.addWidget(btn("Exportar Resultados (.csv)", self.export, None, 40))
        self.lb_status = QLabel("Status: aguardando processamento")
        self.lb_status.setObjectName("chip")
        hb.addWidget(self.lb_status, 1)
        bl.addLayout(hb)
        v.addWidget(bar)

        mid = QHBoxLayout()
        self.rtabs = QTabWidget()
        ph = QLabel("Execute o processamento para visualizar os gráficos.")
        ph.setObjectName("empty")
        ph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.rtabs.addTab(ph, "Resultados")
        mid.addWidget(self.rtabs, 1)
        c, dv = card("Diagnóstico analítico", shade=True)
        self.tx_diag = QTextEdit()
        self.tx_diag.setObjectName("diag")
        self.tx_diag.setReadOnly(True)
        dv.addWidget(self.tx_diag)
        c.setFixedWidth(340)
        mid.addWidget(c)
        v.addLayout(mid, 1)
        return w

    def toggle_drawer(self, on):
        self.anim.stop()
        if on: self.drawer.show()
        self.anim.setStartValue(self.drawer.maximumWidth())
        self.anim.setEndValue(DRAWER_W if on else 0)
        self.anim.start()

    def mode(self):
        return ['A', 'B', 'C'][self.cb_mode.currentIndex()]

    def on_mode(self):
        m = self.mode()
        self.sp_l.setEnabled(m == 'A')
        self.sp_lc.setEnabled(m == 'B')
        self.sp_dr.setEnabled(m == 'B')
        
        if m == 'C':
            self.w_daq.hide()
            self.w_import.show()
        else:
            self.w_daq.show()
            self.w_import.hide()

    def use_mock(self):
        return self.ck_sim.isChecked() or not HAS_SD

    def on_src(self):
        sim = self.use_mock()
        self.lb_src.setText("● Simulação" if sim else "● Microfone")
        self.lb_src.setStyleSheet(f"color:{ACC if sim else OK};")
        self.cb_dev.setEnabled(not sim)

    def sens(self):
        return np.array([self.sp_s1.value(), self.sp_s2.value()]) * 1e-3

    def params(self):
        return dict(fs=self.sp_fs.value(), nfft=int(self.cb_nfft.currentText()), l=self.sp_l.value(),
                    d=self.sp_d.value(), c=self.sp_c.value(), rho=self.sp_rho.value(),
                    l_cube=self.sp_lc.value(), dr=self.sp_dr.value(), ref_curve=self.ref,
                    s1=self.sp_s1.value()*1e-3, s2=self.sp_s2.value()*1e-3)

    def set_alert(self, ex):
        if ex is None: col, txt = "#3a4a5f", "Sem aquisição"
        elif ex > 10: col, txt = "#d9364b", f"TRANSIENTE (pico {ex:.1f} dB)"
        else: col, txt = "#1f9d6b", f"Sinal OK (pico {ex:.1f} dB)"
        self.lb_alert.setText(txt)
        self.lb_alert.setStyleSheet(f"background:{col};color:white;font-weight:700;padding:7px;border-radius:10px;")

    def load_validation_folder(self):
        path = QFileDialog.getExistingDirectory(self, "Selecionar Pasta de Ensaios")
        if not path: return
        req = {
            'ref_L': 'Ruido_Rosa_CampoLivre_aq2Pressao_c1.txt',
            'ref_R': 'Ruido_Rosa_CampoReverberante_aq2Pressao_c1.txt',
            'CL_c1': 'Ruido_Rosa_CampoLivre_aq1_spacB_c1.txt',
            'CL_c2': 'Ruido_Rosa_CampoLivre_aq1_spacB_c2.txt',
            'CL_c1s': 'Ruido_Rosa_CampoLivre_aq1_spacB_c1s.txt',
            'CL_c2s': 'Ruido_Rosa_CampoLivre_aq1_spacB_c2s.txt',
            'CR_c1': 'Ruido_Rosa_CampoReverberante_aq1_spacB_c1.txt',
            'CR_c2': 'Ruido_Rosa_CampoReverberante_aq1_spacB_c2.txt',
            'CR_c1s': 'Ruido_Rosa_CampoReverberante_aq1_spacB_c1s.txt',
            'CR_c2s': 'Ruido_Rosa_CampoReverberante_aq1_spacB_c2s.txt'
        }
        data = {}
        for key, fname in req.items():
            fp = os.path.join(path, fname)
            if not os.path.exists(fp):
                QMessageBox.critical(self, "Erro", f"Ficheiro necessário não encontrado:\n{fname}")
                return
            data[key] = np.loadtxt(fp)[:, 1] # Coluna 1 assume Volts
            
        self.lb_path.setText(path)
        self.val_data = data
        QMessageBox.information(self, "Sucesso", "Dados de validação (10 ficheiros) carregados com sucesso.")

    def run_proc(self):
        mode = self.mode()
        p = self.params()
        
        if mode == 'C':
            if not self.val_data:
                QMessageBox.warning(self, "Erro", "Selecione a pasta de ensaios primeiro.")
                return
            try:
                r = self.proc.process_validation(self.val_data, p)
                self.res = r; self.res_mode = mode
                self.lb_status.setText(f"Processamento de Validação concluído.")
                self.draw({'res': r, 'mode': 'C'})
                self.tx_diag.setHtml(diag_html(analyze_results('C', r)))
                self.nav.button(1).setChecked(True)
                self.stack.fade_to(1)
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"Falha no processamento: {e}")
            return

        D = [t for t in self.takes if t['k'] == 'D']
        S = [t for t in self.takes if t['k'] == 'S']
        if not D or not S:
            QMessageBox.warning(self, "Erro", "Grave ao menos uma tomada DIRETA e uma TROCADA.")
            return
        
        s = self.sens()[:, None]
        p['fs'] = D[0]['fs']
        try:
            dl, sl = [t['x']/s for t in D], [t['x']/s for t in S]
            if mode == 'A':
                r = self.proc.process_in_situ(dl, sl, p)
                self.lb_status.setText(f"MPE = {r['mpe']:.2f}%" if r['mpe'] else "Processado (Sem ref.)")
            else:
                r = self.proc.process_intensity(dl, sl, p)
                self.lb_status.setText(f"Lw = {r['Lw_total']:.1f} dB")
            ex = compute_extras(dl, sl, p['fs'], p['nfft'])
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e)); return
            
        self.res = r; self.res_mode = mode
        self.draw({'res': r, 'ex': ex, 'p': p, 'mode': mode})
        self.tx_diag.setHtml(diag_html(analyze_results(mode, r, p['fs'], dl, sl, ex)))
        self.nav.button(1).setChecked(True)
        self.stack.fade_to(1)

    def draw(self, ctx):
        cur = self.rtabs.currentIndex()
        self.rtabs.clear()
        
        # Adicione aqui suas funções originais de plot (p_spec_lin, p_spec_db, etc.)
        # Mas para o Modo C, utilizamos as especificas integradas no tab_specs
        for title, ncols, fns in tab_specs(ctx['mode']):
            t = PlotTab()
            t.render(ncols, fns, ctx)
            self.rtabs.addTab(t, title)
            
        self.rtabs.setCurrentIndex(max(0, min(cur, self.rtabs.count() - 1)))

    def start(self, rec_n=None, swapped=False):
        fs = self.sp_fs.value()
        self.fs_run = fs
        self.buf = np.zeros((2, 32768)); self.filled = 0
        self.rec_total, self.rec_got = (rec_n or 0), 0
        self.pb.setValue(0)
        mock = self.use_mock()
        p = dict(mock=mock, device=self.cb_dev.currentText(), fs=fs, chunk=max(256, fs//8),
                 rec_n=rec_n, swapped=swapped)
        w = DAQWorker(p)
        w.data.connect(self.on_chunk)
        w.recorded.connect(self.on_recorded)
        w.error.connect(lambda e: QMessageBox.critical(self, "Erro", e))
        w.finished.connect(lambda w=w: self.on_finished(w))
        self.worker = w
        rec = rec_n is not None
        self.bt_d.setEnabled(not rec); self.bt_s.setEnabled(not rec); self.bt_mon.setEnabled(not rec)
        self.bt_mon.setText("■  Parar" if not rec else "Gravando…")
        w.start()

    def stop_worker(self):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(5000)

    def toggle_mon(self):
        if self.worker and self.worker.isRunning(): self.stop_worker()
        else: self.start()

    def rec(self, kind):
        self.stop_worker()
        dur = self.sp_dur.value(); self.cur = (kind, dur)
        self.start(rec_n=int(self.sp_fs.value() * dur), swapped=(kind == 'S'))

    def on_finished(self, w):
        if w is not self.worker: return
        for b in (self.bt_d, self.bt_s, self.bt_mon): b.setEnabled(True)
        self.bt_mon.setText("▶  Iniciar Monitoramento")
        self.pb.setValue(0)

    def on_recorded(self, data):
        k, dur = self.cur
        self.cnt[k] += 1
        lab = f"{'Direta' if k == 'D' else 'Trocada'} #{self.cnt[k]} ({dur:g}s)"
        self.takes.append({'k': k, 'x': data, 'fs': self.fs_run, 'label': lab})
        it = QListWidgetItem(lab); it.setForeground(QColor(C1 if k == 'D' else C2))
        self.lst.addItem(it)
        self.pb.setValue(100)

    def on_chunk(self, a):
        n = a.shape[1]
        if n >= self.buf.shape[1]: a = a[:, -self.buf.shape[1]:]; n = a.shape[1]
        self.buf = np.roll(self.buf, -n, axis=1); self.buf[:, -n:] = a
        self.filled = min(self.filled + n, self.buf.shape[1])
        if self.rec_total:
            self.rec_got += n
            self.pb.setValue(min(99, int(100 * self.rec_got / self.rec_total)))
        fs = self.fs_run
        s = self.sens()[:, None]
        nt = int(0.04 * fs)
        self.cv1.setData(np.arange(nt)*1000/fs, (self.buf[:, -nt:]/s)[0])
        self.cv2.setData(np.arange(nt)*1000/fs, (self.buf[:, -nt:]/s)[1])

    def cal(self, i): pass
    def rm_sel(self):
        r = self.lst.currentRow()
        if r >= 0: self.takes.pop(r); self.lst.takeItem(r)
    def clear_all(self):
        self.takes.clear(); self.lst.clear(); self.cnt = {'D': 0, 'S': 0}
    def save_npz(self): pass
    def load_ref(self): pass
    def export(self): pass
    def closeEvent(self, e):
        self.stop_worker(); super().closeEvent(e)

class PlotTab(QWidget):
    def __init__(self):
        super().__init__()
        v = QVBoxLayout(self); v.setContentsMargins(8, 4, 8, 8)
        self.fig = Figure(layout='constrained')
        self.canvas = FigureCanvasQTAgg(self.fig)
        self.tb = NavigationToolbar2QT(self.canvas, self)
        v.addWidget(self.tb); v.addWidget(self.canvas, 1)

    def render(self, ncols, fns, c):
        self.fig.clear()
        rows = -(-len(fns) // ncols)
        axs = self.fig.subplots(rows, ncols, squeeze=False).ravel()
        for ax, fn in zip(axs, fns):
            fn(ax, c)
            ax.grid(True, alpha=.18)
            h, _ = ax.get_legend_handles_labels()
            if h: ax.legend(fontsize=8, loc='best', framealpha=.85)
        for ax in axs[len(fns):]: ax.set_visible(False)
        self.canvas.draw_idle()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    apply_theme(app)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())