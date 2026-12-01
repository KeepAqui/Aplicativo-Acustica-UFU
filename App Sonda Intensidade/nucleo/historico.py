"""Histórico de aquisições/análises: pasta `aquisicoes/` ao lado do app.

Cada entrada é uma pasta `AAAA-MM-DD_HHMMSS_<nome>/` com:
  meta.json        nome, data, origem, parâmetros e resumo (totais)
  *.txt            dados em volts com os nomes padrão da analise_9 (se copiados/gravados)
  resultado.npz    resultado da análise (para comparar sem reprocessar)
Se os dados não foram copiados, meta['pasta_dados'] aponta para a pasta original.
"""
import json
import re
import shutil
import time
from datetime import datetime
from pathlib import Path

import numpy as np

from . import analise9
from .config import RAIZ_APP

PASTA_HIST = RAIZ_APP / "aquisicoes"


def _slug(txt):
    s = re.sub(r"[^A-Za-z0-9_-]+", "_", txt.strip()).strip("_")
    return s[:40] or "sessao"


def criar_sessao(nome, origem="aquisicao", **extra):
    PASTA_HIST.mkdir(exist_ok=True)
    agora = datetime.now()
    pasta = PASTA_HIST / f"{agora:%Y-%m-%d_%H%M%S}_{_slug(nome)}"
    pasta.mkdir()
    meta = dict(nome=nome.strip() or "sessão", criado=agora.isoformat(timespec="seconds"),
                origem=origem, pasta_dados=None, resumo={}, **extra)
    escrever_meta(pasta, meta)
    return pasta


def ler_meta(pasta):
    try:
        return json.loads((Path(pasta) / "meta.json").read_text(encoding="utf-8"))
    except Exception:
        return None


def escrever_meta(pasta, meta):
    (Path(pasta) / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")


def atualizar_meta(pasta, **campos):
    meta = ler_meta(pasta) or {}
    meta.update(campos)
    escrever_meta(pasta, meta)
    return meta


def pasta_dados(pasta):
    """Pasta onde estão os .txt da entrada (a própria ou a original referenciada)."""
    meta = ler_meta(pasta) or {}
    pd = meta.get("pasta_dados")
    return Path(pd) if pd else Path(pasta)


def listar():
    """Entradas, da mais recente para a mais antiga: lista de dicts (meta + 'pasta')."""
    itens = []
    if PASTA_HIST.is_dir():
        for p in sorted(PASTA_HIST.iterdir(), reverse=True):
            meta = ler_meta(p) if p.is_dir() else None
            if meta:
                itens.append(dict(meta, pasta=p, tem_resultado=(p / "resultado.npz").is_file()))
    return itens


def salvar_resultado(pasta, res, **meta_extra):
    np.savez_compressed(Path(pasta) / "resultado.npz", **analise9.achatar(res))
    resumo = {}
    for cond in analise9.CONDICOES:
        if cond in res:
            resumo[cond] = res[cond].get("totais", {})
    p = res["params"]
    atualizar_meta(pasta, resumo=resumo, sens1=p["sens1"], sens2=p["sens2"], d=p["d"], nfft=p["nfft"],
                   analisado=datetime.now().isoformat(timespec="seconds"), **meta_extra)


def carregar_resultado(pasta):
    arq = Path(pasta) / "resultado.npz"
    if not arq.is_file():
        return None
    with np.load(arq, allow_pickle=False) as z:
        return analise9.reconstruir({k: z[k] for k in z.files})


def renomear(pasta, novo_nome):
    atualizar_meta(pasta, nome=novo_nome.strip())


def excluir(pasta):
    pasta = Path(pasta).resolve()
    if pasta.parent != PASTA_HIST.resolve():      # nunca apaga fora de aquisicoes/
        return
    for tentativa in range(5):
        try:
            shutil.rmtree(pasta)
            return
        except OSError:
            if tentativa == 4:
                raise
            time.sleep(0.4)


def _mapa_json(mapa):
    return {c: {k: str(Path(v).resolve()) for k, v in arqs.items() if v} for c, arqs in mapa.items() if arqs}


def mapa_da_meta(meta):
    """Mapa {cond: {chave: Path}} salvo na meta (ou None se a entrada não guardou o mapeamento)."""
    m = (meta or {}).get("arquivos")
    return {c: {k: Path(v) for k, v in arqs.items()} for c, arqs in m.items()} if m else None


def entrada_da_base(origem, mapa=None, d=None):
    """Entrada já registrada (sem cópia) com a mesma pasta, os mesmos arquivos e o mesmo d, ou None.

    Arquivos ou espaçamento diferentes geram uma entrada nova (não sobrescrevem a anterior).
    """
    alvo = str(Path(origem).resolve())
    mj = _mapa_json(mapa) if mapa is not None else None
    for it in listar():
        if it.get("pasta_dados") and str(Path(it["pasta_dados"]).resolve()) == alvo:
            if mj is not None and it.get("arquivos") != mj:
                continue
            if d is not None and it.get("d") is not None and abs(it["d"] - d) > 1e-9:
                continue
            return it["pasta"]
    return None


def importar_pasta(origem, nome, mapa, copiar=False, d=None):
    """Registra uma base externa no histórico. Com `copiar`, copia os .txt com os nomes padrão."""
    if not copiar:
        existente = entrada_da_base(origem, mapa, d)
        if existente:
            return existente
    pasta = criar_sessao(nome, origem="importada")
    if copiar:
        for cond, arqs in mapa.items():
            for chave, caminho in arqs.items():
                shutil.copy2(caminho, pasta / analise9.nome_arquivo(cond, chave))
    else:
        atualizar_meta(pasta, pasta_dados=str(Path(origem).resolve()), arquivos=_mapa_json(mapa))
    if d is not None:
        atualizar_meta(pasta, d=d)
    return pasta
