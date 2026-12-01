"""Widgets compartilhados: cards, PlotTab (matplotlib embutido), tarefas em thread e contexto global."""
import traceback
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure
from PyQt6.QtCore import QObject, QThread, QTimer, pyqtSignal
from PyQt6.QtWidgets import (QDoubleSpinBox, QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton, QSpinBox,
                             QVBoxLayout, QWidget)

import tema
from nucleo import config as cfgmod
from nucleo.dados import mapear_pasta


class Contexto(QObject):
    """Estado compartilhado entre as abas."""
    config_mudou = pyqtSignal()       # sensibilidades, d, nfft...
    base_mudou = pyqtSignal()         # base de dados ativa
    takes_mudou = pyqtSignal()        # tomadas livres (modos A/C/D)
    historico_mudou = pyqtSignal()
    resultado_pronto = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.cfg = cfgmod.carregar()
        self.base_pasta = None        # Path da base ativa
        self.base_nome = ""
        self.base_mapa = {}
        self.sessao = None            # Path da sessão de aquisição atual (histórico)
        self.takes = []               # [{'k': 'D'|'S', 'x': 2×N volts, 'fs', 'label'}]
        self.hc_cal = None            # resultado do Modo D usado no Modo C
        self.resultado = None         # último resultado do Modo B
        self.resultado_nome = ""
        self.ultimo = None            # (modo, resultado) da aba Resultados (sobrevive à troca de tema)

    def salvar_cfg(self):
        cfgmod.salvar(self.cfg)

    def definir_base(self, pasta, nome=None, lembrar=True):
        """Define a base de dados ativa (qualquer pasta com os .txt) e remapeia os arquivos."""
        self.base_pasta = Path(pasta)
        self.base_nome = nome or self.base_pasta.name
        self.base_mapa = mapear_pasta(self.base_pasta)
        if lembrar:
            self.cfg["pasta_base"] = str(self.base_pasta)
            self.salvar_cfg()
        self.base_mudou.emit()


def titulo(texto, sub=None):
    box = QWidget()
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(2)
    h = QLabel(texto)
    h.setObjectName("h1")
    lay.addWidget(h)
    if sub:
        s = QLabel(sub)
        s.setObjectName("sub")
        s.setWordWrap(True)
        lay.addWidget(s)
    return box


def card(titulo_txt=None, sub=None):
    """Retorna (frame, layout vertical)."""
    fr = QFrame()
    fr.setObjectName("card")
    lay = QVBoxLayout(fr)
    lay.setContentsMargins(16, 14, 16, 16)
    lay.setSpacing(10)
    if titulo_txt:
        h = QLabel(titulo_txt)
        h.setObjectName("h2")
        lay.addWidget(h)
    if sub:
        s = QLabel(sub)
        s.setObjectName("hint")
        s.setWordWrap(True)
        lay.addWidget(s)
    return fr, lay


def linha(rotulo, widget, dica=None):
    w = QWidget()
    w.setObjectName("transp")
    lay = QHBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lb = QLabel(rotulo)
    lb.setObjectName("sub")
    lay.addWidget(lb, 1)
    lay.addWidget(widget, 1)
    if dica:
        w.setToolTip(dica)
    return w


def dspin(v, lo, hi, dec=4, passo=None, suf=""):
    s = QDoubleSpinBox()
    s.setDecimals(dec)
    s.setRange(lo, hi)
    s.setValue(v)
    if passo:
        s.setSingleStep(passo)
    if suf:
        s.setSuffix(suf)
    s.setKeyboardTracking(False)
    return s


def ispin(v, lo, hi, suf=""):
    s = QSpinBox()
    s.setRange(lo, hi)
    s.setValue(v)
    if suf:
        s.setSuffix(suf)
    return s


def botao(texto, nome=None, slot=None, dica=None):
    b = QPushButton(texto)
    if nome:
        b.setObjectName(nome)
    if slot:
        b.clicked.connect(slot)
    if dica:
        b.setToolTip(dica)
    return b


def valor_card(rotulo, valor="—"):
    """Mini-card com um número em destaque. Retorna (frame, QLabel do valor)."""
    fr = QFrame()
    fr.setObjectName("chip")
    lay = QVBoxLayout(fr)
    lay.setContentsMargins(12, 8, 12, 8)
    lay.setSpacing(0)
    a = QLabel(rotulo)
    a.setObjectName("sub")
    v = QLabel(valor)
    v.setObjectName("valor")
    lay.addWidget(a)
    lay.addWidget(v)
    return fr, v


class PlotTab(QWidget):
    """Figura matplotlib embutida com a barra de ferramentas (zoom, salvar...)."""

    def __init__(self, fns, ctx, ncols=1, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(2)
        self.fig = Figure(layout="constrained")
        self.canvas = FigureCanvasQTAgg(self.fig)
        lay.addWidget(NavigationToolbar2QT(self.canvas, self))
        lay.addWidget(self.canvas, 1)
        n = len(fns)
        ncols = max(1, min(ncols, n))
        nrows = int(np.ceil(n / ncols))
        for i, fn in enumerate(fns):
            ax = self.fig.add_subplot(nrows, ncols, i + 1)
            try:
                fn(ax, ctx)
            except Exception as e:  # um gráfico com erro não derruba os outros
                ax.text(0.5, 0.5, f"Erro: {e}", ha="center", va="center", transform=ax.transAxes,
                        color=tema.P["BAD"], wrap=True)
        self.canvas.draw_idle()


class BarraGravacao(QProgressBar):
    """Barra que enche em `seg` segundos (a leitura da placa é bloqueante, sem progresso real)."""

    def __init__(self):
        super().__init__()
        self.setRange(0, 1000)
        self.setValue(0)
        self.setFormat("")
        self._t = QTimer(self)
        self._t.setInterval(100)
        self._t.timeout.connect(self._tick)
        self._total = 1.0
        self._dec = 0.0

    def iniciar(self, seg):
        self._total, self._dec = max(seg, 0.1), 0.0
        self.setValue(0)
        self._t.start()

    def parar(self, completo=True):
        self._t.stop()
        self.setValue(1000 if completo else 0)

    def _tick(self):
        self._dec += 0.1
        self.setValue(int(min(self._dec / self._total, 0.99) * 1000))


class Tarefa(QThread):
    """Executa `fn()` em thread; emite `pronto(resultado)` ou `erro(texto)`."""
    pronto = pyqtSignal(object)
    erro = pyqtSignal(str)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self._fn = fn

    def run(self):
        try:
            self.pronto.emit(self._fn())
        except Exception as e:
            self.erro.emit(f"{e}\n\n{traceback.format_exc(limit=3)}")
