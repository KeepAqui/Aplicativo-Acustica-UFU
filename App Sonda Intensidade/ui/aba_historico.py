"""Aba Histórico: aquisições/análises anteriores, reuso como base de dados e comparação entre elas."""
import os
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QAbstractItemView, QApplication, QHBoxLayout, QHeaderView, QInputDialog, QLabel,
                             QMessageBox, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

from nucleo import analise9, historico
from nucleo.analise9 import CONDICOES
from nucleo.dados import completo, detectar_espacador, mapear_pasta
from . import graficos
from .widgets import PlotTab, botao, card, titulo

COLS = ["Nome", "Data", "Origem", "d [mm]", "Ref CL", "Ref CR", "Int. CL", "Int. CR", "Análise"]


class AbaHistorico(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.itens = []
        self.comp_itens = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(14)
        lay.addWidget(titulo("Histórico e comparação",
                             f"Aquisições e análises salvas em «aquisicoes/». Selecione uma ou mais e compare, "
                             f"ou use uma como base de dados."))

        c, l = card()
        self.tab = QTableWidget(0, len(COLS))
        self.tab.setHorizontalHeaderLabels(COLS)
        self.tab.verticalHeader().setVisible(False)
        self.tab.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tab.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tab.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tab.setAlternatingRowColors(True)
        self.tab.setMaximumHeight(240)
        h = self.tab.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for i in range(1, len(COLS)):
            h.setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)
        self.tab.doubleClicked.connect(self.usar_base)
        l.addWidget(self.tab)
        bl = QHBoxLayout()
        bl.addWidget(botao("⇄  Comparar selecionadas", "primary", self.comparar))
        bl.addWidget(botao("Usar como base de dados", None, self.usar_base))
        bl.addWidget(botao("Analisar", None, self.analisar_sel, "Calcula a análise 9 se ainda não houver resultado"))
        bl.addWidget(botao("Renomear", None, self.renomear))
        bl.addWidget(botao("Abrir pasta", None, self.abrir_pasta))
        bl.addWidget(botao("Excluir", "flat", self.excluir))
        bl.addStretch(1)
        bl.addWidget(botao("Atualizar", "flat", self.atualizar))
        l.addLayout(bl)
        lay.addWidget(c)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        lay.addWidget(self.tabs, 1)
        self._vazio()
        ctx.historico_mudou.connect(self.atualizar)
        self.atualizar()

    def _vazio(self):
        self.tabs.clear()
        lb = QLabel("Selecione 2 ou mais entradas e clique em «Comparar selecionadas».")
        lb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lb.setObjectName("hint")
        self.tabs.addTab(lb, "Comparação")

    # ------------------------------------------------------------ lista
    def atualizar(self):
        self.itens = historico.listar()
        self.tab.setRowCount(len(self.itens))
        f = lambda v: "" if v is None else f"{v:.1f}"
        for i, it in enumerate(self.itens):
            r = it.get("resumo", {})
            ausente = bool(it.get("pasta_dados")) and not Path(it["pasta_dados"]).is_dir()
            nome = ("⚠ " if ausente else "") + it.get("nome", "")
            vals = [nome, it.get("criado", "").replace("T", " "),
                    {"aquisicao": "Aquisição", "importada": "Base externa"}.get(it.get("origem"), it.get("origem", "")),
                    "" if it.get("d") is None else f"{it['d'] * 1000:g}",
                    f(r.get("CL", {}).get("ref")), f(r.get("CR", {}).get("ref")),
                    f(r.get("CL", {}).get("intensidade")), f(r.get("CR", {}).get("intensidade")),
                    "✔" if it["tem_resultado"] else "—"]
            for j, v in enumerate(vals):
                x = QTableWidgetItem(v)
                if j >= 3:
                    x.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if j == 0 and ausente:
                    x.setToolTip(f"Pasta de dados não encontrada: {it['pasta_dados']}")
                self.tab.setItem(i, j, x)

    def _selecionados(self):
        linhas = sorted({i.row() for i in self.tab.selectedIndexes()})
        return [self.itens[i] for i in linhas]

    def _um(self):
        s = self._selecionados()
        if not s:
            QMessageBox.information(self, "Histórico", "Selecione uma entrada.")
            return None
        return s[0]

    # ------------------------------------------------------------ ações
    def usar_base(self, *_):
        it = self._um()
        if it:
            self.ctx.definir_base(historico.pasta_dados(it["pasta"]), it["nome"], lembrar=False)
            if Path(it["pasta"]).parent == historico.PASTA_HIST:
                self.ctx.sessao = it["pasta"]
            QMessageBox.information(self, "Base de dados", f"«{it['nome']}» agora é a base de dados ativa.")

    def renomear(self):
        it = self._um()
        if not it:
            return
        nome, ok = QInputDialog.getText(self, "Renomear", "Novo nome:", text=it["nome"])
        if ok and nome.strip():
            historico.renomear(it["pasta"], nome)
            self.atualizar()

    def excluir(self):
        sel = self._selecionados()
        if not sel:
            return
        if QMessageBox.question(self, "Excluir", f"Excluir {len(sel)} entrada(s) do histórico?\n"
                                "Os arquivos copiados para elas serão apagados.") != QMessageBox.StandardButton.Yes:
            return
        try:
            for it in sel:
                historico.excluir(it["pasta"])
        except OSError as e:
            QMessageBox.warning(self, "Excluir", "Não foi possível excluir (arquivo em uso ou bloqueado pelo "
                                                 f"OneDrive?):\n{e}")
        self.ctx.historico_mudou.emit()

    def abrir_pasta(self):
        it = self._um()
        if not it:
            return
        p = str(it["pasta"])
        if sys.platform.startswith("win"):
            os.startfile(p)       # noqa: S606
        else:
            subprocess.Popen(["xdg-open", p])

    def _resultado(self, it):
        res = historico.carregar_resultado(it["pasta"])
        if res is not None:
            return res
        mapa = historico.mapa_da_meta(it) or mapear_pasta(historico.pasta_dados(it["pasta"]))
        mapa = {k: v for k, v in mapa.items() if completo(mapa, k)}
        if not mapa:
            raise ValueError(f"«{it['nome']}» não tem arquivos de sonda completos para analisar.")
        c = self.ctx.cfg
        d = it.get("d") or detectar_espacador(historico.pasta_dados(it["pasta"]), mapa) or c["d"]
        res = analise9.analisar(mapa, c["sens1"], c["sens2"], d, c["nfft"], c["fs"], fmin=c["fmin"],
                                fmax=c["fmax"])
        historico.salvar_resultado(it["pasta"], res)
        return res

    def analisar_sel(self):
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            for it in self._selecionados():
                self._resultado(it)
        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, "Análise", str(e))
            return
        QApplication.restoreOverrideCursor()
        self.atualizar()

    # ------------------------------------------------------------ comparação
    def comparar(self):
        sel = self._selecionados()
        if len(sel) < 2:
            QMessageBox.information(self, "Comparar", "Selecione 2 ou mais entradas (Ctrl/Shift + clique).")
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            itens = [(it["nome"], self._resultado(it)) for it in sel]
        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, "Comparar", str(e))
            return
        QApplication.restoreOverrideCursor()
        self.comp_itens = itens
        self.desenhar()
        iguais = [(a[0], b[0]) for i, a in enumerate(itens) for b in itens[i + 1:]
                  if all(a[1].get(c, {}).get("totais") == b[1].get(c, {}).get("totais") for c in CONDICOES)]
        if iguais:
            QMessageBox.warning(self, "Comparar", "Estas entradas têm totais idênticos (provavelmente usam os "
                                "mesmos arquivos):\n" + "\n".join(f"• {a}  =  {b}" for a, b in iguais))
        self.atualizar()

    def desenhar(self):
        if not self.comp_itens:
            return
        self.tabs.clear()
        ctx = {"itens": self.comp_itens}
        for nome, ncols, fns in graficos.SUBABAS_COMP:
            self.tabs.addTab(PlotTab(fns, ctx, ncols), nome)
        self.tabs.addTab(self._tabela(), "Totais")

    def _tabela(self):
        linhas = []
        for nome, R in self.comp_itens:
            d = R.get("params", {}).get("d")
            for cond in CONDICOES:
                if cond in R:
                    t = R[cond]["totais"]
                    linhas.append((nome, d, cond, t.get("ref"), t.get("sonda"), t.get("intensidade")))
        base = {}                                   # 1ª ocorrência de cada condição (Δ é CL×CL, CR×CR)
        for ln in linhas:
            base.setdefault(ln[2], ln)
        t = QTableWidget(len(linhas), 8)
        t.setHorizontalHeaderLabels(["Aquisição", "d [mm]", "Condição", "Ref [dB]", "Sonda [dB]", "Intensidade [dB]",
                                     "Δ Sonda vs 1ª", "Δ Int. vs 1ª"])
        t.verticalHeader().setVisible(False)
        t.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        f = lambda v: "—" if v is None else f"{v:.2f}"
        dif = lambda a, b: "—" if a is None or b is None or a is b else f"{a - b:+.2f}"
        for i, ln in enumerate(linhas):
            n, d, cond, r, s, it = ln
            b = base[cond]
            primeira = ln is b
            vals = [n, "—" if d is None else f"{d * 1000:g}", CONDICOES[cond], f(r), f(s), f(it),
                    "—" if primeira else dif(s, b[4]), "—" if primeira else dif(it, b[5])]
            for j, v in enumerate(vals):
                t.setItem(i, j, QTableWidgetItem(v))
        return t

    def atualizar_tema(self):
        self.desenhar()
