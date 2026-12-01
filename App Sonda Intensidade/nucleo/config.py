"""Configuração persistente do app (config.json ao lado do app, fora do git)."""
import json
from pathlib import Path

RAIZ_APP = Path(__file__).resolve().parents[1]
ARQ = RAIZ_APP / "config.json"
PASTA_DADOS_PADRAO = RAIZ_APP.parent / "Aquisicao Sonda Intensidade Python" / "dados"

PADRAO = dict(
    sens1=19.9549, sens2=21.6398,      # Pa/V (valores do .m / 05_analise_9)
    d=0.01, nfft=4096, fs=16384, rho=1.225,
    fmin=50.0, fmax=2000.0,
    dispositivo="Dev1", simular=False,
    pasta_base=str(PASTA_DADOS_PADRAO),
    tema="escuro",
    # Modo A (absorção in situ) e geometria
    l=0.05, d_abs=0.02, c=343.0,
)


def carregar():
    cfg = dict(PADRAO)
    try:
        cfg.update(json.loads(ARQ.read_text(encoding="utf-8")))
    except Exception:
        pass
    return cfg


def salvar(cfg):
    try:
        ARQ.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
