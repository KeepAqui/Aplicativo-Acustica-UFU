"""Aba Aquisição: sessão (histórico), gravações da análise 9, tomadas livres (A/C/D) e monitor ao vivo."""
import threading
from datetime import datetime
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import QThread, QTimer, pyqtSignal
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                             QListWidget, QMessageBox, QScrollArea, QVBoxLayout, QWidget)

import tema
from nucleo import aquisicao, historico
from nucleo.analise9 import CONDICOES, nome_arquivo
from .widgets import BarraGravacao, Tarefa, ViewBoxReset, botao, card, dspin, linha, titulo

FPS_MONITOR = 15          # atualização máxima da tela do monitor
N_FFT_MON = 4096
N_TEMPO_MON = int(0.04 * aquisicao.FS_PADRAO)   # 40 ms de forma de onda


class Monitor(QThread):
    """Lê a placa de forma contínua (uma única tarefa NI; ela não permite 2 tarefas no mesmo canal: pare antes de
    gravar). Mantém uma janela rolante com os dados mais recentes; a interface só LÊ essa janela num timer, então
    nunca se forma fila de sinais mesmo que o desenho demore."""
    erro = pyqtSignal(str)
    N_BUF = 8192

    def __init__(self, dispositivo, simular, fs):
        super().__init__()
        self.dispositivo, self.simular, self.fs = dispositivo, simular, fs
        self._ativo = True
        self._lock = threading.Lock()
        self._buf = np.zeros((2, self.N_BUF))
        self._novo = False

    def run(self):
        try:
            for x in aquisicao.monitorar(lambda: not self._ativo, self.dispositivo, self.fs, self.simular):
                n = x.shape[1]
                with self._lock:
                    self._buf[:, :-n] = self._buf[:, n:]
                    self._buf[:, -n:] = x
                    self._novo = True
        except Exception as e:
            self.erro.emit(str(e))

    def parar(self):
        """Só sinaliza (não bloqueia); a thread sai sozinha em ≤ ~1 s e emite `finished`."""
        self._ativo = False

    def copiar(self):
        """Janela atual (2, N_BUF) se houver dado novo desde a última chamada; senão None."""
        with self._lock:
            if not self._novo:
                return None
            self._novo = False
            return self._buf.copy()


class AbaAquisicao(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.tarefa = None
        self.monitor = None
        self.buf = np.zeros((2, 8192))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(14)
        lay.addWidget(titulo("Aquisição", "Grave a sonda nas duas condições (normal e com os microfones trocados) "
                                          "e o microfone de referência. Cada sessão fica salva no histórico."))
        # corpo rolável: com janela baixa os cards não são espremidos (campos cortados)
        rolagem = QScrollArea()
        rolagem.setWidgetResizable(True)
        rolagem.setFrameShape(QFrame.Shape.NoFrame)
        conteudo = QWidget()
        conteudo.setMinimumSize(900, 820)
        corpo = QHBoxLayout(conteudo)
        corpo.setContentsMargins(0, 0, 6, 0)
        corpo.setSpacing(14)
        rolagem.setWidget(conteudo)
        lay.addWidget(rolagem, 1)
        esq, dire = QVBoxLayout(), QVBoxLayout()
        esq.setSpacing(14)
        dire.setSpacing(14)
        corpo.addLayout(esq, 5)
        corpo.addLayout(dire, 5)

        # ---------- sessão + hardware
        c1, l1 = card("Sessão e placa")
        self.ed_nome = QLineEdit(f"Medição {datetime.now():%d-%m}")
        l1.addWidget(linha("Nome da sessão", self.ed_nome))
        bl = QHBoxLayout()
        bl.addWidget(botao("Nova sessão", "primary", self.nova_sessao))
        bl.addWidget(botao("Usar sessão como base de dados", None, self.usar_como_base))
        l1.addLayout(bl)
        self.lb_sessao = QLabel("Nenhuma sessão ativa — será criada na primeira gravação.")
        self.lb_sessao.setObjectName("hint")
        self.lb_sessao.setWordWrap(True)
        l1.addWidget(self.lb_sessao)
        self.cb_dev = QComboBox()
        self.cb_dev.setEditable(True)
        devs = aquisicao.listar_dispositivos() or ["Dev1"]
        self.cb_dev.addItems(devs)
        self.cb_dev.setCurrentText(ctx.cfg.get("dispositivo", devs[0]))
        l1.addWidget(linha("Dispositivo NI", self.cb_dev))
        self.ck_sim = QCheckBox("Simular (sem placa NI)" + ("" if aquisicao.TEM_DAQ else " — nidaqmx não instalado"))
        self.ck_sim.setChecked(ctx.cfg.get("simular", False) or not aquisicao.TEM_DAQ)
        l1.addWidget(self.ck_sim)
        self.sp_dur = dspin(20, 1, 300, 0, 1, " s")
        l1.addWidget(linha("Duração sonda", self.sp_dur))
        self.sp_dur_ref = dspin(10, 1, 300, 0, 1, " s")
        l1.addWidget(linha("Duração referência", self.sp_dur_ref))
        esq.addWidget(c1)

        # ---------- análise 9
        c2, l2 = card("Gravações da análise 9", "c1 = ai0 · c2 = ai2 · fs = 16384 Hz · salvo em volts")
        g = QGridLayout()
        g.setSpacing(8)
        for j, t in enumerate(["", "Sonda normal\n(c1 + c2)", "Sonda trocada\n(c1s + c2s)", "Referência\n(c1)"]):
            lb = QLabel(t)
            lb.setObjectName("sub")
            g.addWidget(lb, 0, j)
        self.st = {}
        for i, cond in enumerate(CONDICOES, start=1):
            g.addWidget(QLabel(CONDICOES[cond]), i, 0)
            for j, (tipo, chaves) in enumerate((("normal", ("c1", "c2")), ("swap", ("c1s", "c2s")),
                                                 ("ref", ("ref",))), start=1):
                cel = QVBoxLayout()
                b = botao("●  Gravar", "rec", lambda _=False, c=cond, t=tipo: self.gravar(c, t))
                lb = QLabel("—")
                lb.setObjectName("hint")
                cel.addWidget(b)
                cel.addWidget(lb)
                g.addLayout(cel, i, j)
                self.st[(cond, tipo)] = (b, lb, chaves)
        l2.addLayout(g)
        self.barra = BarraGravacao()
        l2.addWidget(self.barra)
        self.lb_msg = QLabel("")
        self.lb_msg.setObjectName("hint")
        self.lb_msg.setWordWrap(True)
        l2.addWidget(self.lb_msg)
        esq.addWidget(c2)

        # ---------- tomadas livres
        c3, l3 = card("Tomadas livres (Modos A, C e D)", "Gravações curtas de 2 canais, em memória, para absorção, "
                                                        "medição simples e calibração cruzada.")
        self.sp_dur_t = dspin(5, 1, 120, 0, 1, " s")
        l3.addWidget(linha("Duração", self.sp_dur_t))
        bl3 = QHBoxLayout()
        bl3.addWidget(botao("●  Gravar DIRETA", "rec", lambda: self.gravar_take("D")))
        bl3.addWidget(botao("●  Gravar TROCADA", "rec", lambda: self.gravar_take("S")))
        l3.addLayout(bl3)
        self.lista = QListWidget()
        self.lista.setMaximumHeight(90)
        l3.addWidget(self.lista)
        esq.addWidget(c3)
        esq.addStretch(1)

        # ---------- monitor
        c4, l4 = card("Monitor ao vivo", "Visualize os dois canais antes de gravar (pare o monitor para gravar).")
        bm = QHBoxLayout()
        self.bt_mon = botao("▶  Iniciar monitoramento", "primary", self.alternar_monitor)
        bm.addWidget(self.bt_mon)
        self.lb_nivel = QLabel("")
        self.lb_nivel.setObjectName("sub")
        bm.addWidget(self.lb_nivel, 1)
        l4.addLayout(bm)
        # largura 1 + sem antialias = caminho rápido de desenho (largura > 1 com antialias era muito lento)
        self.pt = pg.PlotWidget(viewBox=ViewBoxReset())      # botão do scroll = restaurar vista
        self.pt.setLabel("left", "Tensão", "V")
        self.pt.setLabel("bottom", "Tempo", "ms")
        self.pt.showGrid(x=True, y=True, alpha=0.25)
        self.pt.addLegend(offset=(10, 10))
        self.ct = [self.pt.plot(pen=pg.mkPen(tema.P["CL"], width=1), name="c1", antialias=False),
                   self.pt.plot(pen=pg.mkPen(tema.P["CR"], width=1), name="c2", antialias=False)]
        self.pf = pg.PlotWidget(viewBox=ViewBoxReset(xrange=(0, 8000)))
        self.pf.setLabel("left", "Nível", "dB re 1 V")
        self.pf.setLabel("bottom", "Frequência", "Hz")
        self.pf.setXRange(0, 8000)
        self.pf.showGrid(x=True, y=True, alpha=0.25)
        self.cf = [self.pf.plot(pen=pg.mkPen(tema.P["CL"], width=1), antialias=False),
                   self.pf.plot(pen=pg.mkPen(tema.P["CR"], width=1), antialias=False)]
        # eixos e janela calculados uma vez (antes eram refeitos a cada bloco)
        self._t_ms = np.arange(N_TEMPO_MON) / aquisicao.FS_PADRAO * 1000
        self._f_hz = np.fft.rfftfreq(N_FFT_MON, 1 / aquisicao.FS_PADRAO)
        self._janela = np.hanning(N_FFT_MON)
        self._timer = QTimer(self)
        self._timer.setInterval(int(1000 / FPS_MONITOR))
        self._timer.timeout.connect(self._atualizar_monitor)
        l4.addWidget(self.pt, 1)
        l4.addWidget(self.pf, 1)
        dire.addWidget(c4, 1)

        ctx.takes_mudou.connect(self.atualizar_takes)
        self.atualizar_takes()

    # ------------------------------------------------------------ sessão
    def _cfg(self):
        c = self.ctx.cfg
        c["dispositivo"] = self.cb_dev.currentText().strip() or "Dev1"
        c["simular"] = self.ck_sim.isChecked()
        return c

    def nova_sessao(self):
        self.ctx.sessao = historico.criar_sessao(self.ed_nome.text() or "sessão", "aquisicao",
                                                 dispositivo=self._cfg()["dispositivo"])
        self.lb_sessao.setText(f"Sessão ativa: {self.ctx.sessao.name}")
        self._status_arquivos()
        self.ctx.historico_mudou.emit()

    def _garantir_sessao(self):
        if self.ctx.sessao is None or not Path(self.ctx.sessao).is_dir():
            self.nova_sessao()
        return self.ctx.sessao

    def usar_como_base(self):
        if self.ctx.sessao is None:
            QMessageBox.information(self, "Sessão", "Grave algo ou crie uma sessão primeiro.")
            return
        meta = historico.ler_meta(self.ctx.sessao) or {}
        self.ctx.definir_base(self.ctx.sessao, meta.get("nome"), lembrar=False)

    def _status_arquivos(self):
        s = self.ctx.sessao
        for (cond, tipo), (b, lb, chaves) in self.st.items():
            ok = s is not None and all((Path(s) / nome_arquivo(cond, k)).is_file() for k in chaves)
            lb.setText("✔ gravado" if ok else "—")
            lb.setStyleSheet(f"color:{tema.P['OK'] if ok else tema.P['MUTED']}; background:transparent;")

    # ------------------------------------------------------------ gravação
    def _ocupado(self, ocupado):
        for b, _, _ in self.st.values():
            b.setEnabled(not ocupado)

    def _parar_monitor(self):
        """Para o monitor e ESPERA ele liberar a placa (necessário antes de gravar). False se não parou."""
        m = self.monitor
        if m is None:
            return True
        m.parar()
        if m.wait(4000):
            self._monitor_encerrado(m)
            return True
        QMessageBox.warning(self, "Monitor", "O monitor não liberou a placa a tempo. Tente de novo em instantes.")
        return False

    def gravar(self, cond, tipo):
        if not self._parar_monitor():
            return
        if tipo == "swap":
            r = QMessageBox.information(self, "Troca de microfones",
                                        "Troque a POSIÇÃO dos dois microfones da sonda antes de gravar.",
                                        QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel)
            if r != QMessageBox.StandardButton.Ok:
                return
        sessao = self._garantir_sessao()
        b, lb, chaves = self.st[(cond, tipo)]
        destinos = [Path(sessao) / nome_arquivo(cond, k) for k in chaves]
        if any(p.exists() for p in destinos) and QMessageBox.question(
                self, "Sobrescrever?", "Já existe gravação para esta célula. Regravar?"
        ) != QMessageBox.StandardButton.Yes:
            return
        cfg = self._cfg()
        canais = ["c1"] if tipo == "ref" else ["c1", "c2"]
        dur = self.sp_dur_ref.value() if tipo == "ref" else self.sp_dur.value()
        self._ocupado(True)
        self.barra.iniciar(dur)
        self.lb_msg.setText(f"Gravando {CONDICOES[cond]} · {tipo} ({dur:.0f} s)…")

        def fn():
            t, sinais = aquisicao.adquirir(canais, dur, cfg["dispositivo"], simular=cfg["simular"])
            for p, s in zip(destinos, sinais):
                aquisicao.salvar_txt(p, t, s, "  " if tipo != "ref" else "\t")
            return (cond, tipo)

        self.tarefa = Tarefa(fn, self)
        self.tarefa.pronto.connect(self._gravou)
        self.tarefa.erro.connect(self._erro)
        self.tarefa.start()

    def _gravou(self, _):
        self.barra.parar(True)
        self._ocupado(False)
        self.lb_msg.setText("Gravação concluída e salva na sessão.")
        self._status_arquivos()
        self.ctx.definir_base(self.ctx.sessao, (historico.ler_meta(self.ctx.sessao) or {}).get("nome"),
                              lembrar=False)
        self.ctx.historico_mudou.emit()

    def _erro(self, txt):
        self.barra.parar(False)
        self._ocupado(False)
        self.lb_msg.setText("Falha na aquisição.")
        QMessageBox.critical(self, "Falha na aquisição", txt)

    # ------------------------------------------------------------ tomadas livres
    def gravar_take(self, kind):
        if not self._parar_monitor():
            return
        cfg = self._cfg()
        dur = self.sp_dur_t.value()
        self._ocupado(True)
        self.barra.iniciar(dur)
        self.lb_msg.setText(f"Gravando tomada {'DIRETA' if kind == 'D' else 'TROCADA'} ({dur:.0f} s)…")

        def fn():
            _, s = aquisicao.adquirir(["c1", "c2"], dur, cfg["dispositivo"], simular=cfg["simular"])
            return kind, np.vstack(s)

        self.tarefa = Tarefa(fn, self)
        self.tarefa.pronto.connect(self._take_ok)
        self.tarefa.erro.connect(self._erro)
        self.tarefa.start()

    def _take_ok(self, r):
        kind, x = r
        self.barra.parar(True)
        self._ocupado(False)
        self.lb_msg.setText("Tomada gravada.")
        self.ctx.takes.append(dict(k=kind, x=x, fs=aquisicao.FS_PADRAO,
                                   label=f"{'DIRETA' if kind == 'D' else 'TROCADA'} · {datetime.now():%H:%M:%S}"))
        self.ctx.takes_mudou.emit()

    def atualizar_takes(self):
        self.lista.clear()
        for i, t in enumerate(self.ctx.takes):
            self.lista.addItem(f"{i + 1}. {t['label']} — {t['x'].shape[1] / t['fs']:.1f} s")

    # ------------------------------------------------------------ monitor
    def alternar_monitor(self):
        if self.monitor:
            # parada assíncrona: a interface não trava; o botão volta quando a thread terminar (finished)
            self.monitor.parar()
            self.bt_mon.setEnabled(False)
            self.bt_mon.setText("Parando…")
            return
        cfg = self._cfg()
        m = Monitor(cfg["dispositivo"], cfg["simular"], aquisicao.FS_PADRAO)
        m.erro.connect(self._erro_monitor)
        m.finished.connect(lambda m=m: self._monitor_encerrado(m))
        self.monitor = m
        m.start()
        self._timer.start()
        self.bt_mon.setText("■  Parar monitoramento")

    def _monitor_encerrado(self, m):
        """Limpeza quando a thread do monitor terminou (parada normal ou erro)."""
        if m is not self.monitor:
            return
        self.monitor = None
        self._timer.stop()
        self.bt_mon.setEnabled(True)
        self.bt_mon.setText("▶  Iniciar monitoramento")

    def _erro_monitor(self, txt):
        QMessageBox.critical(self, "Monitor", txt)   # a thread já terminou; `finished` faz a limpeza

    def _atualizar_monitor(self):
        """Chamado pelo timer (≤ FPS_MONITOR/s): desenha a janela mais recente; pula se a aba está oculta."""
        m = self.monitor
        if m is None or not self.isVisible():
            return
        buf = m.copiar()
        if buf is None:
            return
        rms = []
        for i in range(2):
            seg = buf[i, -N_TEMPO_MON:]
            self.ct[i].setData(self._t_ms, seg)
            y = buf[i, -N_FFT_MON:]
            X = np.abs(np.fft.rfft((y - y.mean()) * self._janela)) * 2 / self._janela.sum()
            self.cf[i].setData(self._f_hz, 20 * np.log10(X + 1e-9))
            rms.append(np.sqrt(np.mean((seg - seg.mean()) ** 2)))
        s1, s2 = self.ctx.cfg["sens1"], self.ctx.cfg["sens2"]
        self.lb_nivel.setText(f"c1: {rms[0] * 1000:.1f} mV ({20 * np.log10(max(rms[0] * s1, 1e-12) / 20e-6):.0f} dB) · "
                              f"c2: {rms[1] * 1000:.1f} mV ({20 * np.log10(max(rms[1] * s2, 1e-12) / 20e-6):.0f} dB)")

    def parar_tudo(self):
        m = self.monitor
        if m:
            m.parar()
            m.wait(4000)
            self._monitor_encerrado(m)
        if self.tarefa and self.tarefa.isRunning():
            self.tarefa.wait(15000)
