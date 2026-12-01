"""Tradução de analise_spacers_coe.m

Adaptação Sonda multi spacer - Análise Completa de Coerência
Gráfico 1 (Cima): 1/3 Oitava (IEC 61260 Classe 1, Zero-Phase) com NFFT = 4096
Gráfico 2 (Baixo): Banda Estreita Padrão com NFFT = 1024
"""
import warnings

import matplotlib.pyplot as plt
import numpy as np
from scipy import signal

from comum import carregar_txt, welch_cruzado


def hanning(N):
    """hanning(N) do MATLAB (janela de Hann simétrica SEM os extremos nulos)."""
    return 0.5 * (1 - np.cos(2 * np.pi * np.arange(1, N + 1) / (N + 1)))


# ------------------------------------
# Parâmetros Iniciais Globais
# ------------------------------------
sensibilidade1 = 19.8922
sensibilidade2 = 21.6250
fs = 2 ** 14       # sample rate [Hz] = 16384

# --- Parâmetros Welch para Subplot 1 (1/3 Oitava) ---
NFFT_1 = 2 ** 12   # Resolução fina de 4 Hz para criar a máscara do filtro
w_1 = hanning(NFFT_1)
step_1 = NFFT_1 - NFFT_1 // 2
df_1 = fs / NFFT_1
f_1 = np.arange(NFFT_1 // 2) * df_1
w_norm_1 = np.sum(w_1 ** 2)
fator_escala_1 = 2 / (fs * w_norm_1)

# --- Parâmetros Welch para Subplot 2 (Banda Estreita) ---
NFFT_2 = 2 ** 12   # Resolução original solicitada
w_2 = hanning(NFFT_2)
step_2 = NFFT_2 - NFFT_2 // 2
df_2 = fs / NFFT_2
f_2 = np.arange(NFFT_2 // 2) * df_2

# ------------------------------------
# Frequências de 1/3 de Oitava (IEC 61260)
# ------------------------------------
f_centre = np.array([20, 25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315,
                     400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000])

# Limites exatos (Base 2) para as frequências
f_min = f_centre / (2 ** (1 / 6))
f_max = f_centre * (2 ** (1 / 6))

# ------------------------------------
# Configuração dos Dados
# ------------------------------------
d_list = [0.00685, 0.01035, 0.04820]
d_labels = ['6.85 mm', '10.35 mm', '48.2 mm']
cores = ['b', 'r', 'g']
marcadores = ['o', 's', '^']

arquivos = [
    ['Ruido_Rosa_CampoReverb_aq2_6mm_ch1.txt', 'Ruido_Rosa_CampoReverb_aq2_6mm_ch2.txt', 'Ruido_Rosa_CampoReverb_aq2_6mm_ch1s.txt', 'Ruido_Rosa_CampoReverb_aq2_6mm_ch2s.txt'],
    ['Ruido_Rosa_CampoReverb_aq2_10mm_ch1.txt', 'Ruido_Rosa_CampoReverb_aq2_10mm_ch2.txt', 'Ruido_Rosa_CampoReverb_aq2_10mm_ch1s.txt', 'Ruido_Rosa_CampoReverb_aq2_10mm_ch2s.txt'],
    ['Ruido_Rosa_CampoReverb_aq2_48mm_ch1.txt', 'Ruido_Rosa_CampoReverb_aq2_48mm_ch2.txt', 'Ruido_Rosa_CampoReverb_aq2_48mm_ch1s.txt', 'Ruido_Rosa_CampoReverb_aq2_48mm_ch2s.txt'],
]

# Abre UMA única janela grande
fig = plt.figure(num='Análise de Coerência - Sonda Multi Spacer', figsize=(9, 8))
ax1 = fig.add_subplot(2, 1, 1)
ax2 = fig.add_subplot(2, 1, 2)

bandas_validas = []

# ------------------------------------
# Processamento e Plotagem
# ------------------------------------
for i in range(len(d_list)):

    # --- 1. Carregando os dados ---
    A = carregar_txt(arquivos[i][0])
    B = carregar_txt(arquivos[i][1])
    As = carregar_txt(arquivos[i][2])
    Bs = carregar_txt(arquivos[i][3])

    p1 = A[:, 1] * sensibilidade1
    p2 = B[:, 1] * sensibilidade2
    p1s = As[:, 1] * sensibilidade1
    p2s = Bs[:, 1] * sensibilidade2

    # =====================================================================
    # ANÁLISE 1: Filtros de 1/3 de Oitava IEC 61260 (NFFT_1 = 4096)
    # =====================================================================
    G11_1, G22_1, G12_1, n_seg1 = welch_cruzado(p1, p2, NFFT_1, w_1, step_1)
    G11s_1, G22s_1, G12s_1, n_segs1 = welch_cruzado(p1s, p2s, NFFT_1, w_1, step_1)

    G11_1 = (G11_1 / n_seg1) * fator_escala_1
    G22_1 = (G22_1 / n_seg1) * fator_escala_1
    G12_1 = (G12_1 / n_seg1) * fator_escala_1
    G11s_1 = (G11s_1 / n_segs1) * fator_escala_1
    G22s_1 = (G22s_1 / n_segs1) * fator_escala_1
    G12s_1 = (G12s_1 / n_segs1) * fator_escala_1

    G11_corr_1 = (G11_1 + G11s_1) / 2
    G22_corr_1 = (G22_1 + G22s_1) / 2
    G12_corr_1 = np.sqrt(G12_1 * np.conj(G12s_1))   # raiz complexa (ramo principal, como no MATLAB)

    coe_oct_temp = []
    bandas_validas_temp = []

    for band in range(len(f_centre)):
        if f_max[band] >= (fs / 2):
            if i == 0:
                warnings.warn('Banda de %.0f Hz ignorada devido ao limite de Nyquist.' % f_centre[band])
            continue
        bandas_validas_temp.append(f_centre[band])

        Wn = np.array([f_min[band], f_max[band]]) / (fs / 2)
        B_filt, A_filt = signal.butter(3, Wn, btype='bandpass')
        _, H_filt = signal.freqz(B_filt, A_filt, worN=f_1, fs=fs)
        Filtro_ZeroPhase = np.abs(H_filt) ** 2

        G11_band = np.sum(G11_corr_1 * Filtro_ZeroPhase) * df_1
        G22_band = np.sum(G22_corr_1 * Filtro_ZeroPhase) * df_1
        G12_band = np.sum(G12_corr_1 * Filtro_ZeroPhase) * df_1

        if G11_band > 0 and G22_band > 0:
            coe_oct_temp.append(np.abs(G12_band) ** 2 / (G11_band * G22_band))
        else:
            coe_oct_temp.append(0)

    # Plota no Gráfico de Cima
    ax1.semilogx(bandas_validas_temp, coe_oct_temp, '-' + marcadores[i] + cores[i], linewidth=1.5,
                 markerfacecolor=cores[i], label='d = ' + d_labels[i])
    bandas_validas = bandas_validas_temp

    # =====================================================================
    # ANÁLISE 2: Banda Estreita Padrão (NFFT_2 = 1024)
    # =====================================================================
    G11_2, G22_2, G12_2, _ = welch_cruzado(p1, p2, NFFT_2, w_2, step_2)
    G11s_2, G22s_2, G12s_2, _ = welch_cruzado(p1s, p2s, NFFT_2, w_2, step_2)

    coe_1 = np.abs(G12_2) ** 2 / (G11_2 * G22_2)
    coe_s = np.abs(G12s_2) ** 2 / (G11s_2 * G22s_2)
    coe_corr_2 = (coe_1 + coe_s) / 2

    # Plota no Gráfico de Baixo
    ax2.plot(f_2, coe_corr_2, cores[i], linewidth=1.2, label='d = ' + d_labels[i])

# ------------------------------------
# Estética Subplot 1 (1/3 Oitava)
# ------------------------------------
bandas_validas = np.array(bandas_validas)
ax1.set_xlabel('Frequência Central de 1/3 de Oitava [Hz]')
ax1.set_ylabel(r'Coerência ($\gamma^2$)')
ax1.set_title('Coerência com Filtros IEC 61260 (Classe 1, Zero-Phase)')
ax1.grid(True)
ax1.set_xlim(20, bandas_validas[-1])
ax1.set_ylim(0, 1.05)
# MATLAB: bandas_validas([1, 4, 7, ..., 25, end]) (1-based) -> índices 0-based
idx_ticks = [0, 3, 6, 9, 12, 15, 18, 21, 24, -1]
ax1.set_xticks(bandas_validas[idx_ticks])
ax1.set_xticklabels(['%g' % v for v in bandas_validas[idx_ticks]])
ax1.minorticks_off()
ax1.axhline(0.95, linestyle='--', color='k')   # yline(0.95, '--k', ...)
ax1.text(0.01, 0.95, r'Coerência aceitável ($\gamma^2$ = 0.95)', transform=ax1.get_yaxis_transform(),
         ha='left', va='bottom')
ax1.legend(loc='lower left')

# ------------------------------------
# Estética Subplot 2 (Banda Estreita)
# ------------------------------------
ax2.set_xlabel('Frequência [Hz]')
ax2.set_ylabel('Coerência')
ax2.set_title('Comparação de Coerência em Banda Estreita (NFFT = 1024)')
ax2.grid(True)
ax2.set_xlim(0, 8200)
ax2.set_ylim(0, 1.05)
ax2.legend(loc='lower left')

fig.tight_layout()
plt.show()
