"""Tema moderno (escuro/claro): paleta única `P`, QSS único, matplotlib e pyqtgraph."""
import matplotlib as mpl
import pyqtgraph as pg
from cycler import cycler
from PyQt6.QtGui import QColor, QPalette

PALETAS = {
    "escuro": dict(BG="#0b0f14", PANEL="#10161d", CARD="#151c25", CARD2="#1b2430", BORDER="#243040",
                   TEXT="#e6edf3", MUTED="#8b98a8", ACC="#3ea6ff", ACC2="#7c5cff", OK="#2ecc71",
                   WARN="#f5a524", BAD="#ff5c6c", CL="#3ea6ff", CR="#ff6b81", CL2="#2ecc71", CR2="#d86bff",
                   ON_ACC="#06121f"),
    "claro": dict(BG="#f3f5f9", PANEL="#ffffff", CARD="#ffffff", CARD2="#eef1f6", BORDER="#d5dbe5",
                  TEXT="#18212b", MUTED="#5d6b7c", ACC="#1677e6", ACC2="#6a4be0", OK="#1f9d55",
                  WARN="#c47a00", BAD="#d63a4b", CL="#1677e6", CR="#d6336c", CL2="#1f9d55", CR2="#a83bd0",
                  ON_ACC="#ffffff"),
}
P = dict(PALETAS["escuro"])          # paleta ativa (lida pelos módulos de UI/gráficos)
NOME = "escuro"

QSS = """
* { font-family: 'Segoe UI', 'Inter', sans-serif; font-size: 13px; }
QWidget { background: @BG@; color: @TEXT@; }
QMainWindow, QStackedWidget, QScrollArea, QScrollArea > QWidget > QWidget { background: @BG@; }
QToolTip { background: @CARD2@; color: @TEXT@; border: 1px solid @BORDER@; padding: 4px 6px; }

#transp { background: transparent; }
#sidebar { background: @PANEL@; border-right: 1px solid @BORDER@; }
#sidebar QLabel { background: transparent; }
#logo { font-size: 17px; font-weight: 700; letter-spacing: 0.3px; }
#sub, #hint { color: @MUTED@; background: transparent; }
#h1 { font-size: 22px; font-weight: 700; background: transparent; }
#h2 { font-size: 14px; font-weight: 600; background: transparent; }
#valor { font-size: 20px; font-weight: 700; color: @ACC@; background: transparent; }
#topbar { background: @PANEL@; border-bottom: 1px solid @BORDER@; }
#topbar QLabel { background: transparent; }

QPushButton#nav { text-align: left; padding: 11px 16px; border: none; border-radius: 10px;
                  color: @MUTED@; background: transparent; font-weight: 600; }
QPushButton#nav:hover { background: @CARD2@; color: @TEXT@; }
QPushButton#nav:checked { background: @ACC@; color: @ON_ACC@; }

QFrame#card { background: @CARD@; border: 1px solid @BORDER@; border-radius: 14px; }
QFrame#card QLabel { background: transparent; }
QFrame#card QCheckBox, QFrame#card QRadioButton { background: transparent; }
QFrame#chip { background: @CARD2@; border: 1px solid @BORDER@; border-radius: 10px; }

QPushButton { background: @CARD2@; border: 1px solid @BORDER@; border-radius: 9px; padding: 7px 14px;
              color: @TEXT@; font-weight: 600; }
QPushButton:hover { border-color: @ACC@; }
QPushButton:pressed { background: @BORDER@; }
QPushButton:disabled { color: @MUTED@; background: @PANEL@; border-color: @BORDER@; }
QPushButton#primary { background: @ACC@; color: @ON_ACC@; border: none; }
QPushButton#primary:hover { background: @ACC2@; color: white; }
QPushButton#primary:disabled { background: @BORDER@; color: @MUTED@; }
QPushButton#rec { background: @BAD@; color: white; border: none; }
QPushButton#rec:hover { background: #ff7b88; }
QPushButton#ok { background: @OK@; color: @ON_ACC@; border: none; }
QPushButton#flat { background: transparent; border: none; color: @MUTED@; }
QPushButton#flat:hover { color: @TEXT@; }

QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QPlainTextEdit {
    background: @PANEL@; border: 1px solid @BORDER@; border-radius: 8px; padding: 5px 8px; min-height: 20px;
    selection-background-color: @ACC@; selection-color: @ON_ACC@; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border-color: @ACC@; }
QComboBox QAbstractItemView { background: @CARD@; border: 1px solid @BORDER@; selection-background-color: @ACC@;
                              selection-color: @ON_ACC@; outline: none; }
QCheckBox, QRadioButton { spacing: 8px; background: transparent; }

QTabWidget::pane { border: 1px solid @BORDER@; border-radius: 12px; background: @CARD@; top: -1px; }
QTabBar { background: transparent; }
QTabBar::tab { background: transparent; color: @MUTED@; padding: 8px 14px; border: none; border-bottom: 2px solid transparent;
               font-weight: 600; margin-right: 2px; }
QTabBar::tab:hover { color: @TEXT@; }
QTabBar::tab:selected { color: @ACC@; border-bottom: 2px solid @ACC@; }

QTableWidget, QListWidget, QTreeWidget { background: @PANEL@; border: 1px solid @BORDER@; border-radius: 10px;
    gridline-color: @BORDER@; alternate-background-color: @CARD@; outline: none; }
QTableWidget::item, QListWidget::item { padding: 5px 6px; }
QTableWidget::item:selected, QListWidget::item:selected { background: @ACC@; color: @ON_ACC@; }
QHeaderView::section { background: @CARD2@; color: @MUTED@; border: none; border-bottom: 1px solid @BORDER@;
                       padding: 7px; font-weight: 600; }
QProgressBar { background: @PANEL@; border: 1px solid @BORDER@; border-radius: 7px; text-align: center; height: 14px; }
QProgressBar::chunk { background: @ACC@; border-radius: 6px; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: @BORDER@; border-radius: 4px; min-height: 28px; }
QScrollBar::handle:vertical:hover { background: @MUTED@; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: @BORDER@; border-radius: 4px; min-width: 28px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QSplitter::handle { background: transparent; }
QToolBar { background: transparent; border: none; spacing: 4px; }
QToolButton { background: transparent; border: 1px solid transparent; border-radius: 6px; padding: 3px; }
QToolButton:hover { background: @CARD2@; border-color: @BORDER@; }
QMessageBox, QDialog { background: @BG@; }
"""


def aplicar(app, nome="escuro"):
    """Aplica paleta + QSS + estilos de matplotlib/pyqtgraph. Atualiza `P` no lugar."""
    global NOME
    NOME = nome if nome in PALETAS else "escuro"
    P.clear()
    P.update(PALETAS[NOME])

    app.setStyle("Fusion")
    pal = QPalette()
    pal.setColor(QPalette.ColorRole.Window, QColor(P["BG"]))
    pal.setColor(QPalette.ColorRole.WindowText, QColor(P["TEXT"]))
    pal.setColor(QPalette.ColorRole.Base, QColor(P["PANEL"]))
    pal.setColor(QPalette.ColorRole.AlternateBase, QColor(P["CARD"]))
    pal.setColor(QPalette.ColorRole.Text, QColor(P["TEXT"]))
    pal.setColor(QPalette.ColorRole.Button, QColor(P["CARD2"]))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor(P["TEXT"]))
    pal.setColor(QPalette.ColorRole.Highlight, QColor(P["ACC"]))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor(P["ON_ACC"]))
    pal.setColor(QPalette.ColorRole.PlaceholderText, QColor(P["MUTED"]))
    app.setPalette(pal)
    qss = QSS
    for k, v in P.items():
        qss = qss.replace(f"@{k}@", v)
    app.setStyleSheet(qss)

    pg.setConfigOptions(background=P["CARD"], foreground=P["MUTED"], antialias=True)
    mpl.rcParams.update({
        "figure.facecolor": P["CARD"], "axes.facecolor": P["CARD"], "savefig.facecolor": P["CARD"],
        "axes.edgecolor": P["BORDER"], "axes.labelcolor": P["TEXT"], "axes.titlecolor": P["TEXT"],
        "xtick.color": P["MUTED"], "ytick.color": P["MUTED"], "text.color": P["TEXT"],
        "grid.color": P["BORDER"], "grid.alpha": 0.8, "grid.linewidth": 0.7, "axes.grid": True,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.titlesize": 12, "axes.titleweight": "bold", "axes.labelsize": 10.5,
        "legend.facecolor": P["CARD2"], "legend.edgecolor": P["BORDER"], "legend.labelcolor": P["TEXT"],
        "legend.framealpha": 0.92, "legend.fontsize": 9,
        "lines.linewidth": 1.6,
        "axes.prop_cycle": cycler(color=[P["CL"], P["CR"], P["CL2"], P["CR2"], P["WARN"], P["ACC2"]]),
    })
