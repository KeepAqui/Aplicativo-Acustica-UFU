"""Aba dedicada à calibração: adquire calibrador (01) e calcula a sensibilidade (02 / calibra_mic)."""
from pathlib import Path

import numpy as np
from PyQt6.QtWidgets import (QComboBox, QFileDialog, QGridLayout, QHBoxLayout, QLabel, QMessageBox, QVBoxLayout,
                             QWidget)

import tema
from nucleo import aquisicao, config as cfgmod
from nucleo.calibracao import calcular_sensibilidade, espectro_calibrador
from nucleo.comum import carregar_txt
from .widgets import (BarraGravacao, PlotTab, Tarefa, botao, card, dspin, linha, titulo, valor_card)

PASTA_CAL = cfgmod.RAIZ_APP / "calibracao"


def _fig_cal(canal, v, fs):
    def tempo(ax, _):
        n = int(0.02 * fs)
        ax.plot(np.arange(n) / fs * 1000, v[:n], color=tema.P["CL"])
        ax.set(xlabel="Tempo [ms]", ylabel="Tensão [V]", title=f"Calibrador — {canal} (20 ms)")

    def espec(ax, _):
        f, X, fp = espectro_calibrador(v, fs)
        ax.semilogy(f, X + 1e-12, color=tema.P["CR"])
        ax.set(xlim=(0, 4000), xlabel="Frequência [Hz]", ylabel="Amplitude [V]",
               title=f"Espectro — pico em {fp:.0f} Hz")
    return [tempo, espec]


class AbaCalibracao(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.res = {}                  # canal -> dict(calcular_sensibilidade)
        self.tarefa = None
        self.plot = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(14)
        lay.addWidget(titulo("Calibração dos microfones",
                             "Grave o calibrador (114 dB, 1 kHz) em cada canal e calcule a sensibilidade em Pa/V. "
                             "A aquisição grava em volts; a conversão para Pa acontece só na análise."))

        topo = QHBoxLayout()
        topo.setSpacing(14)
        lay.addLayout(topo)

        # ---------------- 1. gravar
        c1, l1 = card("1 · Adquirir calibrador", "Equivale a 01_adquire_calibrador.py. Salva "
                      "calibracao/X114_c1.txt ou X114_c2.txt.")
        self.cb_canal = QComboBox()
        self.cb_canal.addItems(["c1", "c2"])
        l1.addWidget(linha("Canal (c1 = ai0, c2 = ai2)", self.cb_canal))
        self.sp_dur = dspin(10, 1, 120, 0, 1, " s")
        l1.addWidget(linha("Duração", self.sp_dur))
        self.sp_nivel = dspin(114.0, 80, 140, 1, 1, " dB")
        l1.addWidget(linha("Nível do calibrador", self.sp_nivel))
        self.barra = BarraGravacao()
        l1.addWidget(self.barra)
        self.bt_gravar = botao("●  Gravar calibrador", "rec", self.gravar)
        l1.addWidget(self.bt_gravar)
        l1.addStretch(1)
        topo.addWidget(c1, 1)

        # ---------------- 2. calcular
        c2, l2 = card("2 · Calcular sensibilidade", "Equivale a 02_calibra_mic.py / calibra_mic.m: "
                      "fator = p_rms_ref / rms(volts).")
        g = QGridLayout()
        g.setSpacing(10)
        self.v = {}
        for j, canal in enumerate(("c1", "c2")):
            fr_s, lb_s = valor_card(f"{canal} · sensibilidade (Pa/V)")
            fr_n, lb_n = valor_card(f"{canal} · nível recalculado (dB)")
            self.v[canal] = (lb_s, lb_n)
            g.addWidget(fr_s, j, 0)
            g.addWidget(fr_n, j, 1)
        l2.addLayout(g)
        bl = QHBoxLayout()
        bl.addWidget(botao("Calcular c1", None, lambda: self.calcular("c1")))
        bl.addWidget(botao("Calcular c2", None, lambda: self.calcular("c2")))
        bl.addWidget(botao("Arquivo…", None, self.calcular_arquivo, "Escolher outro X114 qualquer"))
        l2.addLayout(bl)
        self.lb_fonte = QLabel("Fonte: gravação em calibracao/, senão X114_cN.txt da base de dados ativa.")
        self.lb_fonte.setObjectName("hint")
        self.lb_fonte.setWordWrap(True)
        l2.addWidget(self.lb_fonte)
        self.bt_aplicar = botao("Aplicar nas sensibilidades da análise", "primary", self.aplicar)
        self.bt_aplicar.setEnabled(False)
        l2.addWidget(self.bt_aplicar)
        self.lb_atual = QLabel()
        self.lb_atual.setObjectName("sub")
        l2.addWidget(self.lb_atual)
        topo.addWidget(c2, 1)

        # ---------------- gráficos
        self.cx, lx = card("Conferência do sinal")
        self.area = QVBoxLayout()
        lx.addLayout(self.area)
        self.vazio = QLabel("Grave ou escolha um X114 para ver a forma de onda e o espectro.")
        self.vazio.setObjectName("hint")
        self.area.addWidget(self.vazio)
        lay.addWidget(self.cx, 1)

        ctx.config_mudou.connect(self.atualiza_atual)
        self.atualiza_atual()

    # --------------------------------------------------------------
    def atualiza_atual(self):
        c = self.ctx.cfg
        self.lb_atual.setText(f"Em uso: sens1 = {c['sens1']:.4f} Pa/V · sens2 = {c['sens2']:.4f} Pa/V")

    def _msg(self, txt):
        QMessageBox.warning(self, "Calibração", txt)

    def gravar(self):
        canal = self.cb_canal.currentText()
        cfg = self.ctx.cfg
        PASTA_CAL.mkdir(exist_ok=True)
        dest = PASTA_CAL / f"X114_{canal}.txt"
        if dest.exists() and QMessageBox.question(self, "Sobrescrever?", f"{dest.name} já existe. Regravar?"
                                                  ) != QMessageBox.StandardButton.Yes:
            return
        dur = self.sp_dur.value()
        self.bt_gravar.setEnabled(False)
        self.barra.iniciar(dur)

        def fn():
            t, (s,) = aquisicao.adquirir([canal], dur, cfg["dispositivo"], simular=cfg["simular"], tipo="calibrador")
            aquisicao.salvar_txt(dest, t, s)
            return canal

        self.tarefa = Tarefa(fn, self)
        self.tarefa.pronto.connect(self._gravou)
        self.tarefa.erro.connect(self._erro)
        self.tarefa.start()

    def _gravou(self, canal):
        self.barra.parar(True)
        self.bt_gravar.setEnabled(True)
        self.calcular(canal)

    def _erro(self, txt):
        self.barra.parar(False)
        self.bt_gravar.setEnabled(True)
        QMessageBox.critical(self, "Falha na aquisição", txt)

    def _arquivo(self, canal):
        for p in (PASTA_CAL / f"X114_{canal}.txt",
                  (self.ctx.base_pasta or Path()) / f"X114_{canal}.txt"):
            if p.is_file():
                return p
        return None

    def calcular(self, canal):
        p = self._arquivo(canal)
        if not p:
            self._msg(f"X114_{canal}.txt não encontrado em calibracao/ nem na base de dados ativa.\n"
                      "Grave o calibrador ou use «Arquivo…».")
            return
        self._calcular_de(canal, p)

    def calcular_arquivo(self):
        arq, _ = QFileDialog.getOpenFileName(self, "Arquivo do calibrador", str(self.ctx.base_pasta or ""),
                                             "Texto (*.txt)")
        if arq:
            self._calcular_de(self.cb_canal.currentText(), Path(arq))

    def _calcular_de(self, canal, p):
        try:
            m = carregar_txt(p)
            fs = 1 / float(np.median(np.diff(m[:, 0])))
            r = calcular_sensibilidade(m[:, 1], self.sp_nivel.value())
        except Exception as e:
            self._msg(f"Não foi possível calcular: {e}")
            return
        self.res[canal] = r
        self.v[canal][0].setText(f"{r['fator']:.4f}")
        self.v[canal][1].setText(f"{r['nivel_recalc']:.2f}")
        self.lb_fonte.setText(f"{canal}: {p}")
        self.bt_aplicar.setEnabled(True)
        if self.plot:
            self.plot.setParent(None)
        self.vazio.hide()
        self.plot = PlotTab(_fig_cal(canal, m[:, 1] - m[:, 1].mean(), fs), None, ncols=2)
        self.area.addWidget(self.plot)

    def aplicar(self):
        for canal, chave in (("c1", "sens1"), ("c2", "sens2")):
            if canal in self.res:
                self.ctx.cfg[chave] = round(self.res[canal]["fator"], 4)
        self.ctx.salvar_cfg()
        self.ctx.config_mudou.emit()
        QMessageBox.information(self, "Calibração", "Sensibilidades aplicadas e salvas.\n"
                                f"sens1 = {self.ctx.cfg['sens1']} Pa/V · sens2 = {self.ctx.cfg['sens2']} Pa/V")

    def atualizar_tema(self):
        pass
