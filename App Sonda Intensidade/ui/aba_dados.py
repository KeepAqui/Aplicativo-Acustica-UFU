"""Aba Base de dados: pasta externa/`dados`, validação dos arquivos da análise 9 e importação de tomadas avulsas."""
from pathlib import Path

import numpy as np
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QAbstractItemView, QFileDialog, QHBoxLayout, QHeaderView, QLabel, QListWidget,
                             QMessageBox, QScrollArea, QFrame, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

import tema
from nucleo import config as cfgmod
from nucleo.analise9 import CONDICOES, CHAVES, nome_arquivo
from nucleo.comum import carregar_txt
from .widgets import botao, card, titulo

DESCR = {"c1": "Sonda · canal 1", "c2": "Sonda · canal 2", "c1s": "Sonda swap · canal 1",
         "c2s": "Sonda swap · canal 2", "ref": "Microfone de referência"}


class AbaDados(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        ext = QVBoxLayout(self)
        ext.setContentsMargins(0, 0, 0, 0)
        rolagem = QScrollArea()
        rolagem.setWidgetResizable(True)
        rolagem.setFrameShape(QFrame.Shape.NoFrame)
        ext.addWidget(rolagem)
        conteudo = QWidget()
        rolagem.setWidget(conteudo)
        lay = QVBoxLayout(conteudo)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(14)
        lay.addWidget(titulo("Base de dados", "Escolha a pasta com as gravações (.txt de 2 colunas: tempo, volts) "
                                              "usadas na análise — a pasta do projeto, uma pasta externa ou uma sessão do histórico."))

        # --- pasta ---
        c1, l1 = card("Pasta ativa")
        self.lb_pasta = QLabel("—")
        self.lb_pasta.setWordWrap(True)
        self.lb_pasta.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        l1.addWidget(self.lb_pasta)
        bl = QHBoxLayout()
        bl.addWidget(botao("Escolher pasta externa…", "primary", self.escolher))
        bl.addWidget(botao("Usar pasta «dados» do projeto", None, self.usar_padrao,
                           "Aquisicao Sonda Intensidade Python/dados"))
        bl.addWidget(botao("Reanalisar nomes", None, self.recarregar))
        bl.addStretch(1)
        l1.addLayout(bl)
        lay.addWidget(c1)

        # --- validação ---
        c2, l2 = card("Arquivos esperados pela análise 9",
                      "Nomes exatos ou reconhecidos pelo conteúdo do nome (livre/reverb, c1/c2, sufixo s = trocado, "
                      "pressao/ref). Dê um duplo clique numa linha para escolher manualmente outro arquivo.")
        self.tab = QTableWidget(len(CONDICOES) * len(CHAVES), 4)
        self.tab.setHorizontalHeaderLabels(["Condição", "Arquivo", "Papel", "Status"])
        self.tab.verticalHeader().setVisible(False)
        self.tab.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tab.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tab.setAlternatingRowColors(True)
        h = self.tab.horizontalHeader()
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for i in (0, 2, 3):
            h.setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)
        self.tab.cellDoubleClicked.connect(self.mapear_manual)
        # altura exata das 10 linhas (sem rolagem interna); a página inteira rola
        self.tab.verticalHeader().setDefaultSectionSize(34)
        self.tab.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tab.setFixedHeight(self.tab.horizontalHeader().sizeHint().height() + 34 * self.tab.rowCount() + 6)
        l2.addWidget(self.tab)
        self.lb_status = QLabel("")
        self.lb_status.setObjectName("hint")
        l2.addWidget(self.lb_status)
        lay.addWidget(c2)

        # --- tomadas avulsas ---
        c3, l3 = card("Tomadas avulsas (Modos A, C e D)",
                      "Importe um par de arquivos (canal 1 e canal 2, em volts) como tomada DIRETA ou TROCADA.")
        bl3 = QHBoxLayout()
        bl3.addWidget(botao("Importar DIRETA…", None, lambda: self.importar("D")))
        bl3.addWidget(botao("Importar TROCADA…", None, lambda: self.importar("S")))
        bl3.addWidget(botao("Remover selecionada", None, self.remover))
        bl3.addWidget(botao("Limpar todas", None, self.limpar))
        bl3.addStretch(1)
        l3.addLayout(bl3)
        self.lista = QListWidget()
        self.lista.setMaximumHeight(110)
        l3.addWidget(self.lista)
        lay.addWidget(c3)
        lay.addStretch(1)

        ctx.base_mudou.connect(self.atualizar)
        ctx.takes_mudou.connect(self.atualizar_takes)
        self.atualizar()

    # -------------------------------------------------------------- pasta
    def escolher(self):
        ini = str(self.ctx.base_pasta or cfgmod.PASTA_DADOS_PADRAO)
        p = QFileDialog.getExistingDirectory(self, "Escolher pasta de dados", ini)
        if p:
            self.ctx.definir_base(p)

    def usar_padrao(self):
        if not cfgmod.PASTA_DADOS_PADRAO.is_dir():
            QMessageBox.warning(self, "Pasta não encontrada", str(cfgmod.PASTA_DADOS_PADRAO))
            return
        self.ctx.definir_base(cfgmod.PASTA_DADOS_PADRAO, "dados (projeto)")

    def recarregar(self):
        if self.ctx.base_pasta:
            self.ctx.definir_base(self.ctx.base_pasta, self.ctx.base_nome)

    def atualizar(self):
        c = self.ctx
        self.lb_pasta.setText(f"{c.base_nome}\n{c.base_pasta}" if c.base_pasta else "Nenhuma pasta selecionada.")
        ok = 0
        i = 0
        for cond in CONDICOES:
            for chave in CHAVES:
                p = c.base_mapa.get(cond, {}).get(chave)
                ok += bool(p)
                it = [QTableWidgetItem(CONDICOES[cond]),
                      QTableWidgetItem(p.name if p else nome_arquivo(cond, chave)),
                      QTableWidgetItem(DESCR[chave]),
                      QTableWidgetItem("✔ encontrado" if p else "✖ ausente")]
                it[3].setForeground(QColor(tema.P["OK"] if p else tema.P["BAD"]))
                if not p:
                    it[1].setForeground(QColor(tema.P["MUTED"]))
                for j, x in enumerate(it):
                    self.tab.setItem(i, j, x)
                i += 1
        sond = [all(c.base_mapa.get(k, {}).get(x) for x in ("c1", "c2", "c1s", "c2s")) for k in CONDICOES]
        self.lb_status.setText(f"{ok} de {len(CONDICOES) * len(CHAVES)} arquivos encontrados · "
                               f"sonda completa: CL {'✔' if sond[0] else '✖'}  CR {'✔' if sond[1] else '✖'} "
                               f"(a referência é opcional)")
        self.atualizar_takes()

    def mapear_manual(self, linha, _col):
        cond = list(CONDICOES)[linha // len(CHAVES)]
        chave = CHAVES[linha % len(CHAVES)]
        ini = str(self.ctx.base_pasta or "")
        arq, _ = QFileDialog.getOpenFileName(self, f"{CONDICOES[cond]} · {DESCR[chave]}", ini, "Texto (*.txt)")
        if arq:
            self.ctx.base_mapa.setdefault(cond, {})[chave] = Path(arq)
            self.ctx.base_mudou.emit()

    # -------------------------------------------------------------- tomadas
    def importar(self, kind):
        arqs, _ = QFileDialog.getOpenFileNames(self, "Selecione os 2 arquivos (canal 1 e canal 2)",
                                               str(self.ctx.base_pasta or ""), "Texto (*.txt)")
        if not arqs:
            return
        if len(arqs) != 2:
            QMessageBox.warning(self, "Importar", "Selecione exatamente 2 arquivos: canal 1 e canal 2 "
                                                  "(a ordem alfabética define o canal).")
            return
        try:
            a, b = [carregar_txt(p) for p in sorted(arqs)]
            t = a[:, 0]
            fs = 1 / float(np.median(np.diff(t))) if len(t) > 2 else 16384
            n = min(len(a), len(b))
            self.ctx.takes.append(dict(k=kind, x=np.vstack([a[:n, 1], b[:n, 1]]), fs=fs,
                                       label=f"{'DIRETA' if kind == 'D' else 'TROCADA'} · {Path(sorted(arqs)[0]).stem}"))
            self.ctx.takes_mudou.emit()
        except Exception as e:
            QMessageBox.critical(self, "Erro ao importar", str(e))

    def atualizar_takes(self):
        self.lista.clear()
        for i, t in enumerate(self.ctx.takes):
            self.lista.addItem(f"{i + 1}. {t['label']} — {t['x'].shape[1] / t['fs']:.1f} s @ {t['fs']:.0f} Hz")

    def remover(self):
        r = self.lista.currentRow()
        if r >= 0:
            self.ctx.takes.pop(r)
            self.ctx.takes_mudou.emit()

    def limpar(self):
        self.ctx.takes.clear()
        self.ctx.takes_mudou.emit()
