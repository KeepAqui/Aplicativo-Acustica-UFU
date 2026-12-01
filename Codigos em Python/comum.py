"""Funções comuns usadas pelas traduções Python dos códigos MATLAB da sonda de intensidade.

Equivalentes de: welch_cruzado.m, filtro_terc.m, plotData.m (callback), load(...txt).
"""
from pathlib import Path

import numpy as np
from scipy import signal

# Pasta com os dados (.txt, .wav, .xlsx) originais usados pelos scripts MATLAB.
RAIZ = Path(__file__).resolve().parent.parent
PASTA_DADOS = RAIZ / "codigos_sonda_indensidade_jose" / "mediçao_09-10-2026"


def caminho_dados(nome: str) -> Path:
    """Caminho completo de um arquivo de dados da pasta de medição."""
    return PASTA_DADOS / nome


def carregar_txt(nome) -> np.ndarray:
    """Equivalente a `load arquivo.txt` do MATLAB (matriz numérica, colunas separadas por espaço/tab)."""
    p = Path(nome)
    if not p.is_absolute():
        p = caminho_dados(str(nome))
    return np.loadtxt(p)


def welch_cruzado(p1, p2, NFFT, w, step):
    """Equivalente a welch_cruzado.m.

    Retorna G11, G22, G12 (somas, NÃO médias, como no original) com NFFT/2 pontos e n_seg.
    Obs.: G12 = X1 * conj(X2), igual ao MATLAB.
    """
    p1 = np.asarray(p1, dtype=float).ravel()
    p2 = np.asarray(p2, dtype=float).ravel()
    w = np.asarray(w, dtype=float).ravel()
    G11 = np.zeros(NFFT // 2)
    G22 = np.zeros(NFFT // 2)
    G12 = np.zeros(NFFT // 2, dtype=complex)
    n_seg = 0
    for k in range(0, len(p1) - NFFT + 1, step):
        idx = slice(k, k + NFFT)
        x1 = (p1[idx] - p1[idx].mean()) * w
        x2 = (p2[idx] - p2[idx].mean()) * w
        X1 = np.fft.fft(x1, NFFT)[: NFFT // 2]
        X2 = np.fft.fft(x2, NFFT)[: NFFT // 2]
        G11 += (X1 * np.conj(X1)).real
        G22 += (X2 * np.conj(X2)).real
        G12 += X1 * np.conj(X2)
        n_seg += 1
    return G11, G22, G12, n_seg


def filtro_terc(sc, np_ordem, f_c, fs):
    """Equivalente a filtro_terc.m: passa-banda Butterworth de 1/3 de oitava (0.77*fc a 1.23*fc)."""
    B, A = signal.butter(np_ordem, np.array([0.77, 1.23]) * f_c * 2.0 / fs, btype="bandpass")
    return signal.lfilter(B, A, sc)


def rms(x):
    """Equivalente ao rms() do MATLAB."""
    x = np.asarray(x, dtype=float)
    return float(np.sqrt(np.mean(x ** 2)))
