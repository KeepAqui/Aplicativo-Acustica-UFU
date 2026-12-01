"""Mapeamento de uma pasta de dados (externa, `dados/` ou uma sessão do histórico) para a análise 9."""
import re
from pathlib import Path

from .analise9 import CHAVES, CONDICOES, nome_arquivo


def classificar_arquivo(nome):
    """(condição, chave) a partir do nome livre do arquivo, ou None se não reconhecido.

    Condição: 'livre'/'free'/'aberto'/'open' → CL; 'reverb'/'rev' → CR. Chave: c1/c2/c1s/c2s (sufixo s ou
    'troc'/'swap'/'inv' = microfones trocados) ou 'ref' (nome com 'pressao'/'ref').
    """
    n = Path(nome).stem.lower()
    if "reverb" in n or re.search(r"(?<![a-z])rev(?![a-z])", n):
        cond = "CR"
    elif "livre" in n or "free" in n or "aberto" in n or re.search(r"(?<![a-z])open(?![a-z])", n):
        cond = "CL"
    else:
        return None
    if "pressao" in n or "ref" in n:
        return cond, "ref"
    m = re.search(r"(?<![a-z0-9])(?:mic|ch|canal|p|c)[_\- ]?([12])(s?)(?![a-z0-9])", n)
    if not m:
        return None
    swap = bool(m.group(2)) or any(k in n for k in ("troc", "swap", "inv"))
    return cond, f"c{m.group(1)}{'s' if swap else ''}"


def mapear_pasta(pasta):
    """{'CL': {chave: Path}, 'CR': {...}}. Nomes exatos da analise_9 primeiro, depois heurística."""
    pasta = Path(pasta)
    mapa = {c: {} for c in CONDICOES}
    if not pasta.is_dir():
        return mapa
    for cond in CONDICOES:
        for chave in CHAVES:
            p = pasta / nome_arquivo(cond, chave)
            if p.is_file():
                mapa[cond][chave] = p
    for p in sorted(pasta.glob("*.txt")):
        r = classificar_arquivo(p.name)
        if r and r[1] not in mapa[r[0]]:
            mapa[r[0]][r[1]] = p
    return mapa


def status_mapa(mapa):
    """Linhas (condição, chave, Path|None) para mostrar na tabela de validação."""
    return [(c, k, mapa.get(c, {}).get(k)) for c in CONDICOES for k in CHAVES]


def completo(mapa, cond):
    return all(mapa.get(cond, {}).get(k) for k in CHAVES if k != "ref")


def tem_algo(mapa):
    return any(mapa.get(c) for c in CONDICOES)


def detectar_espacador(pasta, mapa=None):
    """Espaçamento d (m) lido de «NNmm» no nome da pasta ou dos arquivos (ex.: 6mm → 0,006); None se não achar."""
    nomes = [Path(pasta).name] if pasta else []
    for arqs in (mapa or {}).values():
        nomes += [Path(p).name for p in arqs.values() if p]
    if pasta and Path(pasta).is_dir():
        nomes += [p.name for p in sorted(Path(pasta).glob("*.txt"))]
    for n in nomes:
        m = re.search(r"(?<![0-9.,])(\d+(?:[.,]\d+)?)\s*mm(?![a-z])", n.lower())
        if m:
            return float(m.group(1).replace(",", ".")) / 1000.0
    return None
