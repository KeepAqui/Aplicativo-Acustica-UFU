"""Calibração do microfone com calibrador de 114 dB (lógica de 02_calibra_mic.py / calibra_mic.m)."""
import numpy as np

from .comum import rms, sinal_volts

P_REF = 20e-6


def calcular_sensibilidade(volts, nivel=114.0):
    """Sensibilidade em Pa/V a partir da gravação do calibrador (volts, rms).

    Devolve dict com `fator` (Pa/V), `rms_v`, `p_rms_ref` (Pa) e `nivel_recalc` (dB).
    """
    v = sinal_volts(volts)
    v = v - v.mean()
    p_rms_ref = P_REF * 10 ** (nivel / 20)
    rv = rms(v)
    if rv <= 0:
        raise ValueError("Sinal nulo: nada foi gravado no canal.")
    fator = p_rms_ref / rv
    return dict(fator=fator, rms_v=rv, p_rms_ref=p_rms_ref,
                nivel_recalc=20 * np.log10(rms(v * fator) / P_REF))


def espectro_calibrador(volts, fs, f_cal=1000.0):
    """(f, amplitude em V) para conferir o tom de 1 kHz; devolve também a frequência do pico."""
    v = sinal_volts(volts)
    v = v - v.mean()
    w = np.hanning(len(v))
    X = np.abs(np.fft.rfft(v * w)) * 2 / w.sum()
    f = np.fft.rfftfreq(len(v), 1 / fs)
    faixa = (f > f_cal * 0.5) & (f < f_cal * 1.5)
    f_pico = f[faixa][np.argmax(X[faixa])] if faixa.any() else float("nan")
    return f, X, f_pico
