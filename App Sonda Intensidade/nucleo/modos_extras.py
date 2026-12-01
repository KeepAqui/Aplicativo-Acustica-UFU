"""Modos A (absorção in situ), C (medição simples) e D (calibração cruzada) portados do AppICAquisição2.

Todas as funções recebem listas de "tomadas" 2×N já em PASCAL (volts × sensibilidade).
"""
import numpy as np
from scipy.signal import csd, welch, windows

P0 = 20e-6
OCT_IS = [125, 250, 500, 1000, 2000, 4000]
THIRD = [125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000]
THIRD_FULL = [50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600,
              2000, 2500, 3150, 4000, 5000, 6300, 8000]


def _band(f, y, centers, frac, op="mean"):
    r = 2 ** (1 / (2 * frac))
    out = []
    for fc in centers:
        m = (f >= fc / r) & (f < fc * r)
        if not m.any():
            out.append(np.nan if op == "mean" else 0.0)
        else:
            out.append(y[m].mean() if op == "mean" else y[m].sum())
    return np.array(out)


def _avg(lst, fs, n):
    g11 = g22 = g12 = 0
    for x in lst:
        f, a = welch(x[0], fs, "hann", n, n // 2)
        _, b = welch(x[1], fs, "hann", n, n // 2)
        _, c = csd(x[0], x[1], fs, "hann", n, n // 2)
        g11, g22, g12 = g11 + a, g22 + b, g12 + c
    k = len(lst)
    return f, g11 / k, g22 / k, g12 / k


def _nseg(listas, nfft):
    return min([nfft] + [x.shape[1] for lst in listas for x in lst])


def absorcao_in_situ(dl, sl, fs, nfft, l, d, c, ref_curve=None):
    """Modo A (Takahashi): coeficiente de absorção, impedância e bandas."""
    n = _nseg([dl, sl], nfft)
    f, d11, d22, d12 = _avg(dl, fs, n)
    _, s11, s22, s12 = _avg(sl, fs, n)
    Hd, Hs = d12 / (d11 + 1e-12), s12 / (s11 + 1e-12)
    H = np.sqrt(np.abs(Hd) / (np.abs(Hs) + 1e-12)) * np.exp(1j * np.angle(Hd * np.conj(Hs)) / 2)
    gd = np.abs(d12) ** 2 / (d11 * d22 + 1e-12)
    gs = np.abs(s12) ** 2 / (s11 * s22 + 1e-12)
    gam = np.clip(np.minimum(gd, gs), 0, 1)
    m = (f > 0) & (f <= 4000)
    f, H, gam = f[m], H[m], gam[m]
    k = 2 * np.pi * f / c
    x1 = l + d
    HI, HR = np.exp(-1j * k * d), np.exp(1j * k * d)
    R = (H - HI) / (HR - H + 1e-12) * np.exp(2j * k * x1)
    z = (1 + R) / (1 - R + 1e-12)
    alpha = np.clip(1 - np.abs(R) ** 2, 0, 1)
    fo, ft = np.array(OCT_IS), np.array(THIRD)
    ao, at = _band(f, alpha, fo, 1), _band(f, alpha, ft, 3)
    mpe = mape = None
    if ref_curve is not None and len(ref_curve) > 1:
        r = np.interp(fo, ref_curve[:, 0], ref_curve[:, 1])
        e = (ao - r) / (np.abs(r) + 1e-12) * 100
        mpe, mape = np.nanmean(e), np.nanmean(np.abs(e))
    return dict(f=f, gamma2=gam, z=z, alpha=alpha, f_oct=fo, alpha_oct=ao, f_third=ft,
                alpha_third=at, mpe=mpe, mape=mape, ref=ref_curve)


def medicao_simples(dl, fs, nfft, hc=None):
    """Modo C: PSD, SPL de banda estreita, 1/3 de oitava e global por microfone."""
    n = _nseg([dl], nfft)
    f, g11, g22, _ = _avg(dl, fs, n)
    df, corr = f[1] - f[0], False
    if hc is not None:
        h = np.interp(f, hc["f"], hc["Hc"].real) + 1j * np.interp(f, hc["f"], hc["Hc"].imag)
        h = np.where(np.abs(h) < 1e-6, 1.0, h)
        g22, corr = g22 / np.abs(h) ** 2, True
    f3 = np.array([c for c in THIRD_FULL if c * 2 ** (1 / 6) <= fs / 2])
    q = lambda g: 10 * np.log10(g / P0 ** 2 + 1e-30)
    b3 = lambda g: 10 * np.log10(_band(f, g * df, f3, 3, "sum") / P0 ** 2 + 1e-12)
    tot = lambda g: 10 * np.log10(np.sum(g * df) / P0 ** 2 + 1e-12)
    return dict(f=f, g11=g11, g22=g22, psd1=q(g11), psd2=q(g22), spl1=q(g11 * df), spl2=q(g22 * df),
                f_third=f3, l3_1=b3(g11), l3_2=b3(g22), tot1=tot(g11), tot2=tot(g22), corr=corr)


def calibracao_cruzada(dl, sl, fs, nfft):
    """Modo D: Hc = sqrt(H1d·conj(H1s)) → erro de ganho/fase entre os canais e coerência."""
    n = _nseg([dl, sl], nfft)
    f, d11, d22, d12 = _avg(dl, fs, n)
    _, s11, s22, s12 = _avg(sl, fs, n)
    H1d, H1s = d12 / (d11 + 1e-30), s12 / (s11 + 1e-30)
    Hc = np.sqrt(H1d * np.conj(H1s))
    gd = np.abs(d12) ** 2 / (d11 * d22 + 1e-30)
    gs = np.abs(s12) ** 2 / (s11 * s22 + 1e-30)
    return dict(f=f, Hc=Hc, gain_db=20 * np.log10(np.abs(Hc) + 1e-12), phase_deg=np.degrees(np.angle(Hc)),
                gamma2=np.clip(np.minimum(gd, gs), 0, 1))
