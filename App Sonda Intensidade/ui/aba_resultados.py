"""Aba Resultados: Modo B (face to face = análise 9) e Modos A, C e D, com gráficos embutidos."""
import csv
from pathlib import Path

import numpy as np
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                             QMessageBox, QStackedWidget, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout,
                             QWidget)

import tema
from nucleo import analise9, historico, modos_extras
from nucleo.analise9 import CONDICOES, FC_NOMINAL
from nucleo.dados import completo, detectar_espacador, tem_algo
from . import graficos
from .widgets import PlotTab, Tarefa, botao, card, dspin, ispin, linha, titulo, valor_card

MODOS = [("B", "B · Face to face — análise 9"), ("A", "A · Absorção in situ"),
         ("C", "C · Medição simples"), ("D", "D · Calibração cruzada")]


class AbaResultados(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.tarefa = None
        self.ultimo = None              # (modo, resultado) para exportar/redesenhar
        self.ref_curve = None
        lay = QHBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(16)

        # ===================== painel esquerdo
        esq = QVBoxLayout()
        esq.setSpacing(12)
        esq.addWidget(titulo("Resultados"))
        cm, lm = card("Modo de análise")
        self.cb_modo = QComboBox()
        for k, t in MODOS:
            self.cb_modo.addItem(t, k)
        self.cb_modo.currentIndexChanged.connect(self._modo)
        lm.addWidget(self.cb_modo)
        self.lb_fonte = QLabel("")
        self.lb_fonte.setObjectName("hint")
        self.lb_fonte.setWordWrap(True)
        lm.addWidget(self.lb_fonte)
        esq.addWidget(cm)

        cp, lp = card("Parâmetros")
        c = ctx.cfg
        self.sp_s1 = dspin(c["sens1"], 0.01, 1000, 4, 0.01, " Pa/V")
        self.sp_s2 = dspin(c["sens2"], 0.01, 1000, 4, 0.01, " Pa/V")
        self.sp_nfft = QComboBox()
        for n in (1024, 2048, 4096, 8192, 16384):
            self.sp_nfft.addItem(str(n), n)
        self.sp_nfft.setCurrentText(str(c["nfft"]))
        lp.addWidget(linha("Sensibilidade c1", self.sp_s1))
        lp.addWidget(linha("Sensibilidade c2", self.sp_s2))
        lp.addWidget(linha("NFFT", self.sp_nfft))
        self.pilha = QStackedWidget()
        self.pilha.setObjectName("transp")
        lp.addWidget(self.pilha)
        # --- B
        wb = QWidget()
        wb.setObjectName("transp")
        lb = QVBoxLayout(wb)
        lb.setContentsMargins(0, 0, 0, 0)
        self.sp_d = dspin(c["d"], 0.001, 0.2, 4, 0.001, " m")
        self.sp_fmin = dspin(c["fmin"], 1, 1000, 0, 10, " Hz")
        self.sp_fmax = dspin(c["fmax"], 100, 8000, 0, 100, " Hz")
        lb.addWidget(linha("Espaçamento d", self.sp_d))
        lb.addWidget(linha("Banda global — mín.", self.sp_fmin))
        lb.addWidget(linha("Banda global — máx.", self.sp_fmax))
        self.ck_hist = QCheckBox("Registrar no histórico")
        self.ck_hist.setChecked(True)
        self.ck_copia = QCheckBox("Copiar os .txt (bases externas)")
        lb.addWidget(self.ck_hist)
        lb.addWidget(self.ck_copia)
        self.ed_nome = QLineEdit()
        self.ed_nome.setPlaceholderText("Nome no histórico (opcional)")
        lb.addWidget(self.ed_nome)
        self.pilha.addWidget(wb)
        # --- A
        wa = QWidget()
        wa.setObjectName("transp")
        la = QVBoxLayout(wa)
        la.setContentsMargins(0, 0, 0, 0)
        self.sp_l = dspin(c["l"], 0.001, 1, 3, 0.005, " m")
        self.sp_da = dspin(c["d_abs"], 0.001, 0.5, 3, 0.005, " m")
        self.sp_c = dspin(c["c"], 300, 360, 1, 1, " m/s")
        la.addWidget(linha("Distância l (mic–amostra)", self.sp_l))
        la.addWidget(linha("Espaçamento d", self.sp_da))
        la.addWidget(linha("Velocidade do som c", self.sp_c))
        la.addWidget(botao("Carregar curva α de referência (.csv)…", None, self.carregar_ref))
        self.pilha.addWidget(wa)
        # --- C / D
        wc = QWidget()
        wc.setObjectName("transp")
        lc = QVBoxLayout(wc)
        lc.setContentsMargins(0, 0, 0, 0)
        self.lb_cd = QLabel("")
        self.lb_cd.setObjectName("hint")
        self.lb_cd.setWordWrap(True)
        lc.addWidget(self.lb_cd)
        self.pilha.addWidget(wc)
        esq.addWidget(cp)

        self.bt_exec = botao("▶  Executar análise", "primary", self.executar)
        esq.addWidget(self.bt_exec)
        be = QHBoxLayout()
        be.addWidget(botao("Exportar CSV", None, self.exportar_csv))
        be.addWidget(botao("Salvar figuras", None, self.salvar_figuras))
        esq.addLayout(be)
        self.lb_status = QLabel("")
        self.lb_status.setWordWrap(True)
        self.lb_status.setObjectName("hint")
        esq.addWidget(self.lb_status)
        esq.addStretch(1)
        painel = QWidget()
        painel.setLayout(esq)
        painel.setFixedWidth(330)
        lay.addWidget(painel)

        # ===================== área de resultados
        dire = QVBoxLayout()
        dire.setSpacing(12)
        self.linha_cards = QHBoxLayout()
        self.linha_cards.setSpacing(10)
        self.vc = {}
        for k, rot in (("ref_CL", "Ref. · campo livre"), ("ref_CR", "Ref. · campo reverb."),
                       ("int_CL", "Intensidade · livre"), ("int_CR", "Intensidade · reverb."),
                       ("dint", "Δ Intensidade CL−CR")):
            fr, lbv = valor_card(rot)
            self.vc[k] = lbv
            self.linha_cards.addWidget(fr)
        dire.addLayout(self.linha_cards)
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        dire.addWidget(self.tabs, 1)
        self._vazio()
        lay.addLayout(dire, 1)

        for sp in (self.sp_s1, self.sp_s2):
            sp.valueChanged.connect(self._sens_editada)
        ctx.base_mudou.connect(self._atualiza_fonte)
        ctx.base_mudou.connect(self._d_auto)
        ctx.takes_mudou.connect(self._atualiza_fonte)
        ctx.config_mudou.connect(self._sens_externa)
        self._modo()
        if ctx.ultimo:                       # restaura o último resultado (ex.: após trocar o tema)
            m, r = ctx.ultimo
            self.cb_modo.setCurrentIndex(max(0, self.cb_modo.findData(m)))
            self.ultimo = ctx.ultimo
            self.desenhar()
            if m == "B":
                self._resumo_b(r)

    # ----------------------------------------------------------------- helpers de UI
    def _vazio(self):
        self.tabs.clear()
        lb = QLabel("Escolha o modo, confira os parâmetros e clique em «Executar análise».\n"
                    "Os gráficos ficam embutidos aqui.")
        lb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lb.setObjectName("hint")
        self.tabs.addTab(lb, "Resultados")

    def modo(self):
        return self.cb_modo.currentData()

    def _modo(self):
        m = self.modo()
        self.pilha.setCurrentIndex({"B": 0, "A": 1}.get(m, 2))
        self.lb_cd.setText("Usa as tomadas livres: ≥ 1 DIRETA." if m == "C" else
                           "Usa as tomadas livres: ≥ 1 DIRETA e ≥ 1 TROCADA. O Hc calculado é guardado "
                           "para corrigir o canal 2 no Modo C.")
        for k in self.vc:
            self.vc[k].setText("—")
        self._atualiza_fonte()

    def _atualiza_fonte(self):
        c, m = self.ctx, self.modo()
        if m == "B":
            if c.base_pasta:
                ok = [k for k in CONDICOES if completo(c.base_mapa, k)]
                self.lb_fonte.setText(f"Base: {c.base_nome}\nSonda completa em: "
                                      f"{', '.join(ok) if ok else 'nenhuma condição'}")
            else:
                self.lb_fonte.setText("Nenhuma base de dados selecionada (aba Base de dados).")
        else:
            d = sum(t["k"] == "D" for t in c.takes)
            s = sum(t["k"] == "S" for t in c.takes)
            self.lb_fonte.setText(f"Tomadas: {d} direta(s), {s} trocada(s)"
                                  + (" · Hc de calibração cruzada disponível" if c.hc_cal else ""))

    def _sens_editada(self):
        self.ctx.cfg["sens1"], self.ctx.cfg["sens2"] = self.sp_s1.value(), self.sp_s2.value()
        self.ctx.salvar_cfg()
        self.ctx.config_mudou.emit()

    def _sens_externa(self):
        for sp, k in ((self.sp_s1, "sens1"), (self.sp_s2, "sens2")):
            sp.blockSignals(True)
            sp.setValue(self.ctx.cfg[k])
            sp.blockSignals(False)

    def carregar_ref(self):
        arq, _ = QFileDialog.getOpenFileName(self, "Curva de referência (freq, α)", "", "CSV/Texto (*.csv *.txt)")
        if not arq:
            return
        for delim in (",", ";", None):
            for skip in (0, 1):
                try:
                    m = np.loadtxt(arq, delimiter=delim, skiprows=skip)
                    if m.ndim == 2 and m.shape[1] >= 2:
                        self.ref_curve = m[:, :2]
                        self.lb_status.setText(f"Curva de referência carregada ({len(m)} pontos).")
                        return
                except Exception:
                    continue
        QMessageBox.warning(self, "Referência", "Não consegui ler duas colunas numéricas (freq, α).")

    # ----------------------------------------------------------------- execução
    def executar(self):
        m = self.modo()
        c = self.ctx.cfg
        c.update(sens1=self.sp_s1.value(), sens2=self.sp_s2.value(), nfft=int(self.sp_nfft.currentData()))
        try:
            if m == "B":
                fn = self._preparar_b()
            else:
                fn = self._preparar_extra(m)
        except ValueError as e:
            QMessageBox.warning(self, "Análise", str(e))
            return
        self.bt_exec.setEnabled(False)
        self.lb_status.setText("Processando…")
        self.tarefa = Tarefa(fn, self)
        self.tarefa.pronto.connect(lambda r, m=m: self._pronto(m, r))
        self.tarefa.erro.connect(self._erro)
        self.tarefa.start()

    def _erro(self, txt):
        self.bt_exec.setEnabled(True)
        self.lb_status.setText("Erro no processamento.")
        QMessageBox.critical(self, "Erro no processamento", txt)

    def _d_auto(self):
        """Preenche d a partir do nome da pasta (ex.: «6mm» → 0,006 m); continua editável."""
        if str(self.ctx.base_pasta) == getattr(self, "_base_d", None):
            return                          # só mapeamento manual: não mexe no d editado
        self._base_d = str(self.ctx.base_pasta)
        d = detectar_espacador(self.ctx.base_pasta, self.ctx.base_mapa)
        if d:
            self.sp_d.setValue(d)
            self.lb_status.setText(f"Espaçamento d = {d * 1000:g} mm detectado no nome da base (editável).")

    def _preparar_b(self):
        ctx, c = self.ctx, self.ctx.cfg
        if not ctx.base_pasta or not tem_algo(ctx.base_mapa):
            raise ValueError("Selecione uma base de dados com arquivos reconhecidos (aba Base de dados).")
        mapa = {k: ctx.base_mapa[k] for k in CONDICOES if completo(ctx.base_mapa, k)}
        if not mapa:
            raise ValueError("Nenhuma condição tem os 4 arquivos da sonda (c1, c2, c1s, c2s).")
        c.update(d=self.sp_d.value(), fmin=self.sp_fmin.value(), fmax=self.sp_fmax.value())
        ctx.salvar_cfg()
        a = dict(sens1=c["sens1"], sens2=c["sens2"], d=c["d"], nfft=c["nfft"], fs=c["fs"], fmin=c["fmin"],
                 fmax=c["fmax"])
        return lambda: analise9.analisar(mapa, **a)

    def _preparar_extra(self, m):
        ctx, c = self.ctx, self.ctx.cfg
        D = [t for t in ctx.takes if t["k"] == "D"]
        S = [t for t in ctx.takes if t["k"] == "S"]
        if not D or (m in "AD" and not S):
            raise ValueError("Modo C exige ≥ 1 tomada DIRETA." if m == "C" else
                             "Este modo exige ≥ 1 tomada DIRETA e ≥ 1 TROCADA.")
        sens = np.array([c["sens1"], c["sens2"]])[:, None]
        fs, nfft = D[0]["fs"], c["nfft"]
        dl = [t["x"] * sens for t in D]
        sl = [t["x"] * sens for t in S]
        if m == "A":
            c.update(l=self.sp_l.value(), d_abs=self.sp_da.value(), c=self.sp_c.value())
            ref = self.ref_curve
            return lambda: modos_extras.absorcao_in_situ(dl, sl, fs, nfft, c["l"], c["d_abs"], c["c"], ref)
        if m == "C":
            hc = ctx.hc_cal
            return lambda: modos_extras.medicao_simples(dl, fs, nfft, hc)
        return lambda: modos_extras.calibracao_cruzada(dl, sl, fs, nfft)

    def _pronto(self, m, r):
        self.bt_exec.setEnabled(True)
        self.ultimo = self.ctx.ultimo = (m, r)
        self.desenhar()
        if m == "B":
            self._resumo_b(r)
            if self.ck_hist.isChecked():
                self._registrar(r)
            self.ctx.resultado, self.ctx.resultado_nome = r, self.ctx.base_nome
            self.ctx.resultado_pronto.emit()
        elif m == "D":
            self.ctx.hc_cal = dict(f=r["f"], Hc=r["Hc"])
            b = (r["f"] >= 100) & (r["f"] <= 4000)
            self.lb_status.setText(f"Hc salvo. Erro máx. 100–4000 Hz: ganho {np.max(np.abs(r['gain_db'][b])):.2f} dB, "
                                   f"fase {np.max(np.abs(r['phase_deg'][b])):.1f}°. O Modo C passa a corrigir o canal 2.")
        elif m == "C":
            self.lb_status.setText(f"SPL global: mic 1 = {r['tot1']:.1f} dB · mic 2 = {r['tot2']:.1f} dB"
                                   + (" (canal 2 corrigido por Hc)" if r["corr"] else ""))
        elif m == "A":
            txt = "Absorção calculada."
            if r.get("mape") is not None:
                txt += f" MPE = {r['mpe']:.1f} % · MAPE = {r['mape']:.1f} %"
            self.lb_status.setText(txt)
        self._atualiza_fonte()

    def _resumo_b(self, r):
        fm = lambda v: f"{v:.2f} dB"
        for cond in CONDICOES:
            t = r.get(cond, {}).get("totais", {})
            self.vc[f"ref_{cond}"].setText(fm(t["ref"]) if "ref" in t else "—")
            self.vc[f"int_{cond}"].setText(fm(t["intensidade"]) if "intensidade" in t else "—")
        d = r.get("delta", {})
        self.vc["dint"].setText(fm(d["intensidade"]) if "intensidade" in d else "—")
        p = r["params"]
        self.lb_status.setText(f"Análise {p['fmin']:.0f}–{p['fmax']:.0f} Hz concluída · NFFT {p['nfft']}.")

    def _registrar(self, r):
        ctx = self.ctx
        try:
            base = Path(ctx.base_pasta)
            if base.parent.resolve() == historico.PASTA_HIST.resolve():
                pasta = base
            else:
                nome = self.ed_nome.text().strip() or ctx.base_nome or base.name
                mapa = {k: ctx.base_mapa[k] for k in CONDICOES if k in r}
                pasta = historico.importar_pasta(base, nome, mapa, self.ck_copia.isChecked(), d=r["params"]["d"])
            historico.salvar_resultado(pasta, r)
            self.lb_status.setText(self.lb_status.text() + f" Salvo no histórico: {Path(pasta).name}")
            ctx.historico_mudou.emit()
        except Exception as e:
            QMessageBox.warning(self, "Histórico", f"Não foi possível registrar: {e}")

    # ----------------------------------------------------------------- gráficos
    def desenhar(self):
        if not self.ultimo:
            return
        m, r = self.ultimo
        self.tabs.clear()
        specs = graficos.SUBABAS_B if m == "B" else graficos.SUBABAS[m]
        for nome, ncols, fns in specs:
            self.tabs.addTab(PlotTab(fns, r, ncols), nome)
        if m == "B":
            self.tabs.addTab(self._tabela_totais(r), "Totais")
        self.tabs.setCurrentIndex(0)

    def _tabela_totais(self, r):
        linhas = [("Microfone de referência", "ref"), ("Sonda (pressão média)", "sonda"),
                  ("Intensidade ativa", "intensidade")]
        t = QTableWidget(len(linhas), 4)
        p = r["params"]
        t.setHorizontalHeaderLabels(["Integração global %d–%d Hz" % (p["fmin"], p["fmax"]), "Campo livre (CL)",
                                     "Campo reverberante (CR)", "Diferença CL − CR"])
        t.verticalHeader().setVisible(False)
        t.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        f = lambda v: "—" if v is None else f"{v:.2f} dB"
        for i, (rot, k) in enumerate(linhas):
            cl = r.get("CL", {}).get("totais", {}).get(k)
            cr = r.get("CR", {}).get("totais", {}).get(k)
            vals = [rot, f(cl), f(cr), f(r.get("delta", {}).get(k))]
            for j, v in enumerate(vals):
                t.setItem(i, j, QTableWidgetItem(v))
        return t

    def atualizar_tema(self):
        self.desenhar()

    # ----------------------------------------------------------------- exportar
    def exportar_csv(self):
        if not self.ultimo:
            QMessageBox.information(self, "Exportar", "Execute uma análise primeiro.")
            return
        m, r = self.ultimo
        arq, _ = QFileDialog.getSaveFileName(self, "Exportar CSV", f"resultado_modo_{m}.csv", "CSV (*.csv)")
        if not arq:
            return
        with open(arq, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh, delimiter=";")
            if m == "B":
                cols = ["fc [Hz]"]
                dados = [FC_NOMINAL]
                for cond in CONDICOES:
                    if cond in r:
                        for k, nome in (("L_ref_1_3", "Lp ref"), ("L_sonda_1_3", "Lp sonda"), ("L_I_1_3", "LI"),
                                        ("dpI", "ΔpI"), ("coe_1_3", "coerência"), ("fase_1_3", "fase [°]")):
                            if k in r[cond]:
                                cols.append(f"{nome} {cond}")
                                dados.append(r[cond][k])
                w.writerow(cols)
                for i in range(len(FC_NOMINAL)):
                    w.writerow([f"{d[i]:.4f}".replace(".", ",") if np.isfinite(d[i]) else "" for d in dados])
                w.writerow([])
                w.writerow(["Totais", "CL", "CR"])
                for k in ("ref", "sonda", "intensidade"):
                    w.writerow([k] + [f"{r[c]['totais'][k]:.3f}".replace(".", ",") if c in r and k in r[c]["totais"]
                                      else "" for c in CONDICOES])
            elif m == "A":
                w.writerow(["f [Hz]", "alpha", "gamma2", "Re z", "Im z"])
                for row in zip(r["f"], r["alpha"], r["gamma2"], r["z"].real, r["z"].imag):
                    w.writerow([f"{v:.6g}" for v in row])
                w.writerow([])
                w.writerow(["banda 1/3 [Hz]", "alpha"])
                for a, b in zip(r["f_third"], r["alpha_third"]):
                    w.writerow([f"{a:g}", f"{b:.4f}"])
            elif m == "C":
                w.writerow(["f [Hz]", "PSD1 [dB]", "PSD2 [dB]"])
                for row in zip(r["f"], r["psd1"], r["psd2"]):
                    w.writerow([f"{v:.6g}" for v in row])
                w.writerow([])
                w.writerow(["banda 1/3 [Hz]", "SPL mic1", "SPL mic2"])
                for row in zip(r["f_third"], r["l3_1"], r["l3_2"]):
                    w.writerow([f"{v:.4g}" for v in row])
            else:
                w.writerow(["f [Hz]", "ganho [dB]", "fase [°]", "gamma2"])
                for row in zip(r["f"], r["gain_db"], r["phase_deg"], r["gamma2"]):
                    w.writerow([f"{v:.6g}" for v in row])
        self.lb_status.setText(f"CSV exportado: {arq}")

    def salvar_figuras(self):
        if not self.ultimo:
            QMessageBox.information(self, "Figuras", "Execute uma análise primeiro.")
            return
        pasta = QFileDialog.getExistingDirectory(self, "Pasta para salvar os PNG")
        if not pasta:
            return
        n = 0
        for i in range(self.tabs.count()):
            w = self.tabs.widget(i)
            if isinstance(w, PlotTab):
                w.fig.savefig(Path(pasta) / f"{i + 1:02d}_{self.tabs.tabText(i).replace(' ', '_').replace('/', '-')}.png",
                              dpi=150)
                n += 1
        self.lb_status.setText(f"{n} figuras salvas em {pasta}")
