"""Núcleo de cálculo da `05_analise_9.py` (tradução de analise_9.m) em funções puras, sem gráficos.

Fluxo idêntico ao script: Welch cruzado (Hann simétrica, 50 % de overlap) → correção de swap
(G11/G22 por média, G12 por média geométrica de Chung) → intensidade de Fahy por bin →
coerência/fase → bandas de 1/3 de oitava por integração em frequência → totais 50–2000 Hz → ΔpI.
"""
import warnings

import numpy as np

from .comum import hanning, sinal_volts, welch_cruzado

P0 = 20e-6
I0 = 1e-12
RHO = 1.225
F_CORTE = 15.0
FC_NOMINAL = np.array([50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500,
                       630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000], dtype=float)
CONDICOES = {"CL": "Campo livre", "CR": "Campo reverberante"}
_CAMPO = {"CL": "CampoLivre", "CR": "CampoReverberante"}
CHAVES_SONDA = ("c1", "c2", "c1s", "c2s")
CHAVES = CHAVES_SONDA + ("ref",)


def nome_arquivo(cond, chave):
    """Nomes fixos esperados pela analise_9."""
    if chave == "ref":
        return f"Ruido_Rosa_{_CAMPO[cond]}_aq2Pressao_c1.txt"
    return f"Ruido_Rosa_{_CAMPO[cond]}_aq1_spacB_{chave}.txt"


def _db(x, ref):
    with np.errstate(divide="ignore", invalid="ignore"):
        return 10 * np.log10(x / ref)


def _welch_norm(p1, p2, nfft, w, step, fator):
    G11, G22, G12, n = welch_cruzado(p1, p2, nfft, w, step)
    return G11 / n * fator, G22 / n * fator, G12 / n * fator, n


def analisar_condicao(arq, sens1, sens2, d=0.01, nfft=4096, fs=16384, rho=RHO):
    """Analisa uma condição (CL ou CR).

    arq: dict com as chaves 'c1','c2','c1s','c2s' (sonda, caminho ou matriz) e/ou 'ref' (microfone
         de referência, usa o canal 1). Faltando chaves, só o que for possível é calculado.
    sens1/sens2: sensibilidades em Pa/V dos canais 1 e 2.
    """
    w = hanning(nfft)
    fator = 2 / (fs * np.sum(w ** 2))
    step = nfft // 2
    df = fs / nfft
    f = np.arange(0, nfft // 2) * df
    f_use = f.copy()
    f_use[0] = np.finfo(float).eps
    R = dict(f=f, df=df, nfft=nfft, fs=fs)

    if arq.get("ref") is not None:
        p = sinal_volts(arq["ref"]) * sens1
        G, _, _, n = _welch_norm(p, p, nfft, w, step, fator)
        R["G_ref"], R["n_seg_ref"] = G, n

    if all(arq.get(k) is not None for k in CHAVES_SONDA):
        p1, p2 = sinal_volts(arq["c1"]) * sens1, sinal_volts(arq["c2"]) * sens2
        p1s, p2s = sinal_volts(arq["c1s"]) * sens1, sinal_volts(arq["c2s"]) * sens2
        G11, G22, G12, n1 = _welch_norm(p1, p2, nfft, w, step, fator)
        G11s, G22s, G12s, n2 = _welch_norm(p1s, p2s, nfft, w, step, fator)
        G11c, G22c = (G11 + G11s) / 2, (G22 + G22s) / 2
        G12c = np.sqrt(G12 * np.conj(G12s))               # método exato de Chung
        I = np.imag(G12c) / (rho * d * 2 * np.pi * f_use)
        I[f < F_CORTE] = 0
        with np.errstate(divide="ignore", invalid="ignore"):
            coe = (np.abs(G12) ** 2 / (G11 * G22) + np.abs(G12s) ** 2 / (G11s * G22s)) / 2
        R.update(G_sonda=(G11c + G22c) / 2, G12_corr=G12c, I_bin=I * df, coe=coe,
                 fase=np.degrees(np.angle(G12c)), n_seg=n1)
    if "G_ref" in R or "G_sonda" in R:
        R.update(_bandas(R))
    return R


def _bandas(R):
    """Níveis por banda de 1/3 de oitava (integração em frequência), como na seção 5 da analise_9."""
    f, df = R["f"], R["df"]
    n = len(FC_NOMINAL)
    out = {k: np.full(n, np.nan) for k in ("L_ref_1_3", "L_sonda_1_3", "L_I_1_3", "coe_1_3", "fase_1_3")}
    with warnings.catch_warnings(), np.errstate(divide="ignore", invalid="ignore"):
        warnings.simplefilter("ignore")
        for i, fc in enumerate(FC_NOMINAL):
            m = (f >= fc * 2 ** (-1 / 6)) & (f < fc * 2 ** (1 / 6))
            if "G_ref" in R:
                out["L_ref_1_3"][i] = 10 * np.log10(np.sum(R["G_ref"][m] * df) / P0 ** 2)
            if "G_sonda" in R:
                out["L_sonda_1_3"][i] = 10 * np.log10(np.sum(R["G_sonda"][m] * df) / P0 ** 2)
                out["L_I_1_3"][i] = 10 * np.log10(np.abs(np.sum(R["I_bin"][m])) / I0)
                out["coe_1_3"][i] = np.mean(R["coe"][m])
                out["fase_1_3"][i] = np.mean(R["fase"][m])
    if "G_sonda" in R:
        out["dpI"] = out["L_sonda_1_3"] - out["L_I_1_3"]
    return out


def totais(R, fmin=50, fmax=2000):
    """Integração global na banda válida (50–2000 Hz por padrão, como f_max do script)."""
    f, df = R["f"], R["df"]
    v = (f >= fmin) & (f <= fmax)
    t = {}
    if "G_ref" in R:
        t["ref"] = float(_db(np.sum(R["G_ref"][v] * df), P0 ** 2))
    if "G_sonda" in R:
        t["sonda"] = float(_db(np.sum(R["G_sonda"][v] * df), P0 ** 2))
        t["intensidade"] = float(_db(np.abs(np.sum(R["I_bin"][v])), I0))
    return t


def analisar(mapa, sens1, sens2, d=0.01, nfft=4096, fs=16384, rho=RHO, fmin=50, fmax=2000):
    """Análise completa. `mapa` = {'CL': {...}, 'CR': {...}} (qualquer subconjunto)."""
    res = {"fc": FC_NOMINAL, "params": dict(sens1=sens1, sens2=sens2, d=d, nfft=nfft, fs=fs,
                                           rho=rho, fmin=fmin, fmax=fmax)}
    for cond in CONDICOES:
        if mapa.get(cond):
            res[cond] = analisar_condicao(mapa[cond], sens1, sens2, d, nfft, fs, rho)
            res[cond]["totais"] = totais(res[cond], fmin, fmax)
    if "CL" in res and "CR" in res:
        res["delta"] = {k: res["CL"]["totais"][k] - res["CR"]["totais"][k]
                        for k in res["CL"]["totais"] if k in res["CR"]["totais"]}
    return res


# ---------------------------------------------------------------- (de)serialização
def achatar(res):
    """Converte o resultado em um dict plano de arrays (para np.savez)."""
    flat = {"fc": np.asarray(res["fc"])}
    for k, v in res["params"].items():
        flat[f"params__{k}"] = np.asarray(v)
    for cond in CONDICOES:
        if cond in res:
            for k, v in res[cond].items():
                if k == "totais":
                    for kk, vv in v.items():
                        flat[f"{cond}__tot_{kk}"] = np.asarray(vv)
                else:
                    flat[f"{cond}__{k}"] = np.asarray(v)
    return flat


def reconstruir(flat):
    res = {"fc": flat["fc"], "params": {}}
    for k in flat:
        if k.startswith("params__"):
            res["params"][k[8:]] = flat[k].item()
    for cond in CONDICOES:
        pref = f"{cond}__"
        chaves = [k for k in flat if k.startswith(pref)]
        if not chaves:
            continue
        R = {"totais": {}}
        for k in chaves:
            nome = k[len(pref):]
            v = flat[k]
            if nome.startswith("tot_"):
                R["totais"][nome[4:]] = float(v)
            else:
                R[nome] = v.item() if v.ndim == 0 else v
        res[cond] = R
    if "CL" in res and "CR" in res:
        res["delta"] = {k: res["CL"]["totais"][k] - res["CR"]["totais"][k]
                        for k in res["CL"]["totais"] if k in res["CR"]["totais"]}
    return res
