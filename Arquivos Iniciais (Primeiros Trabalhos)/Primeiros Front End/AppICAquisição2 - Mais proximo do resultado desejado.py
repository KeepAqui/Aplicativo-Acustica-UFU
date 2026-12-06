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
from PyQt6.QtWidgets import (QApplication, QMainWindow, QSizePolicy, QWidget, QHBoxLayout, QVBoxLayout, QFormLayout,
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
* { font-family: 'Segoe UI','Inter','Helvetica Neue',Arial,sans-serif; font-size: 13px; color: @TEXT@; }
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
QToolBox::tab { background: @CARD2@; border: 1px solid @BORDER@; border-radius: 10px; padding: 8px 12px; font-weight: 700; }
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
* { font-family: 'Segoe UI','Inter','Helvetica Neue',Arial,sans-serif; font-size: 13px; color: @TEXT@; }
QWidget { background: transparent; }
QMainWindow, QWidget#root { background: @BG@; }
QFrame#header { background: @PANEL@; border-bottom: 1px solid @BORDER@; }
QFrame#drawer { background: @PANEL@; border-right: 1px solid @BORDER@; }
QFrame#card { background: @CARD@; border: 1px solid @BORDER@; border-radius: 16px; }

/* Correções específicas para o ToolBox da gaveta lateral */
QToolBox {
    background: transparent;
    border: none;
}
QToolBox::tab {

    background: @CARD2@;
    border: 1px solid @BORDER@;
    border-radius: 8px;
    padding: 8px 12px;
    font-weight: 700;
    color: @TEXT@;
    min-height: 28px;
}
QToolBox::tab:hover {
    border-color: @ACC@;
}
QToolBox::tab:selected {
    background: #1d2d42;
    color: @ACC@;
    border-color: @ACC@;
}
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
    f.setContentsMargins(6, 10, 6, 10) # Margens adequadas para não cortar
    f.setVerticalSpacing(10)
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
            'f': f,
            'spl': spl,
            'I_db': I_db,
            'gamma2': coe_corr,
            'phase': fase_g12_corr,
            'f_oct': f_centre,
            'Lw': Lw,
            'Lw_total': Lw_total,
            'S': S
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


# ----------------------------------------------------------------------------
# Análise espectral e diagnóstico automático
# ----------------------------------------------------------------------------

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
        it = ('warn', f"Espectro ascendente ({s:+.1f} dB/oitava em {rng}): perfil tipo ruído azul ou resposta de microfone/pré-amplificador deficiente em baixas frequências.")
    elif s > -1.0:
        it = ('info', f"Identificado perfil de <b>Ruído Branco</b>: PSD aproximadamente plana ({s:+.1f} dB/oitava em {rng}).")
    elif s > -2.0:
        it = ('info', f"Perfil intermediário entre Ruído Branco e Rosa ({s:+.1f} dB/oitava em {rng}).")
    elif s >= -4.5:
        it = ('ok', f"Identificado perfil de <b>Ruído Rosa</b>: decaimento de ~{abs(s):.1f} dB por oitava em {rng}.")
    elif s >= -7.5:
        it = ('warn', f"Perfil de <b>Ruído Marrom/Browniano</b>: decaimento de ~{abs(s):.1f} dB por oitava em {rng}.")
    else:
        it = ('warn', f"Predomínio extremo de baixas frequências ({s:+.1f} dB/oitava): possível ruído de fundo, vibração estrutural ou rumble.")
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
        return [('warn', f"{label} baixa na maior parte da faixa; apenas {fmt_seg(segs[0])} atinge γ² ≥ 0,9. Aumente a duração/médias ou revise o posicionamento.")]
    return [('bad', f"{label} baixa em toda a faixa (γ² < 0,9): resultados pouco confiáveis. Verifique fonte, posicionamento e ruído de fundo.")]


def level_items(dl, sl):
    D, S = np.hstack(dl), np.hstack(sl)
    r = lambda a: np.sqrt(np.mean(a ** 2)) + 1e-30
    out = []
    dd = 20 * np.log10(r(D[0]) / r(D[1]))
    if abs(dd) > 1.5:
        out.append(('warn', f"Desbalanço de {dd:+.1f} dB entre Mic 1 e Mic 2 na tomada direta: confira sensibilidades e posicionamento."))
    else:
        out.append(('ok', f"Níveis equilibrados entre os microfones (Δ = {dd:+.1f} dB)."))
    dm = 20 * np.log10(r(D[0]) / r(S[1]))
    if abs(dm) > 1.0:
        out.append(('warn', f"O Mic 1 muda {dm:+.1f} dB entre as tomadas direta e trocada: fonte instável ou troca mal executada."))
    cf = 20 * np.log10(np.max(np.abs(D[0])) / r(D[0]))
    if cf > 15:
        out.append(('warn', f"Fator de crista alto ({cf:.1f} dB): há transientes/impulsos no registro."))
    else:
        out.append(('ok', f"Sinal estacionário (fator de crista {cf:.1f} dB)."))
    return out


def analyze_results(mode, dl, sl, fs, res, ex, p):
    it = []
    pr = noise_profile(ex['f'], 0.5 * (ex['d11'] + ex['d22']), fs)
    if pr:
        it += profile_items(pr)
    f = res['f']
    if mode == 'A':
        it += coherence_items(f, res['gamma2_crit'], 100, 4000, "Coerência")
        fo, ao = res['f_oct'], res['alpha_oct']
        if np.isfinite(ao).any():
            i = int(np.nanargmax(ao))
            sel = np.isin(fo, [250, 500, 1000, 2000])
            nrc = np.nanmean(ao[sel])
            cls = "alta" if nrc >= 0.6 else ("moderada" if nrc >= 0.3 else "baixa")
            it.append(('info', f"Absorção {cls}: α médio (250–2000 Hz) = {nrc:.2f}; máximo α = {ao[i]:.2f} na banda de {fo[i]} Hz."))
        sat = np.mean(res['alpha'] >= 0.999)
        if sat > 0.1:
            it.append(('warn', f"{100 * sat:.0f}% das linhas espectrais saturaram em α = 1: possível erro de fase/posição (l, d) ou baixa coerência."))
        if res['mpe'] is not None:
            lv = 'ok' if res['mape'] < 15 else 'warn'
            it.append((lv, f"Erro frente à referência: MPE = {res['mpe']:.1f}%, MAPE = {res['mape']:.1f}%."))
    else:
        it += coherence_items(f, res['gamma2'], 20, min(8000.0, fs / 2), "Coerência")
        Lw, fo = np.asarray(res['Lw']), res['f_oct']
        i = int(np.argmax(Lw))
        it.append(('info', f"Potência sonora total Lw = {res['Lw_total']:.1f} dB (S = {res['S']:.2f} m²); banda dominante: {fo[i]:g} Hz ({Lw[i]:.1f} dB)."))
        lo = 10 * np.log10(np.sum(10 ** (Lw[fo < 500] / 10)) + 1e-12)
        hi = 10 * np.log10(np.sum(10 ** (Lw[fo >= 500] / 10)) + 1e-12)
        it.append(('info', f"Energia {'concentrada em baixas frequências (<500 Hz)' if lo > hi + 3 else ('concentrada em médias/altas frequências (≥500 Hz)' if hi > lo + 3 else 'distribuída entre baixas e altas frequências')} (Lw<500 = {lo:.1f} dB, Lw≥500 = {hi:.1f} dB)."))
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
    out.append(('warn' if cf > 15 else 'ok', f"Fator de crista {cf:.1f} dB" + (": possíveis transientes." if cf > 15 else ": sinal estacionário.")))
    return out


def diag_html(items):
    if not items:
        return f"<p style='color:{MUTED}'>Aguardando dados…</p>"
    col = {'ok': OK, 'info': ACC, 'warn': WARN, 'bad': BAD}
    return "".join(f"<p style='margin:0 0 10px 0; line-height:140%'><span style='color:{col[l]}'>●</span>&nbsp; {t}</p>"
                   for l, t in items)


# ----------------------------------------------------------------------------
# Gráficos Matplotlib (pós-processamento)
# ----------------------------------------------------------------------------

def _fmax(c):
    return min(8000.0, c['p']['fs'] / 2)


def _four(ax, c, tf, logx=False, clip=None):
    e = c['ex']
    f = e['f']
    ys = []
    for k, col, ls, lab, lw in (('d11', C1, '-', 'Mic 1 (direta)', 1.4), ('d22', C2, '-', 'Mic 2 (direta)', 1.4),
                                ('s22', C1, '--', 'Mic 1 (trocada)', 1.0), ('s11', C2, '--', 'Mic 2 (trocada)', 1.0)):
        y = tf(e[k])
        ys.append(y)
        ax.plot(f, y, color=col, ls=ls, lw=lw, label=lab, alpha=1 if ls == '-' else .8)
    lo = 20 if logx else 0
    if logx:
        ax.set_xscale('log')
    ax.set_xlim(lo if lo else 0, _fmax(c))
    if clip:
        m = (f >= max(lo, 20)) & (f <= _fmax(c))
        top = max(np.max(y[m]) for y in ys)
        ax.set_ylim(top - clip, top + 3)
    ax.set_xlabel('Frequência (Hz)')


def p_spec_lin(ax, c):
    df = c['ex']['df']
    _four(ax, c, lambda G: np.sqrt(G * df))
    ax.set(ylabel='Amplitude (Pa rms)', title='Espectro linear')


def p_spec_db(ax, c):
    df = c['ex']['df']
    _four(ax, c, lambda G: 20 * np.log10(np.sqrt(G * df) / P0 + 1e-12), clip=90)
    ax.set(ylabel='Nível (dB re 20 µPa)', title='Espectro em dB')


def p_psd(ax, c):
    _four(ax, c, lambda G: 10 * np.log10(G / P0 ** 2 + 1e-30), logx=True, clip=90)
    ax.set(ylabel='PSD (dB re 20 µPa²/Hz)', title='Densidade espectral de potência')


def p_csd(ax, c):
    e = c['ex']
    ax.plot(e['f'], 10 * np.log10(np.abs(e['d12']) / P0 ** 2 + 1e-30), color=C3, lw=1.4, label='|G12| direta')
    ax.plot(e['f'], 10 * np.log10(np.abs(e['s12']) / P0 ** 2 + 1e-30), color=C4, lw=1.0, ls='--', label='|G12| trocada')
    ax.set_xscale('log')
    ax.set(xlim=(20, _fmax(c)), xlabel='Frequência (Hz)', ylabel='|CSD| (dB re 20 µPa²/Hz)', title='Espectro cruzado entre microfones')
    m = (e['f'] >= 20) & (e['f'] <= _fmax(c))
    top = np.max(10 * np.log10(np.abs(e['d12'][m]) / P0 ** 2 + 1e-30))
    ax.set_ylim(top - 90, top + 3)


def _hlines(ax, c, tf):
    e = c['ex']
    for k, col, ls, lab in (('H1d', C1, '-', 'H1 (direta)'), ('H2d', C2, '-', 'H2 (direta)'),
                            ('H1s', C1, '--', 'H1 (trocada)'), ('H2s', C2, '--', 'H2 (trocada)')):
        ax.plot(e['f'], tf(e[k]), color=col, ls=ls, lw=1.3 if ls == '-' else 1.0, label=lab)
    ax.set_xscale('log')
    ax.set_xlim(20, _fmax(c))
    ax.set_xlabel('Frequência (Hz)')


def p_hmag(ax, c):
    _hlines(ax, c, lambda H: 20 * np.log10(np.abs(H) + 1e-12))
    ax.set(ylabel='|H| (dB)', title='Função de transferência H1 / H2 — módulo')


def p_hphase(ax, c):
    _hlines(ax, c, lambda H: np.degrees(np.angle(H)))
    ax.set(ylabel='Fase (graus)', ylim=(-185, 185), title='Função de transferência H1 / H2 — fase')


def p_coh_crit(ax, c):
    r = c['res']
    f, g = r['f'], r['gamma2_crit']
    ax.plot(f, g, color=C1, lw=1.4, label='γ² crítica')
    ax.fill_between(f, 0, g, where=g >= 0.9, color=OK, alpha=.18)
    ax.axhline(0.9, ls='--', color=BAD, lw=1.2, label='γ² = 0,9')
    ax.set(xlim=(0, 4000), ylim=(0, 1.05), xlabel='Frequência (Hz)', ylabel='γ²', title='Coerência crítica')


def p_z(ax, c):
    z = c['res']['z']
    f = c['res']['f']
    ax.plot(f, z.real, color=C1, lw=1.3, label='Re(z)')
    ax.plot(f, z.imag, color=C2, lw=1.3, label='Im(z)')
    lim = max(2.0, 1.2 * np.percentile(np.abs(np.r_[z.real, z.imag]), 95))
    ax.axhline(0, color=BORDER2, lw=.8)
    ax.set(xlim=(0, 4000), ylim=(-lim, lim), xlabel='Frequência (Hz)', ylabel='z / ρc', title='Impedância normalizada')


def p_alpha_band(ax, c):
    r = c['res']
    ax.plot(r['f'], r['alpha'], color=C1, lw=1.0, alpha=.6, label='α (banda estreita)')
    ax.plot(r['f_third'], r['alpha_third'], 'o-', color=C3, ms=4, lw=1.4, label='α 1/3 de oitava')
    if r['ref'] is not None:
        ax.plot(r['ref'][:, 0], r['ref'][:, 1], 's--', color=C4, ms=4, lw=1.1, label='Referência')
    ax.set_xscale('log')
    ax.set(xlim=(100, 4200), ylim=(0, 1.05), xlabel='Frequência (Hz)', ylabel='α', title='Absorção sonora — banda estreita e 1/3 de oitava')


def p_alpha_oct(ax, c):
    r = c['res']
    fo = r['f_oct']
    x = np.arange(len(fo))
    a = np.nan_to_num(r['alpha_oct'])
    ax.bar(x, a, width=0.6, color=C1, alpha=.85, label='α 1/1 oitava')
    for xi, v in zip(x, a):
        ax.text(xi, v + .02, f"{v:.2f}", ha='center', fontsize=8, color=TEXT)
    if r['ref'] is not None:
        ax.plot(x, np.interp(fo, r['ref'][:, 0], r['ref'][:, 1]), 'o--', color=C4, lw=1.2, label='Referência')
    ax.set_xticks(x)
    ax.set_xticklabels([str(int(v)) for v in fo])
    ax.set(ylim=(0, 1.12), xlabel='Banda de oitava (Hz)', ylabel='α', title='Absorção sonora — bandas de 1/1 oitava')


def _bm(c):
    r = c['res']
    return (r['f'] >= 20) & (r['f'] <= _fmax(c))


def p_spl(ax, c):
    r, m = c['res'], _bm(c)
    ax.semilogx(r['f'][m], r['spl'][m], color=C1, lw=1.4, label='SPL')
    ax.set(xlabel='Frequência (Hz)', ylabel='dB re 20 µPa²/Hz', title='Nível de pressão sonora (SPL)')


def p_int(ax, c):
    r, m = c['res'], _bm(c)
    ax.semilogx(r['f'][m], r['I_db'][m], color=C2, lw=1.4, label='|I|')
    ax.set(xlabel='Frequência (Hz)', ylabel='dB re 1 pW/m²', title='Intensidade sonora ativa')


def p_spl_i(ax, c):
    r, m = c['res'], _bm(c)
    ax.semilogx(r['f'][m], r['spl'][m], color=C1, lw=1.3, label='SPL (dB re 20 µPa²/Hz)')
    ax.semilogx(r['f'][m], r['I_db'][m], color=C2, lw=1.3, label='|I| (dB re 1 pW/m²)')
    ax.set(xlabel='Frequência (Hz)', ylabel='dB', title='SPL e intensidade sonora')


def p_coh(ax, c):
    r, m = c['res'], _bm(c)
    ax.semilogx(r['f'][m], r['gamma2'][m], color=C1, lw=1.4, label='γ²')
    ax.axhline(0.9, ls='--', color=BAD, lw=1.2, label='γ² = 0,9')
    ax.set(ylim=(0, 1.05), xlabel='Frequência (Hz)', ylabel='γ²', title='Coerência')


def p_phase(ax, c):
    r, m = c['res'], _bm(c)
    ax.semilogx(r['f'][m], r['phase'][m], color=C2, lw=1.3, label='Fase da CSD')
    ax.set(ylim=(-185, 185), xlabel='Frequência (Hz)', ylabel='Fase (graus)', title='Fase da CSD')


def p_lw(ax, c):
    r = c['res']
    fo = r['f_oct']
    x = np.arange(len(fo))
    ax.bar(x, r['Lw'], width=0.7, color=C1, alpha=.9)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{v:g}" for v in fo], rotation=60, fontsize=7)
    ax.set(xlabel='Banda de 1/3 de oitava (Hz)', ylabel='Lw (dB re 1 pW)', title=f"Potência sonora — Lw total = {r['Lw_total']:.1f} dB")


def tab_specs(mode):
    common = [("Espectros", 2, [p_spec_lin, p_spec_db]), ("PSD & CSD", 2, [p_psd, p_csd]),
              ("H1 / H2", 2, [p_hmag, p_hphase])]
    if mode == 'A':
        ov = ("Visão Geral", 3, [p_spec_db, p_psd, p_hmag, p_coh_crit, p_z, p_alpha_oct])
        return [ov] + common + [("Coerência & Impedância", 2, [p_coh_crit, p_z]), ("Absorção", 2, [p_alpha_band, p_alpha_oct])]
    ov = ("Visão Geral", 3, [p_spec_db, p_psd, p_hmag, p_spl_i, p_coh, p_lw])
    return [ov] + common + [("SPL & Intensidade", 2, [p_spl, p_int]), ("Coerência & Fase", 2, [p_coh, p_phase]),
                            ("Potência Sonora", 1, [p_lw])]


class PlotTab(QWidget):
    def __init__(self):
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(8, 4, 8, 8)
        self.fig = Figure(layout='constrained')
        self.canvas = FigureCanvasQTAgg(self.fig)
        self.tb = NavigationToolbar2QT(self.canvas, self)
        v.addWidget(self.tb)
        v.addWidget(self.canvas, 1)

    def render(self, ncols, fns, c):
        self.fig.clear()
        rows = -(-len(fns) // ncols)
        axs = self.fig.subplots(rows, ncols, squeeze=False).ravel()
        for ax, fn in zip(axs, fns):
            try:
                fn(ax, c)
            except Exception as e:
                ax.text(.5, .5, f"Erro ao plotar: {e}", transform=ax.transAxes, ha='center', color=BAD)
            ax.grid(True, alpha=.18)
            h, _ = ax.get_legend_handles_labels()
            if h:
                ax.legend(fontsize=8, loc='best', framealpha=.85)
        for ax in axs[len(fns):]:
            ax.set_visible(False)
        self.canvas.draw_idle()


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

    # ---- construção de UI ----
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
        b = QLabel("Absorção in situ · Intensidade sonora")
        b.setObjectName("sub")
        logo_box.addWidget(a)
        logo_box.addWidget(b)
        l.addLayout(logo_box)
        l.addStretch(1)
        self.nav = QButtonGroup(self)
        self.nav.setExclusive(True)
        for i, t in enumerate(("Aquisição", "Resultados")):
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
        self.cb_mode.setMinimumWidth(310)
        self.cb_mode.addItems(["Modo A: Absorção In Situ [Side-by-Side]", "Modo B: Intensidade Sonora [Face-to-Face]"])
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
        tb.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding) # Adicione esta linha
        iv.addWidget(tb)
        iv.addStretch(1)
        sc.setWidget(inner)
        lay.addWidget(sc)

        self.ck_sim = QCheckBox("Modo Simulação (Mock DAQ)")
        self.ck_sim.setChecked(True)
        self.ck_sim.toggled.connect(self.on_src)
        if not HAS_SD:
            self.ck_sim.setEnabled(False)
            self.ck_sim.setToolTip("sounddevice indisponível: apenas simulação")
        self.cb_dev = QComboBox()
        self.cb_dev.addItem("Padrão do sistema", None)
        if HAS_SD:
            try:
                for i, d in enumerate(sd.query_devices()):
                    if d['max_input_channels'] > 0:
                        self.cb_dev.addItem(f"{i}: {d['name']}", i)
            except Exception:
                pass
        self.sp_fs = QSpinBox()
        self.sp_fs.setRange(1000, 100000)
        self.sp_fs.setValue(16384)
        self.cb_nfft = QComboBox()
        self.cb_nfft.addItems(["1024", "2048", "4096", "8192", "16384"])
        self.cb_nfft.setCurrentText("4096")
        self.sp_dur = dsb(10, 0.5, 600, 1, 1, " s")
        tb.addItem(form_page([(None, self.ck_sim), ("Dispositivo de entrada", self.cb_dev), ("fs (Hz)", self.sp_fs),
                              ("N_FFT", self.cb_nfft), ("Duração da tomada", self.sp_dur)],
                             "Para microfone comum use fs = 44100 ou 48000 Hz."), "Aquisição")

        self.sp_l = dsb(0.05, 0, 10, 4, 0.01, " m")
        self.sp_d = dsb(0.05, 0.001, 10, 4, 0.01, " m")
        self.sp_c = dsb(343, 100, 2000, 1, 1, " m/s")
        self.sp_rho = dsb(1.21, 0.1, 10, 3, 0.01, " kg/m³")
        self.sp_lc = dsb(0.5, 0.01, 10, 3, 0.05, " m")
        self.sp_dr = dsb(0.1, 0, 10, 3, 0.01, " m")
        tb.addItem(form_page([("l (m)  — Modo A", self.sp_l), ("d (m)", self.sp_d), ("c (m/s)", self.sp_c),
                              ("ρ (kg/m³)", self.sp_rho), ("l_cube (m)  — Modo B", self.sp_lc),
                              ("dr (m)  — Modo B", self.sp_dr)]), "Geometria & Meio")

        self.sp_s1 = dsb(20.96, 0.001, 1e5, 3, 0.1, " mV/Pa")
        self.sp_s2 = dsb(21.82, 0.001, 1e5, 3, 0.1, " mV/Pa")
        self.lb_thd1 = QLabel("-- %")
        self.lb_thd2 = QLabel("-- %")
        cal = form_page([("Sensibilidade Mic 1", self.sp_s1), ("THD Mic 1", self.lb_thd1),
                         ("Sensibilidade Mic 2", self.sp_s2), ("THD Mic 2", self.lb_thd2)],
                        "Aplique o calibrador (1000 Hz @ 114 dB) ao microfone, inicie o monitoramento e clique em Calibrar.")
        hb = QHBoxLayout()
        hb.addWidget(btn("Calibrar Mic 1", lambda: self.cal(0)))
        hb.addWidget(btn("Calibrar Mic 2", lambda: self.cal(1)))
        cal.layout().addRow(hb)
        tb.addItem(cal, "Calibração (1000 Hz @ 114 dB)")

    def build_tab1(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(20, 18, 20, 12)
        v.setSpacing(16)
        ctrl = QHBoxLayout()
        ctrl.setSpacing(16)

        c1, cv = card("Controle de aquisição", shade=True)
        self.bt_mon = btn("▶  Iniciar Monitoramento", self.toggle_mon, "primary", 56)
        self.bt_d = btn("●  Gravar DIRETA (Mic1–Mic2)", lambda: self.rec('D'), "recD", 56)
        self.bt_s = btn("●  Gravar TROCADA (Mic2–Mic1)", lambda: self.rec('S'), "recS", 56)
        bl = QHBoxLayout()
        bl.setSpacing(12)
        for b in (self.bt_mon, self.bt_d, self.bt_s):
            bl.addWidget(b, 1)
        cv.addLayout(bl)
        self.pb = QProgressBar()
        self.pb.setRange(0, 100)
        self.pb.setValue(0)
        cv.addWidget(self.pb)
        al = QHBoxLayout()
        al.setSpacing(10)
        self.lb_alert = QLabel("Sem aquisição")
        self.lb_alert.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.set_alert(None)
        self.lb_l1 = QLabel("Mic 1: -- dB")
        self.lb_l2 = QLabel("Mic 2: -- dB")
        for l in (self.lb_l1, self.lb_l2):
            l.setObjectName("level")
            l.setAlignment(Qt.AlignmentFlag.AlignCenter)
        al.addWidget(self.lb_alert, 2)
        al.addWidget(self.lb_l1, 1)
        al.addWidget(self.lb_l2, 1)
        cv.addLayout(al)
        cv.addStretch(1)
        ctrl.addWidget(c1, 3)

        c2, lv = card("Tomadas salvas", shade=True)
        self.lst = QListWidget()
        self.lst.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        lv.addWidget(self.lst, 1)
        hb = QHBoxLayout()
        hb.addWidget(btn("Remover Selecionada", self.rm_sel))
        hb.addWidget(btn("Limpar Tudo", self.clear_all))
        lv.addLayout(hb)
        lv.addWidget(btn("Salvar Brutos (.npz)", self.save_npz))
        ctrl.addWidget(c2, 2)
        v.addLayout(ctrl)
        c1.setMinimumHeight(235)
        c2.setMinimumHeight(235)
        c2.setMaximumHeight(280)
        c1.setMaximumHeight(280)

        pl = QHBoxLayout()
        pl.setSpacing(16)
        self.pw1 = self.make_plot("Sinais no tempo", "Tempo (ms)", "Pressão (Pa)")
        self.cv1 = self.pw1.plot(pen=pg.mkPen(C1, width=1.6), name='p1(t)')
        self.cv2 = self.pw1.plot(pen=pg.mkPen(C2, width=1.6), name='p2(t)')
        self.pw2 = self.make_plot("FFT em tempo real", "Frequência (Hz)", "Nível (dB re 20 µPa)")
        self.pw2.setXRange(0, 8000, padding=0)
        self.cf1 = self.pw2.plot(pen=pg.mkPen(C1, width=1.4), name='Mic 1')
        self.cf2 = self.pw2.plot(pen=pg.mkPen(C2, width=1.4), name='Mic 2')
        for p_ in (self.pw1, self.pw2):
            f, fv = card()
            fv.setContentsMargins(8, 8, 8, 8)
            fv.addWidget(p_)
            pl.addWidget(f, 3)
        c3, dv = card("Diagnóstico em tempo real", shade=True)
        self.tx_live = QTextEdit()
        self.tx_live.setObjectName("diag")
        self.tx_live.setReadOnly(True)
        self.tx_live.setHtml(diag_html([]))
        dv.addWidget(self.tx_live)
        c3.setMinimumWidth(290)
        c3.setMaximumWidth(340)
        pl.addWidget(c3, 0)
        v.addLayout(pl, 1)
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
        hb.setSpacing(10)
        hb.addWidget(btn("▶  Executar Processamento (Conforme Modo)", self.run_proc, "primary", 40))
        hb.addWidget(btn("Carregar Referência (.csv)", self.load_ref, None, 40))
        hb.addWidget(btn("Exportar Resultados (.csv)", self.export, None, 40))
        self.lb_status = QLabel("Status: aguardando processamento")
        self.lb_status.setObjectName("chip")
        hb.addWidget(self.lb_status, 1)
        bl.addLayout(hb)
        v.addWidget(bar)

        mid = QHBoxLayout()
        mid.setSpacing(16)
        self.rtabs = QTabWidget()
        self.rtabs.setDocumentMode(False)
        self.rtabs.setUsesScrollButtons(True)
        ph = QLabel("Grave ao menos uma tomada DIRETA e uma TROCADA e clique em «Executar Processamento».")
        ph.setObjectName("empty")
        ph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.rtabs.addTab(ph, "Resultados")
        mid.addWidget(self.rtabs, 1)
        c, dv = card("Diagnóstico analítico (IA)", shade=True)
        self.tx_diag = QTextEdit()
        self.tx_diag.setObjectName("diag")
        self.tx_diag.setReadOnly(True)
        self.tx_diag.setHtml(diag_html([]))
        dv.addWidget(self.tx_diag)
        c.setFixedWidth(340)
        mid.addWidget(c)
        v.addLayout(mid, 1)
        return w

    # ---- estado / helpers ----
    def toggle_drawer(self, on):
        self.anim.stop()
        if on:
            self.drawer.show()
        self.anim.setStartValue(self.drawer.maximumWidth())
        self.anim.setEndValue(DRAWER_W if on else 0)
        self.anim.start()

    def mode(self):
        return 'A' if self.cb_mode.currentIndex() == 0 else 'B'

    def on_mode(self):
        a = self.mode() == 'A'
        self.sp_l.setEnabled(a)
        self.sp_lc.setEnabled(not a)
        self.sp_dr.setEnabled(not a)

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
                    l_cube=self.sp_lc.value(), dr=self.sp_dr.value(), ref_curve=self.ref)

    def set_alert(self, ex):
        if ex is None:
            col, txt = "#3a4a5f", "Sem aquisição"
        elif ex > 10:
            col, txt = "#d9364b", f"TRANSIENTE: pico {ex:.1f} dB acima do RMS"
        else:
            col, txt = "#1f9d6b", f"Sinal OK (pico {ex:.1f} dB acima do RMS)"
        self.lb_alert.setText(txt)
        self.lb_alert.setStyleSheet(f"background:{col};color:white;font-weight:700;padding:7px 12px;border-radius:10px;")

    # ---- aquisição ----
    def start(self, rec_n=None, swapped=False):
        fs = self.sp_fs.value()
        self.fs_run = fs
        self.buf = np.zeros((2, 32768))
        self.filled = 0
        self.rec_total, self.rec_got = (rec_n or 0), 0
        self.pb.setValue(0)
        mock = self.use_mock()
        if not mock and HAS_SD:
            try:
                idx = self.cb_dev.currentData()
                if idx is None:
                    sd.default.reset()
                else:
                    sd.default.device = (idx, sd.default.device[1])
            except Exception:
                pass
        p = dict(mock=mock, device=self.cb_dev.currentText(), fs=fs, chunk=max(256, fs // 8),
                 mode=self.mode(), l=self.sp_l.value(), d=self.sp_d.value(), c=self.sp_c.value(),
                 rec_n=rec_n, swapped=swapped)
        w = DAQWorker(p)
        w.data.connect(self.on_chunk)
        w.recorded.connect(self.on_recorded)
        w.error.connect(self.on_error)
        w.finished.connect(lambda w=w: self.on_finished(w))
        self.worker = w
        recording = rec_n is not None
        self.bt_d.setEnabled(not recording)
        self.bt_s.setEnabled(not recording)
        self.bt_mon.setEnabled(not recording)
        self.bt_mon.setText("■  Parar Monitoramento" if not recording else "Gravando…")
        w.start()

    def stop_worker(self):
        if self.worker is not None and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(5000)

    def toggle_mon(self):
        if self.worker is not None and self.worker.isRunning():
            self.stop_worker()
        else:
            self.start()

    def rec(self, kind):
        self.stop_worker()
        dur = self.sp_dur.value()
        self.cur = (kind, dur)
        self.statusBar().showMessage(f"Gravando tomada {'DIRETA' if kind == 'D' else 'TROCADA'} ({dur:g} s)...")
        self.start(rec_n=int(self.sp_fs.value() * dur), swapped=(kind == 'S'))

    def on_finished(self, w):
        if w is not self.worker:
            return
        for b in (self.bt_d, self.bt_s, self.bt_mon):
            b.setEnabled(True)
        self.bt_mon.setText("▶  Iniciar Monitoramento")
        self.rec_total = 0
        self.pb.setValue(0)

    def on_error(self, msg):
        QMessageBox.critical(self, "Erro de aquisição", msg)

    def on_recorded(self, data):
        kind, dur = self.cur
        self.cnt[kind] += 1
        lab = f"{'Direta' if kind == 'D' else 'Trocada'} #{self.cnt[kind]} ({dur:g}s)"
        self.takes.append({'k': kind, 'x': data, 'fs': self.fs_run, 'label': lab})
        it = QListWidgetItem(lab)
        it.setForeground(QColor(C1 if kind == 'D' else C2))
        self.lst.addItem(it)
        self.pb.setValue(100)
        self.statusBar().showMessage(f"Tomada salva: {lab}", 5000)

    def on_chunk(self, a):
        n = a.shape[1]
        if n >= self.buf.shape[1]:
            a = a[:, -self.buf.shape[1]:]
            n = a.shape[1]
        self.buf = np.roll(self.buf, -n, axis=1)
        self.buf[:, -n:] = a
        self.filled = min(self.filled + n, self.buf.shape[1])
        if self.rec_total:
            self.rec_got += n
            self.pb.setValue(min(99, int(100 * self.rec_got / self.rec_total)))
        fs = self.fs_run
        s = self.sens()[:, None]
        nt = int(0.04 * fs)
        y = self.buf[:, -nt:] / s
        t = np.arange(nt) * 1000.0 / fs
        self.cv1.setData(t, y[0])
        self.cv2.setData(t, y[1])
        nf = int(self.cb_nfft.currentText())
        x = self.buf[:, -nf:] / s
        w = windows.hann(nf, sym=False)
        X = np.abs(np.fft.rfft(x * w, axis=1)) * 2 / (w.sum() + 1e-12) / np.sqrt(2)
        db = 20 * np.log10(X / 20e-6 + 1e-12)
        fr = np.fft.rfftfreq(nf, 1 / fs)
        m = fr <= min(8000, fs / 2)
        self.cf1.setData(fr[m], db[0][m])
        self.cf2.setData(fr[m], db[1][m])
        rms = np.sqrt(np.mean((self.buf[:, -min(self.filled, fs):] / s) ** 2))
        pk = np.max(np.abs(a / s))
        self.set_alert(20 * np.log10(pk / (rms + 1e-12) + 1e-12))
        k = max(256, int(0.25 * fs))
        r = np.sqrt(np.mean((self.buf[:, -k:] / s) ** 2, axis=1))
        self.lb_l1.setText(f"Mic 1: {20 * np.log10(r[0] / P0 + 1e-12):.1f} dB")
        self.lb_l2.setText(f"Mic 2: {20 * np.log10(r[1] / P0 + 1e-12):.1f} dB")
        self._dn += 1
        if self._dn % 8 == 0 and self.filled >= 8192:
            try:
                self.tx_live.setHtml(diag_html(live_items(self.buf[0, -16384:] / s[0, 0], fs)))
            except Exception:
                pass

    def cal(self, i):
        if self.filled < 2048:
            QMessageBox.warning(self, "Calibração", "Inicie o monitoramento e adquira um bloco antes de calibrar.")
            return
        sig = self.buf[i, -self.filled:]
        sens, thd = self.proc.calibrate_channel(sig, self.fs_run)
        (self.sp_s1, self.sp_s2)[i].setValue(sens)
        (self.lb_thd1, self.lb_thd2)[i].setText(f"{thd:.2f} %")

    def rm_sel(self):
        r = self.lst.currentRow()
        if r >= 0:
            self.takes.pop(r)
            self.lst.takeItem(r)

    def clear_all(self):
        self.takes.clear()
        self.lst.clear()
        self.cnt = {'D': 0, 'S': 0}

    def save_npz(self):
        if not self.takes:
            QMessageBox.warning(self, "Salvar", "Nenhuma tomada na memória.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Salvar brutos", "brutos.npz", "NumPy (*.npz)")
        if path:
            d = {f"{t['k']}_{i}": t['x'] for i, t in enumerate(self.takes)}
            np.savez(path, fs=self.takes[0]['fs'], sens_mv_pa=[self.sp_s1.value(), self.sp_s2.value()],
                     labels=np.array([t['label'] for t in self.takes]), **d)

    # ---- pós-processamento ----
    def load_ref(self):
        path, _ = QFileDialog.getOpenFileName(self, "Carregar referência", "", "CSV (*.csv *.txt)")
        if not path:
            return
        a = None
        for dl in (',', ';'):
            for sk in (0, 1):
                try:
                    a = np.loadtxt(path, delimiter=dl, skiprows=sk, usecols=(0, 1))
                    break
                except Exception:
                    a = None
            if a is not None:
                break
        if a is None or a.ndim != 2:
            QMessageBox.warning(self, "Referência", "Falha ao ler CSV (colunas: freq, alpha).")
            return
        self.ref = a[np.argsort(a[:, 0])]
        self.lb_status.setText(f"Referência carregada ({len(self.ref)} pontos)")

    def run_proc(self):
        D = [t for t in self.takes if t['k'] == 'D']
        S = [t for t in self.takes if t['k'] == 'S']
        if not D or not S:
            QMessageBox.warning(self, "Processamento", "São necessárias ao menos uma tomada DIRETA e uma TROCADA.")
            return
        s = self.sens()[:, None]
        p = self.params()
        p['fs'] = D[0]['fs']
        mode = self.mode()
        try:
            dl, sl = [t['x'] / s for t in D], [t['x'] / s for t in S]
            r = self.proc.process_in_situ(dl, sl, p) if mode == 'A' else self.proc.process_intensity(dl, sl, p)
            ex = compute_extras(dl, sl, p['fs'], p['nfft'])
        except Exception as e:
            QMessageBox.critical(self, "Erro no processamento", str(e))
            return
        self.res, self.res_mode = r, mode
        if mode == 'A':
            if r['mpe'] is None:
                self.lb_status.setText("Processado (sem referência: MPE/MAPE indisponíveis)")
            else:
                self.lb_status.setText(f"MPE = {r['mpe']:.2f} %  |  MAPE = {r['mape']:.2f} %")
        else:
            self.lb_status.setText(f"Lw total = {r['Lw_total']:.1f} dB  |  S = {r['S']:.3f} m²")
        self.draw(dict(res=r, ex=ex, p=p, mode=mode))
        try:
            self.tx_diag.setHtml(diag_html(analyze_results(mode, dl, sl, p['fs'], r, ex, p)))
        except Exception as e:
            self.tx_diag.setHtml(diag_html([('bad', f"Falha no diagnóstico: {e}")]))
        self.nav.button(1).setChecked(True)
        self.stack.fade_to(1)

    def draw(self, ctx):
        cur = self.rtabs.currentIndex()
        olds = [self.rtabs.widget(i) for i in range(self.rtabs.count())]
        self.rtabs.clear()
        for o in olds:
            o.deleteLater()
        for title, ncols, fns in tab_specs(ctx['mode']):
            t = PlotTab()
            t.render(ncols, fns, ctx)
            self.rtabs.addTab(t, title)
        self.rtabs.setCurrentIndex(max(0, min(cur, self.rtabs.count() - 1)))

    def export(self):
        if not self.res:
            QMessageBox.warning(self, "Exportar", "Execute o processamento primeiro.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Exportar resultados", "resultados.csv", "CSV (*.csv)")
        if not path:
            return
        r = self.res
        with open(path, 'w', newline='') as fh:
            w = csv.writer(fh)
            if self.res_mode == 'A':
                w.writerow(['f_Hz', 'gamma2_crit', 'Re_z', 'Im_z', 'alpha'])
                w.writerows(np.column_stack([r['f'], r['gamma2_crit'], r['z'].real, r['z'].imag, r['alpha']]).tolist())
                w.writerow([])
                w.writerow(['banda_1/1_Hz', 'alpha_1/1'])
                w.writerows(np.column_stack([r['f_oct'], r['alpha_oct']]).tolist())
                w.writerow([])
                w.writerow(['banda_1/3_Hz', 'alpha_1/3'])
                w.writerows(np.column_stack([r['f_third'], r['alpha_third']]).tolist())
                if r['mpe'] is not None:
                    w.writerow([])
                    w.writerow(['MPE_%', r['mpe']])
                    w.writerow(['MAPE_%', r['mape']])
            else:
                w.writerow(['f_Hz', 'SPL_dB', 'I_dB', 'gamma2', 'fase_graus'])
                w.writerows(np.column_stack([r['f'], r['spl'], r['I_db'], r['gamma2'], r['phase']]).tolist())
                w.writerow([])
                w.writerow(['banda_oitava_Hz', 'Lw_dB'])
                w.writerows(np.column_stack([r['f_oct'], r['Lw']]).tolist())
                w.writerow(['Lw_total_dB', r['Lw_total']])

    def closeEvent(self, e):
        self.stop_worker()
        super().closeEvent(e)

# ======================================================================
# PATCH — inserir ANTES do bloco `if __name__ == "__main__":`
# e trocar `MainWindow()` por `MainWindowCompleta()` no main.
# ======================================================================
import re

# ---------------------------------------------------------------- DAQ (NI-DAQmx)
class DAQWorkerCompleto(DAQWorker):
    def run(self):
        dev = str(self.device_name or "")
        if self.use_mock or not dev.startswith("NI:"):
            return super().run()
        if not HAS_DAQ:
            self.error.emit("nidaqmx não instalado.")
            return
        self.running = True
        chan = dev[3:] if "/" in dev[3:] else dev[3:] + "/ai0:1"
        try:
            with nidaqmx.Task() as task:
                task.ai_channels.add_ai_voltage_chan(chan)  # ex.: Dev1/ai0:1 (2 canais)
                task.timing.cfg_samp_clk_timing(self.fs, sample_mode=AcquisitionType.CONTINUOUS,
                                                samps_per_chan=self.chunk_size * 10)
                task.start()
                while self.running:
                    d = np.asarray(task.read(number_of_samples_per_channel=self.chunk_size, timeout=10.0), float)
                    if d.ndim == 1:
                        d = np.vstack((d, d))
                    self.data.emit(d)
                    self._handle_recording(d)
        except Exception as e:
            self.error.emit(f"Erro NI-DAQmx: {e}")


DAQWorker = DAQWorkerCompleto  # MainWindow.start() passa a instanciar a versão com NI


# ---------------------------------------------------------------- utilitários
THIRD_FULL = [50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600,
              2000, 2500, 3150, 4000, 5000, 6300, 8000]


def read_txt2(path):
    rows = []
    with open(path, errors='ignore') as fh:
        for ln in fh:
            ln = ln.replace(';', ' ').replace('\t', ' ').strip()
            ln = ln.replace(',', '.') if '.' not in ln else ln.replace(',', ' ')
            pt = ln.split()
            try:
                rows.append((float(pt[0]), float(pt[1])))
            except (ValueError, IndexError):
                continue  # cabeçalho / linha inválida
    if len(rows) < 16:
        raise ValueError(f"Arquivo sem 2 colunas numéricas (tempo, tensão): {os.path.basename(path)}")
    return np.array(rows)


def classify_file(name):
    """Convenção de nome: campo (livre|free / reverb|rev), troca (troc|swap|inv), canal (mic1|p2|ch1...)."""
    n = os.path.splitext(name.lower())[0]
    if 'reverb' in n or 'rev' in n:
        fld = 'R'
    elif 'livre' in n or 'free' in n:
        fld = 'L'
    else:
        raise ValueError(f"Não identifiquei o campo (livre/reverberante) em «{name}».")
    cfg = 'S' if any(k in n for k in ('troc', 'swap', 'inv')) else 'D'
    m = re.search(r'(?:mic|ch|canal|p|c)[_\- ]?([12])(?!\d)', n)
    if not m:
        raise ValueError(f"Não identifiquei o canal (mic1/mic2, p1/p2, ch1/ch2) em «{name}».")
    return fld, cfg, int(m.group(1))


def add_pI(r):
    """Adiciona Lp, LI e o indicador ISO ΔpI = Lp − LI por banda de 1/3 de oitava."""
    f, fo = r['f'], np.asarray(r['f_oct'])
    pw = 10 ** (r['spl'] / 10) * (f[1] - f[0])
    lo, hi = fo / 2 ** (1 / 6), fo * 2 ** (1 / 6)
    r['Lp3'] = np.array([10 * np.log10(pw[(f >= a) & (f < b)].sum() + 1e-12) for a, b in zip(lo, hi)])
    r['LI3'] = np.asarray(r['Lw']) - 10 * np.log10(r['S'])
    r['dpI'] = r['Lp3'] - r['LI3']
    return r


def simple_measure(dl, fs, nfft, hc=None):
    n = min([nfft] + [x.shape[1] for x in dl])
    f, g11, g22, _ = AcousticProcessor._avg(dl, fs, n)
    df, corr = f[1] - f[0], False
    if hc is not None:
        h = np.interp(f, hc['f'], hc['Hc'].real) + 1j * np.interp(f, hc['f'], hc['Hc'].imag)
        h = np.where(np.abs(h) < 1e-6, 1.0, h)
        g22, corr = g22 / np.abs(h) ** 2, True
    f3 = np.array([c for c in THIRD_FULL if c * 2 ** (1 / 6) <= fs / 2])
    q = lambda g: 10 * np.log10(g / P0 ** 2 + 1e-30)
    b3 = lambda g: 10 * np.log10(AcousticProcessor._band(f, g * df, f3, 3, 'sum') / P0 ** 2 + 1e-12)
    tot = lambda g: 10 * np.log10(np.sum(g * df) / P0 ** 2 + 1e-12)
    return dict(f=f, g11=g11, g22=g22, psd1=q(g11), psd2=q(g22), spl1=q(g11 * df), spl2=q(g22 * df),
                f_third=f3, l3_1=b3(g11), l3_2=b3(g22), tot1=tot(g11), tot2=tot(g22), corr=corr)


# ---------------------------------------------------------------- gráficos Modo C
def _cm(c):
    r = c['res']
    return r, (r['f'] >= 20) & (r['f'] <= _fmax(c))


def pc_psd(ax, c):
    r, m = _cm(c)
    ax.semilogx(r['f'][m], r['psd1'][m], color=C1, lw=1.4, label='Mic 1')
    ax.semilogx(r['f'][m], r['psd2'][m], color=C2, lw=1.4, label='Mic 2' + (' (corr. Hc)' if r['corr'] else ''))
    top = max(r['psd1'][m].max(), r['psd2'][m].max())
    ax.set(ylim=(top - 90, top + 3), xlabel='Frequência (Hz)', ylabel='PSD (dB re 20 µPa²/Hz)', title='PSD — medição simples')


def pc_spl(ax, c):
    r, m = _cm(c)
    ax.semilogx(r['f'][m], r['spl1'][m], color=C1, lw=1.4, label='Mic 1')
    ax.semilogx(r['f'][m], r['spl2'][m], color=C2, lw=1.4, label='Mic 2')
    top = max(r['spl1'][m].max(), r['spl2'][m].max())
    ax.set(ylim=(top - 90, top + 3), xlabel='Frequência (Hz)', ylabel='SPL (dB re 20 µPa)', title='SPL em banda estreita')


def pc_third(ax, c):
    r = c['res']
    x = np.arange(len(r['f_third']))
    ax.plot(x, r['l3_1'], 'o-', color=C1, lw=1.4, ms=4, label='Mic 1')
    ax.plot(x, r['l3_2'], 's-', color=C2, lw=1.4, ms=4, label='Mic 2')
    top = max(np.max(r['l3_1']), np.max(r['l3_2']))
    ax.set_xticks(x)
    ax.set_xticklabels([f"{v:g}" for v in r['f_third']], rotation=60, fontsize=7)
    ax.set(ylim=(top - 60, top + 3), xlabel='Banda de 1/3 de oitava (Hz)', ylabel='SPL (dB re 20 µPa)',
           title=f"SPL em 1/3 de oitava — global: {r['tot1']:.1f} / {r['tot2']:.1f} dB")


# ---------------------------------------------------------------- gráficos Modo D
def pd_gain(ax, c):
    r, m = _cm(c)
    ax.semilogx(r['f'][m], r['gain_db'][m], color=C1, lw=1.4, label='Erro de ganho')
    ax.axhline(0, color=BORDER2, lw=.8)
    ax.set(xlabel='Frequência (Hz)', ylabel='|Hc| (dB)', title='Calibração cruzada — erro de ganho')


def pd_phase(ax, c):
    r, m = _cm(c)
    ax.semilogx(r['f'][m], r['phase_deg'][m], color=C2, lw=1.4, label='Erro de fase')
    ax.axhline(0, color=BORDER2, lw=.8)
    ax.set(xlabel='Frequência (Hz)', ylabel='∠Hc (graus)', title='Calibração cruzada — erro de fase')


def pd_coh(ax, c):
    r, m = _cm(c)
    ax.semilogx(r['f'][m], r['gamma2'][m], color=C3, lw=1.4, label='γ² (mín. D/S)')
    ax.axhline(0.9, ls='--', color=BAD, lw=1.2, label='γ² = 0,9')
    ax.set(ylim=(0, 1.05), xlabel='Frequência (Hz)', ylabel='γ²', title='Coerência')


# ---------------------------------------------------------------- gráficos Modo E (MATLAB)
def _cmp(ax, c, key, xkey='f'):
    for nm, col, lab in (('L', C1, 'Campo livre'), ('R', C2, 'Campo reverberante')):
        r = c['res'][nm]
        x, y = np.asarray(r[xkey]), np.asarray(r[key])
        m = (x >= 20) & (x <= _fmax(c))
        ax.semilogx(x[m], y[m], color=col, lw=1.3, marker='o' if xkey == 'f_oct' else None, ms=3, label=lab)
    ax.set_xlabel('Frequência (Hz)')


def pe_spl(ax, c):
    _cmp(ax, c, 'spl')
    ax.set(ylabel='dB re 20 µPa²/Hz', title='SPL')


def pe_int(ax, c):
    _cmp(ax, c, 'I_db')
    ax.set(ylabel='dB re 1 pW/m²', title='Intensidade sonora ativa')


def pe_coh(ax, c):
    _cmp(ax, c, 'gamma2')
    ax.axhline(0.9, ls='--', color=BAD, lw=1.0)
    ax.set(ylim=(0, 1.05), ylabel='γ²', title='Coerência')


def pe_phase(ax, c):
    _cmp(ax, c, 'phase')
    ax.set(ylim=(-185, 185), ylabel='Fase (graus)', title='Fase da CSD')


def pe_lw(ax, c):
    _cmp(ax, c, 'Lw', 'f_oct')
    ax.set(ylabel='Lw (dB re 1 pW)', title='Potência sonora por banda de 1/3 de oitava')


def pe_lp(ax, c):
    _cmp(ax, c, 'Lp3', 'f_oct')
    ax.set(ylabel='Lp (dB re 20 µPa)', title='Pressão sonora Lp (1/3 de oitava)')


def pe_li(ax, c):
    _cmp(ax, c, 'LI3', 'f_oct')
    ax.set(ylabel='LI (dB re 1 pW/m²)', title='Nível de intensidade LI (1/3 de oitava)')


def pe_dpi(ax, c):
    _cmp(ax, c, 'dpI', 'f_oct')
    ax.axhline(10, ls='--', color=BAD, lw=1.2, label='Limite indicativo (K = 10 dB)')
    ax.set(ylabel='ΔpI = Lp − LI (dB)', title='Indicador ISO ΔpI')


def pe_dlw(ax, c):
    L, R = c['res']['L'], c['res']['R']
    fo = np.asarray(L['f_oct'])
    n = min(len(fo), len(R['Lw']))
    x = np.arange(n)
    ax.bar(x, np.asarray(R['Lw'])[:n] - np.asarray(L['Lw'])[:n], width=0.7, color=ACC2, alpha=.9, label='Reverb. − Livre')
    ax.axhline(0, color=BORDER2, lw=.8)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{v:g}" for v in fo[:n]], rotation=60, fontsize=7)
    ax.set(xlabel='Banda de 1/3 de oitava (Hz)', ylabel='ΔLw (dB)', title='Diferença de potência sonora')


# integra as novas abas ao `draw()` original sem reescrevê-lo
_tab_specs_orig = tab_specs


def tab_specs(mode):
    ext = {'C': [("Medição Simples", 2, [pc_psd, pc_spl, pc_third])],
           'D': [("Calibração Cruzada", 2, [pd_gain, pd_phase, pd_coh])],
           'E': [("Livre vs Reverberante", 3, [pe_spl, pe_int, pe_coh, pe_phase, pe_lw,
                                               pe_lp, pe_li, pe_dpi, pe_dlw])]}
    return ext[mode] if mode in ext else _tab_specs_orig(mode)


# ---------------------------------------------------------------- janela
class MainWindowCompleta(MainWindow):
    def __init__(self):
        super().__init__()
        self.hc_cal = None
        self.stack.insertWidget(1, self.build_tab_ext())  # Aquisição(0) | Dados Externos(1) | Resultados(2)

    # ---- header: 3 abas + 2 novos modos
    def build_header(self):
        h = super().build_header()
        b1 = self.nav.button(1)
        b1.setText("Dados Externos")
        b2 = QPushButton("Resultados")
        b2.setObjectName("nav")
        b2.setCheckable(True)
        b2.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nav.addButton(b2, 2)
        lay = h.layout()
        lay.insertWidget(lay.indexOf(b1) + 1, b2)
        self.cb_mode.addItems(["Modo C: Medição Simples [Apenas Direta]",
                               "Modo D: Calibração Cruzada [Fase/Ganho]"])
        return h

    # ---- NI-DAQmx no drawer
    def build_drawer(self):
        super().build_drawer()
        if not HAS_DAQ:
            return
        self.ck_sim.setEnabled(True)
        try:
            from nidaqmx.system import System
            for dev in System.local().devices:
                ch = list(dev.ai_physical_chans.channel_names)
                if len(ch) >= 2:
                    self.cb_dev.addItem(f"NI:{dev.name}/ai0:1", None)
                    self.cb_dev.setItemData(self.cb_dev.count() - 1, ", ".join(ch),
                                            Qt.ItemDataRole.ToolTipRole)
        except Exception:
            pass
        self.cb_dev.currentIndexChanged.connect(lambda _=0: self.on_src())

    def use_mock(self):
        return self.ck_sim.isChecked() or not (HAS_SD or HAS_DAQ)

    def on_src(self):
        super().on_src()
        if not self.use_mock() and self.cb_dev.currentText().startswith("NI:"):
            self.lb_src.setText("● NI-DAQmx")
            self.lb_src.setStyleSheet(f"color:{OK};")

    # ---- modos
    def mode(self):
        return 'ABCD'[self.cb_mode.currentIndex()]

    def on_mode(self):
        super().on_mode()
        if self.mode() in 'CD':
            for w_ in (self.sp_l, self.sp_lc, self.sp_dr):
                w_.setEnabled(False)

    def _show_results(self, r, mode, p, items, status):
        self.res, self.res_mode = r, mode
        self.lb_status.setText(status)
        self.draw(dict(res=r, p=p, mode=mode))
        self.tx_diag.setHtml(diag_html(items))
        self.nav.button(2).setChecked(True)
        self.stack.fade_to(2)

    def run_proc(self):
        m = self.mode()
        if m in 'AB':
            super().run_proc()
            if self.stack.currentIndex() == 1:  # o original salta para o índice 1 (agora "Dados Externos")
                self.nav.button(2).setChecked(True)
                self.stack.fade_to(2)
            return
        D = [t for t in self.takes if t['k'] == 'D']
        S = [t for t in self.takes if t['k'] == 'S']
        if not D or (m == 'D' and not S):
            QMessageBox.warning(self, "Processamento",
                                "Modo C exige ≥1 tomada DIRETA." if m == 'C' else
                                "Modo D exige ≥1 tomada DIRETA e ≥1 TROCADA.")
            return
        s = self.sens()[:, None]
        p = self.params()
        p['fs'] = D[0]['fs']
        try:
            dl = [t['x'] / s for t in D]
            if m == 'C':
                r = simple_measure(dl, p['fs'], p['nfft'], self.hc_cal)
                it = [('info', f"SPL global: Mic 1 = {r['tot1']:.1f} dB | Mic 2 = {r['tot2']:.1f} dB."),
                      ('ok', "Mic 2 corrigido pelo fator Hc salvo (Modo D).") if r['corr'] else
                      ('info', "Sem Hc salvo: canais sem correção de ganho/fase. Execute o Modo D para calibrar.")]
                pr = noise_profile(r['f'], 0.5 * (r['g11'] + r['g22']), p['fs'])
                if pr:
                    it += profile_items(pr)
                self._show_results(r, 'C', p, it, f"SPL global: {r['tot1']:.1f} / {r['tot2']:.1f} dB"
                                   + ("  |  corrigido por Hc" if r['corr'] else ""))
            else:
                sl = [t['x'] / s for t in S]
                ex = compute_extras(dl, sl, p['fs'], p['nfft'])
                Hc = np.sqrt(ex['H1d'] * np.conj(ex['H1s']))  # Hc = sqrt(Hd·conj(Hs))
                gd = np.abs(ex['d12']) ** 2 / (ex['d11'] * ex['d22'] + 1e-30)
                gs = np.abs(ex['s12']) ** 2 / (ex['s11'] * ex['s22'] + 1e-30)
                r = dict(f=ex['f'], Hc=Hc, gain_db=20 * np.log10(np.abs(Hc) + 1e-12),
                         phase_deg=np.degrees(np.angle(Hc)), gamma2=np.clip(np.minimum(gd, gs), 0, 1))
                self.hc_cal = dict(f=ex['f'], Hc=Hc)
                b = (r['f'] >= 100) & (r['f'] <= min(4000.0, p['fs'] / 2))
                it = [('ok', f"Hc salvo (self.hc_cal) para corrigir medições simples (Modo C)."),
                      ('info', f"Erro máximo de ganho (100–4000 Hz): {np.max(np.abs(r['gain_db'][b])):.2f} dB; "
                               f"de fase: {np.max(np.abs(r['phase_deg'][b])):.1f}°.")]
                it += coherence_items(r['f'], r['gamma2'], 100, min(4000.0, p['fs'] / 2), "Coerência")
                self._show_results(r, 'D', p, it, f"Hc calibrado  |  ganho máx. {np.max(np.abs(r['gain_db'][b])):.2f} dB"
                                   f"  |  fase máx. {np.max(np.abs(r['phase_deg'][b])):.1f}°")
        except Exception as e:
            QMessageBox.critical(self, "Erro no processamento", str(e))

    # ---- aba Dados Externos
    def build_tab_ext(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(20, 18, 20, 12)
        v.setSpacing(16)
        c1, l1 = card("Opção 1 · Importar .txt avulsos (tempo, tensão)", shade=True)
        self.cb_ext_kind = QComboBox()
        self.cb_ext_kind.addItems(["Tomada DIRETA (D)", "Tomada TROCADA (S)"])
        l1.addWidget(self.cb_ext_kind)
        h1 = QLabel("Selecione 1 ou 2 arquivos: o 1º vira Mic 1 e o 2º Mic 2 (com 1 arquivo, o canal é duplicado). "
                    "Colunas: tempo (s) e tensão (V).")
        h1.setObjectName("hint")
        h1.setWordWrap(True)
        l1.addWidget(h1)
        l1.addWidget(btn("Importar arquivo(s) .txt…", self.imp_txt, "primary", 44))
        c2, l2 = card("Opção 2 · Pasta MATLAB — Campo Livre vs Campo Reverberante", shade=True)
        h2 = QLabel("10 arquivos .txt (tempo, tensão). Nomes devem indicar campo (livre/free · reverb/rev), "
                    "troca (troc/swap/inv; ausente = direta) e canal (mic1/mic2, p1/p2, ch1/ch2). "
                    "Usa as sensibilidades Mic 1 / Mic 2 da aba de Configurações.")
        h2.setObjectName("hint")
        h2.setWordWrap(True)
        l2.addWidget(h2)
        l2.addWidget(btn("Selecionar pasta e processar (Fahy/Chung)…", self.run_matlab, "primary", 44))
        self.lb_ext = QLabel("Aguardando importação")
        self.lb_ext.setObjectName("hint")
        l2.addWidget(self.lb_ext)
        v.addWidget(c1)
        v.addWidget(c2)
        v.addStretch(1)
        return w

    def imp_txt(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Importar .txt (tempo, tensão)", "", "Texto (*.txt)")
        if not paths:
            return
        try:
            a = [read_txt2(q) for q in paths[:2]]
        except Exception as e:
            QMessageBox.critical(self, "Importação", str(e))
            return
        k = 'D' if self.cb_ext_kind.currentIndex() == 0 else 'S'
        fs = int(round(1.0 / np.median(np.diff(a[0][:, 0]))))
        n = min(len(x) for x in a)
        v1 = a[0][:n, 1]
        v2 = a[1][:n, 1] if len(a) > 1 else v1.copy()
        self.cnt[k] += 1
        lab = f"{'Direta' if k == 'D' else 'Trocada'} #{self.cnt[k]} (ext{'' if len(a) > 1 else ', mono'})"
        self.takes.append({'k': k, 'x': np.vstack((v1, v2)), 'fs': fs, 'label': lab})
        it = QListWidgetItem(lab)
        it.setForeground(QColor(C1 if k == 'D' else C2))
        self.lst.addItem(it)
        self.lb_ext.setText(f"Importado: {lab} — fs ≈ {fs} Hz, {n} amostras")

    def run_matlab(self):
        d = QFileDialog.getExistingDirectory(self, "Pasta com os 10 arquivos .txt (MATLAB)")
        if not d:
            return
        try:
            files = sorted(x for x in os.listdir(d) if x.lower().endswith('.txt'))
            if len(files) != 10:
                raise ValueError(f"Esperados 10 arquivos .txt; encontrados {len(files)}.")
            g, fs = {}, None
            for fn in files:
                key = classify_file(fn)
                a = read_txt2(os.path.join(d, fn))
                if fs is None:
                    fs = 1.0 / np.median(np.diff(a[:, 0]))
                g.setdefault(key, []).append(a[:, 1])
            s = self.sens()[:, None]  # sp_s1 / sp_s2 individuais
            p = self.params()
            p['fs'] = int(round(fs))
            res = {}
            for fld in ('L', 'R'):
                lists = {}
                for cfg in ('D', 'S'):
                    c1_, c2_ = g.get((fld, cfg, 1)), g.get((fld, cfg, 2))
                    if not c1_ or not c2_:
                        raise ValueError(f"Faltam arquivos: campo={fld}, config={cfg} (precisa de mic1 e mic2).")
                    lists[cfg] = [np.vstack((u[:min(len(u), len(w_))], w_[:min(len(u), len(w_))])) / s
                                  for u, w_ in zip(c1_, c2_)]
                res[fld] = add_pI(self.proc.process_intensity(lists['D'], lists['S'], p))
            L, R = res['L'], res['R']
            it = [('info', f"Lw total — Campo livre: {L['Lw_total']:.1f} dB | Reverberante: {R['Lw_total']:.1f} dB "
                           f"(Δ = {R['Lw_total'] - L['Lw_total']:+.1f} dB)."),
                  ('info', f"ΔpI médio (100–5000 Hz) — livre: {np.nanmean(L['dpI'][(L['f_oct'] >= 100) & (L['f_oct'] <= 5000)]):.1f} dB | "
                           f"reverberante: {np.nanmean(R['dpI'][(R['f_oct'] >= 100) & (R['f_oct'] <= 5000)]):.1f} dB (limite indicativo 10 dB).")]
            it += coherence_items(L['f'], L['gamma2'], 20, min(8000.0, fs / 2), "Coerência (campo livre)")
            it += coherence_items(R['f'], R['gamma2'], 20, min(8000.0, fs / 2), "Coerência (campo reverberante)")
            self.lb_ext.setText(f"Pasta processada: {len(files)} arquivos, fs ≈ {p['fs']} Hz")
            self._show_results(res, 'E', p, it, f"Lw total: livre {L['Lw_total']:.1f} dB | reverb. {R['Lw_total']:.1f} dB")
        except Exception as e:
            QMessageBox.critical(self, "Dados externos", str(e))

    # ---- exportação C / D / E
    def export(self):
        if not self.res or self.res_mode not in ('C', 'D', 'E'):
            return super().export()
        path, _ = QFileDialog.getSaveFileName(self, "Exportar resultados", "resultados.csv", "CSV (*.csv)")
        if not path:
            return
        r = self.res
        with open(path, 'w', newline='') as fh:
            w = csv.writer(fh)
            if self.res_mode == 'C':
                w.writerow(['f_Hz', 'PSD1_dB', 'PSD2_dB', 'SPL_banda_estreita1_dB', 'SPL_banda_estreita2_dB'])
                w.writerows(np.column_stack([r['f'], r['psd1'], r['psd2'], r['spl1'], r['spl2']]).tolist())
                w.writerow([])
                w.writerow(['banda_1/3_Hz', 'SPL_Mic1_dB', 'SPL_Mic2_dB'])
                w.writerows(np.column_stack([r['f_third'], r['l3_1'], r['l3_2']]).tolist())
                w.writerow(['SPL_total_Mic1_dB', r['tot1']])
                w.writerow(['SPL_total_Mic2_dB', r['tot2']])
                w.writerow(['corrigido_por_Hc', int(r['corr'])])
            elif self.res_mode == 'D':
                w.writerow(['f_Hz', 'Re_Hc', 'Im_Hc', 'erro_ganho_dB', 'erro_fase_graus', 'gamma2'])
                w.writerows(np.column_stack([r['f'], r['Hc'].real, r['Hc'].imag, r['gain_db'],
                                             r['phase_deg'], r['gamma2']]).tolist())
            else:
                for nm, lab in (('L', 'campo_livre'), ('R', 'campo_reverberante')):
                    q = r[nm]
                    w.writerow([f'# {lab}'])
                    w.writerow(['f_Hz', 'SPL_dB', 'I_dB', 'gamma2', 'fase_graus'])
                    w.writerows(np.column_stack([q['f'], q['spl'], q['I_db'], q['gamma2'], q['phase']]).tolist())
                    w.writerow([])
                    w.writerow(['banda_1/3_Hz', 'Lw_dB', 'Lp_dB', 'LI_dB', 'deltapI_dB'])
                    w.writerows(np.column_stack([q['f_oct'], q['Lw'], q['Lp3'], q['LI3'], q['dpI']]).tolist())
                    w.writerow(['Lw_total_dB', q['Lw_total']])
                    w.writerow([])

if __name__ == "__main__":
    app = QApplication(sys.argv)
    apply_theme(app)
    win = MainWindowCompleta()
    win.show()
    sys.exit(app.exec())