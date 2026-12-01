"""Sonda de Intensidade Sonora — front end (PyQt6). Execute:  python app.py"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # imports `nucleo`, `ui`, `tema` de qualquer pasta

import matplotlib
matplotlib.use("QtAgg")
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton,
                             QStackedWidget, QVBoxLayout, QWidget)

import tema
from nucleo import config as cfgmod
from ui.aba_aquisicao import AbaAquisicao
from ui.aba_calibracao import AbaCalibracao
from ui.aba_dados import AbaDados
from ui.aba_historico import AbaHistorico
from ui.aba_resultados import AbaResultados
from ui.widgets import Contexto

ABAS = [("●  Aquisição", AbaAquisicao), ("◎  Calibração", AbaCalibracao), ("▤  Base de dados", AbaDados),
        ("▦  Resultados", AbaResultados), ("◷  Histórico", AbaHistorico)]


class MainWindow(QMainWindow):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.setWindowTitle("Sonda de Intensidade Sonora · UFU")
        self.resize(1480, 900)
        self.setMinimumSize(1100, 700)
        self._montar()
        ctx.config_mudou.connect(self._barra)
        ctx.base_mudou.connect(self._barra)
        ctx.resultado_pronto.connect(lambda: self.ir(3))

    def _montar(self):
        ctx = self.ctx
        raiz = QWidget()
        h = QHBoxLayout(raiz)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)

        # ---------- barra lateral
        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(224)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(14, 18, 14, 14)
        sl.setSpacing(4)
        logo = QLabel("◉ Sonda de Intensidade")
        logo.setObjectName("logo")
        sub = QLabel("Acústica · UFU · método p-p")
        sub.setObjectName("sub")
        sl.addWidget(logo)
        sl.addWidget(sub)
        sl.addSpacing(18)
        self.grupo = QButtonGroup(self)
        self.grupo.setExclusive(True)
        self.stack = QStackedWidget()
        self.abas = []
        for i, (nome, cls) in enumerate(ABAS):
            b = QPushButton(nome)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            self.grupo.addButton(b, i)
            sl.addWidget(b)
            aba = cls(ctx)
            self.abas.append(aba)
            self.stack.addWidget(aba)
        self.grupo.idClicked.connect(self.ir)
        sl.addStretch(1)
        self.bt_tema = QPushButton("☾  Tema claro" if tema.NOME == "escuro" else "☀  Tema escuro")
        self.bt_tema.setObjectName("flat")
        self.bt_tema.clicked.connect(self.alternar_tema)
        sl.addWidget(self.bt_tema)
        h.addWidget(side)

        # ---------- conteúdo
        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        topo = QFrame()
        topo.setObjectName("topbar")
        tl = QHBoxLayout(topo)
        tl.setContentsMargins(24, 8, 24, 8)
        self.lb_barra = QLabel()
        self.lb_barra.setObjectName("sub")
        tl.addWidget(self.lb_barra)
        tl.addStretch(1)
        col.addWidget(topo)
        col.addWidget(self.stack, 1)
        h.addLayout(col, 1)
        self.setCentralWidget(raiz)
        self.grupo.button(0).setChecked(True)
        self._barra()

    def ir(self, i):
        self.grupo.button(i).setChecked(True)
        self.stack.setCurrentIndex(i)

    def _barra(self):
        c = self.ctx
        base = f"{c.base_nome}" if c.base_pasta else "nenhuma"
        self.lb_barra.setText(f"Base de dados: {base}   ·   sens1 = {c.cfg['sens1']:.4f} Pa/V   ·   "
                              f"sens2 = {c.cfg['sens2']:.4f} Pa/V   ·   d = {c.cfg['d'] * 1000:.0f} mm")

    def alternar_tema(self):
        novo = "claro" if tema.NOME == "escuro" else "escuro"
        self.ctx.cfg["tema"] = novo
        self.ctx.salvar_cfg()
        atual = self.stack.currentIndex()
        for a in self.abas:
            if hasattr(a, "parar_tudo"):
                a.parar_tudo()
        tema.aplicar(QApplication.instance(), novo)
        self._montar()                      # reconstrói as abas (gráficos usam as novas cores)
        self.ir(atual)
        for a in self.abas:
            if hasattr(a, "desenhar"):
                a.desenhar()

    def closeEvent(self, e):
        for a in self.abas:
            if hasattr(a, "parar_tudo"):
                a.parar_tudo()
        self.ctx.salvar_cfg()
        super().closeEvent(e)


def main():
    app = QApplication(sys.argv)
    ctx = Contexto()
    tema.aplicar(app, ctx.cfg.get("tema", "escuro"))
    pb = Path(ctx.cfg["pasta_base"])
    if pb.is_dir():
        ctx.definir_base(pb, "dados (projeto)" if pb == cfgmod.PASTA_DADOS_PADRAO else pb.name, lembrar=False)
    w = MainWindow(ctx)
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
