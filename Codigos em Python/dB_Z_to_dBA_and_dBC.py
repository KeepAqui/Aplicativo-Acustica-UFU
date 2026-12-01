"""Tradução de dB_Z_to_dBA_and_dBC.m

SPL SPECTRA: Z, A and C weighting
Two microphones / channels
"""
import matplotlib.pyplot as plt
import numpy as np
from scipy import signal

from comum import carregar_txt, welch_cruzado


def hann(N):
    """hann(N) do MATLAB (janela simétrica, extremos nulos)."""
    return signal.get_window('hann', N, fftbins=False)


# -------------------- Constants ----------------------------

sensibilidade1 = 19.8458   # Channel 1 sensitivity [Pa/V]
sensibilidade2 = 21.5195   # Channel 2 sensitivity [Pa/V]

fs = 2 ** 14               # Sampling frequency [Hz]
P0 = 20e-6                 # Reference pressure [Pa]

NFFT = 2 ** 11

# -------------------- Load data -----------------------------

files = [
    'XX114_sem_bocal_c1.txt',
    'XX114_sem_bocal_c2.txt',
]

A = carregar_txt(files[0])
B = carregar_txt(files[1])

# Time-domain pressure signals [Pa]
p1 = A[:, 1] * sensibilidade1
p2 = B[:, 1] * sensibilidade2


# -------------------- Welch parameters ----------------------

window = hann(NFFT)
noverlap = NFFT // 2
step = NFFT - noverlap


# -------------------- Welch PSD -----------------------------

# Your custom function
G11, G22, G12, n_seg = welch_cruzado(p1, p2, NFFT, window, step)

# PSD normalization
w_norm = np.sum(window ** 2)

factor = 2 / (fs * w_norm)

G11 = (G11 / n_seg) * factor
G22 = (G22 / n_seg) * factor
G12 = (G12 / n_seg) * factor


# -------------------- Frequency vector ----------------------

df = fs / NFFT

# Assuming G11/G22 contain the positive-frequency bins
f = np.arange(NFFT // 2) * df


# ============================================================
# FREQUENCY WEIGHTING CURVES
# ============================================================

f2 = f ** 2


# -------------------- A-weighting ----------------------------

with np.errstate(divide='ignore'):   # f = 0 Hz -> -Inf, como no MATLAB
    Aweight = 2.0 + 20 * np.log10(
        (12200 ** 2 * f2 ** 2) /
        ((f2 + 20.6 ** 2) *
         np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) *
         (f2 + 12200 ** 2)))


    # -------------------- C-weighting ----------------------------

    Cweight = 20 * np.log10(
        (12200 ** 2 * f2) /
        ((f2 + 20.6 ** 2) * (f2 + 12200 ** 2)))

# C-weighting normalization
Cweight = Cweight + 0.06


# ============================================================
# CONVERT PSD TO SPECTRAL SPL
# ============================================================

# Convert PSD [Pa^2/Hz] to pressure in each FFT bin [Pa]
#
# sqrt(G * df) = RMS pressure contained in that frequency bin

Lp1_Z = 10 * np.log10((G11 * df) / P0 ** 2)
Lp2_Z = 10 * np.log10((G22 * df) / P0 ** 2)


# -------------------- Apply weighting -----------------------

Lp1_A = Lp1_Z + Aweight
Lp1_C = Lp1_Z + Cweight

Lp2_A = Lp2_Z + Aweight
Lp2_C = Lp2_Z + Cweight


# ============================================================
# PLOT
# ============================================================

fig = plt.figure(facecolor='w')

# ============================================================
# CHANNEL 1
# ============================================================

plt.subplot(2, 1, 1)

plt.plot(f, Lp1_Z, 'b', linewidth=1.2)

plt.plot(f, Lp1_A, 'g', linewidth=1.2)

# plt.plot(f, Lp1_C, 'r', linewidth=1.2)

plt.grid(True)

plt.xlabel('Frequency [Hz]')
plt.ylabel('SPL [dB]')

plt.title('Microphone / Channel 1')

# No MATLAB a legenda tem 3 rótulos, mas só 2 curvas existem no canal 1 (a de C está comentada)
plt.legend(['Z / Linear', 'A-weighted', 'C-weighted'], loc='best')

plt.xlim(20, fs / 2)


# ============================================================
# CHANNEL 2
# ============================================================

plt.subplot(2, 1, 2)

plt.plot(f, Lp2_Z, 'b', linewidth=1.2)

plt.plot(f, Lp2_A, 'g', linewidth=1.2)

plt.plot(f, Lp2_C, 'r', linewidth=1.2)

plt.grid(True)

plt.xlabel('Frequency [Hz]')
plt.ylabel('SPL [dB]')

plt.title('Microphone / Channel 2')

plt.legend(['Z / Linear', 'A-weighted', 'C-weighted'], loc='best')

plt.xlim(20, fs / 2)

plt.show()
