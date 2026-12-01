"""Funções numéricas comuns (cópia autônoma de `Aquisicao Sonda Intensidade Python/comum.py`).

`welch_cruzado` é vetorizada, mas numericamente equivalente à versão original em laço.
"""
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

_CACHE = {}


def hanning(N):
    """hanning(N) do MATLAB: Hann simétrica sem os zeros das pontas (≠ scipy.signal.windows.hann)."""
    n = np.arange(1, N + 1)
    return 0.5 * (1 - np.cos(2 * np.pi * n / (N + 1)))


def _ler_tolerante(caminho):
    """Leitor lento para arquivos com cabeçalho, ';' ou vírgula decimal."""
    linhas = []
    with open(caminho, errors="ignore") as fh:
        for ln in fh:
            ln = ln.replace(";", " ").replace("\t", " ").strip()
            ln = ln.replace(",", ".") if "." not in ln else ln.replace(",", " ")
            pt = ln.split()
            try:
                linhas.append((float(pt[0]), float(pt[1])))
            except (ValueError, IndexError):
                continue
    if len(linhas) < 16:
        raise ValueError(f"Arquivo sem 2 colunas numéricas (tempo, tensão): {Path(caminho).name}")
    return np.array(linhas)


def carregar_txt(caminho, usar_cache=True):
    """Equivalente a `load arquivo.txt` (matriz N×2: tempo, volts). Resultados ficam em cache por mtime."""
    p = Path(caminho)
    chave = (str(p), p.stat().st_mtime_ns, p.stat().st_size)
    if usar_cache and chave in _CACHE:
        return _CACHE[chave]
    try:
        m = np.loadtxt(p)
        if m.ndim != 2 or m.shape[1] < 2:
            raise ValueError
    except ValueError:
        m = _ler_tolerante(p)
    if len(_CACHE) > 24:
        _CACHE.clear()
    _CACHE[chave] = m
    return m


def sinal_volts(x):
    """Aceita caminho, matriz N×2 (tempo, volts) ou vetor; devolve o vetor de volts."""
    if isinstance(x, (str, Path)):
        x = carregar_txt(x)
    x = np.asarray(x, dtype=float)
    return x[:, 1] if x.ndim == 2 else x


def welch_cruzado(p1, p2, NFFT, w, step):
    """Equivalente a welch_cruzado.m: devolve SOMAS G11, G22, G12 (=X1·conj(X2)) e n_seg.

    Cada segmento tem a média removida e é multiplicado por `w`; ficam as NFFT/2 primeiras linhas da FFT.
    """
    p1 = np.asarray(p1, dtype=float).ravel()
    p2 = np.asarray(p2, dtype=float).ravel()
    w = np.asarray(w, dtype=float).ravel()
    if len(p1) < NFFT:
        raise ValueError(f"Sinal curto demais ({len(p1)} amostras) para NFFT = {NFFT}.")
    n = min(len(p1), len(p2))
    s1 = sliding_window_view(p1[:n], NFFT)[::step]
    s2 = sliding_window_view(p2[:n], NFFT)[::step]
    x1 = (s1 - s1.mean(axis=1, keepdims=True)) * w
    x2 = (s2 - s2.mean(axis=1, keepdims=True)) * w
    X1 = np.fft.fft(x1, NFFT, axis=1)[:, : NFFT // 2]
    X2 = np.fft.fft(x2, NFFT, axis=1)[:, : NFFT // 2]
    G11 = (X1 * np.conj(X1)).real.sum(axis=0)
    G22 = (X2 * np.conj(X2)).real.sum(axis=0)
    G12 = (X1 * np.conj(X2)).sum(axis=0)
    return G11, G22, G12, s1.shape[0]


def rms(x):
    x = np.asarray(x, dtype=float)
    return float(np.sqrt(np.mean(x ** 2)))
