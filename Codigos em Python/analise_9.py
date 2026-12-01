# analise_9 COMPARATIVE_ANALYSIS_FIELDS fixes 15/09 (tradução de analise_9.m)
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter

from comum import PASTA_DADOS, carregar_txt as _carregar_txt, welch_cruzado

np.seterr(divide="ignore", invalid="ignore")

# Os arquivos .txt citados neste script estão na pasta de medição de 02-09-2026
# (não em mediçao_09-10-2026); se não existirem na pasta padrão, usa essa.
PASTA_ALT = PASTA_DADOS.parent / "mediçao_02-09-2026"


def carregar_txt(nome):
    if (PASTA_DADOS / nome).exists():
        return _carregar_txt(nome)
    return _carregar_txt(PASTA_ALT / nome)


def hanning(N):
    """hanning(N) do MATLAB: janela de Hann simétrica sem os zeros das pontas."""
    n = np.arange(1, N + 1)
    return 0.5 * (1 - np.cos(2 * np.pi * n / (N + 1)))


def fmt_fc(v):
    """Rótulo de frequência como num2str (inteiro sem casas decimais)."""
    return '%g' % v


# ----------------------------------
# Acquisition and Experiment Parameters
# ----------------------------------
sensibilidade1 = 19.9549
sensibilidade2 = 21.6398
d = 0.01          # mic spacing [m]
fs = 2 ** 14      # acquisition sample rate [Hz]
rho = 1.225       # air density [kg/m³]
c = 343           # speed of sound [m/s]
I0 = 1e-12        # reference intensity [W/m²]
P0 = 20e-6        # reference pressure [Pa]
NFFT_C = 2 ** 12  # FFT window size

# Welch Windowing and Normalization
w_C = hanning(NFFT_C)
w_norm = np.sum(w_C ** 2)
noverlap = NFFT_C // 2
step = NFFT_C - noverlap

# Factor 2 recovers the energy of the discarded negative half of the FFT.
fator_escala = 2 / (fs * w_norm)

# Frequency vector
df = fs / NFFT_C
f = np.arange(0, NFFT_C // 2) * df
f_use = f.copy()
f_use[0] = np.finfo(float).eps  # Prevent division by zero for intensity
f_corte = 15   # Hz (High-pass filter for mechanical noise)

# ----------------------------------------------------------------
# 1. SOUND PRESSURE - REFERENCE MICROPHONE (Channel 1 Only)
# ----------------------------------------------------------------
# Loading
Ref_L = carregar_txt('Ruido_Rosa_CampoLivre_aq2Pressao_c1.txt')
Ref_R = carregar_txt('Ruido_Rosa_CampoReverberante_aq2Pressao_c1.txt')

# Volts to Pa conversion
p_ref_L = Ref_L[:, 1] * sensibilidade1
p_ref_R = Ref_R[:, 1] * sensibilidade1

# Welch - Free Field (Outdoor)
G_ref_L_raw, _, _, n_seg_ref_L = welch_cruzado(p_ref_L, p_ref_L, NFFT_C, w_C, step)
G_ref_L = (G_ref_L_raw / n_seg_ref_L) * fator_escala

# Welch - Reverberant Field (Indoor)
G_ref_R_raw, _, _, n_seg_ref_R = welch_cruzado(p_ref_R, p_ref_R, NFFT_C, w_C, step)
G_ref_R = (G_ref_R_raw / n_seg_ref_R) * fator_escala

plt.figure(1)
plt.plot(f, 10 * np.log10(G_ref_L / (P0 ** 2)), 'b', linewidth=1.2, label='Free Field (Outdoor)')
plt.plot(f, 10 * np.log10(G_ref_R / (P0 ** 2)), 'r', linewidth=1.2, label='Reverberant Field (Indoor)')
plt.xlabel('Frequency [Hz]', fontsize=13)
plt.ylabel('Sound Pressure Level [dB]', fontsize=13)
plt.title('Sound Pressure (Reference Mic) - Outdoor vs Indoor (NFFT = %d)' % NFFT_C)
plt.legend(fontsize=12)
plt.xlim(0, 8100)
plt.grid(True)

# ----------------------------------------------------------------
# 2. SOUND PRESSURE - PROBE (With Explicit Swapping)
# ----------------------------------------------------------------
# ==================== FREE FIELD (OUTDOOR) ====================
CL_c1 = carregar_txt('Ruido_Rosa_CampoLivre_aq1_spacB_c1.txt')
CL_c2 = carregar_txt('Ruido_Rosa_CampoLivre_aq1_spacB_c2.txt')
CL_c1s = carregar_txt('Ruido_Rosa_CampoLivre_aq1_spacB_c1s.txt')
CL_c2s = carregar_txt('Ruido_Rosa_CampoLivre_aq1_spacB_c2s.txt')

p1_CL = CL_c1[:, 1] * sensibilidade1
p2_CL = CL_c2[:, 1] * sensibilidade2
p1s_CL = CL_c1s[:, 1] * sensibilidade1
p2s_CL = CL_c2s[:, 1] * sensibilidade2

# Welch Measure 1 (Normal)
G11_CL, G22_CL, G12_CL, n1_CL = welch_cruzado(p1_CL, p2_CL, NFFT_C, w_C, step)
G11_CL = (G11_CL / n1_CL) * fator_escala
G22_CL = (G22_CL / n1_CL) * fator_escala
G12_CL = (G12_CL / n1_CL) * fator_escala

# Welch Measure 2 (Swap)
G11s_CL, G22s_CL, G12s_CL, n2_CL = welch_cruzado(p1s_CL, p2s_CL, NFFT_C, w_C, step)
G11s_CL = (G11s_CL / n2_CL) * fator_escala
G22s_CL = (G22s_CL / n2_CL) * fator_escala
G12s_CL = (G12s_CL / n2_CL) * fator_escala

# Swapping Correction (Density average)
G11_corr_CL = (G11_CL + G11s_CL) / 2
G22_corr_CL = (G22_CL + G22s_CL) / 2
# Aplicação do método exato de Chung (Média Geométrica com Conjugado)
G12_corr_CL = np.sqrt(G12_CL * np.conj(G12s_CL))

# Probe average pressure in Free Field
G_sonda_CL = (G11_corr_CL + G22_corr_CL) / 2

# ==================== REVERBERANT FIELD (INDOOR) ====================
CR_c1 = carregar_txt('Ruido_Rosa_CampoReverberante_aq1_spacB_c1.txt')
CR_c2 = carregar_txt('Ruido_Rosa_CampoReverberante_aq1_spacB_c2.txt')
CR_c1s = carregar_txt('Ruido_Rosa_CampoReverberante_aq1_spacB_c1s.txt')
CR_c2s = carregar_txt('Ruido_Rosa_CampoReverberante_aq1_spacB_c2s.txt')

p1_CR = CR_c1[:, 1] * sensibilidade1
p2_CR = CR_c2[:, 1] * sensibilidade2
p1s_CR = CR_c1s[:, 1] * sensibilidade1
p2s_CR = CR_c2s[:, 1] * sensibilidade2

# Welch Measure 1 (Normal)
G11_CR, G22_CR, G12_CR, n1_CR = welch_cruzado(p1_CR, p2_CR, NFFT_C, w_C, step)
G11_CR = (G11_CR / n1_CR) * fator_escala
G22_CR = (G22_CR / n1_CR) * fator_escala
G12_CR = (G12_CR / n1_CR) * fator_escala

# Welch Measure 2 (Swap)
G11s_CR, G22s_CR, G12s_CR, n2_CR = welch_cruzado(p1s_CR, p2s_CR, NFFT_C, w_C, step)
G11s_CR = (G11s_CR / n2_CR) * fator_escala
G22s_CR = (G22s_CR / n2_CR) * fator_escala
G12s_CR = (G12s_CR / n2_CR) * fator_escala

# Swapping Correction (Density average)
G11_corr_CR = (G11_CR + G11s_CR) / 2
G22_corr_CR = (G22_CR + G22s_CR) / 2
# Aplicação do método exato de Chung (Média Geométrica com Conjugado)
G12_corr_CR = np.sqrt(G12_CR * np.conj(G12s_CR))

# Probe average pressure in Reverberant Field
G_sonda_CR = (G11_corr_CR + G22_corr_CR) / 2

plt.figure(2)
plt.plot(f, 10 * np.log10(G_sonda_CL / (P0 ** 2)), 'b', linewidth=1.2, label='Free Field (Outdoor)')
plt.plot(f, 10 * np.log10(G_sonda_CR / (P0 ** 2)), 'r', linewidth=1.2, label='Reverberant Field (Indoor)')
plt.xlabel('Frequency [Hz]')
plt.ylabel('Sound Pressure Level [dB]', fontsize=12)
plt.title('Sound Pressure (P-P Proobe) - Outdoor vs Indoor (NFFT = %d)' % NFFT_C)
plt.legend(fontsize=12)
plt.xlim(0, 8100)
plt.grid(True)

# ----------------------------------------------------------------
# 3. SOUND INTENSITY PER BIN (Fahy's Method)
# ----------------------------------------------------------------
# Free Field
I_CL = (1 / (rho * d * 2 * np.pi * f_use)) * np.imag(G12_corr_CL)
I_CL[f < f_corte] = 0  # Truncation
I_bin_CL = I_CL * df

# Reverberant Field
I_CR = (1 / (rho * d * 2 * np.pi * f_use)) * np.imag(G12_corr_CR)
I_CR[f < f_corte] = 0  # Truncation
I_bin_CR = I_CR * df

plt.figure(3)
plt.plot(f, 10 * np.log10(np.abs(I_bin_CL / I0)), 'b', linewidth=1.2, label='Free Field (Outdoor)')
plt.plot(f, 10 * np.log10(np.abs(I_bin_CR / I0)), 'r', linewidth=1.2, label='Reverberant Field (Indoor)')
plt.xlabel('Frequency [Hz]', fontsize=13)
plt.ylabel('Intensity Level [dB]', fontsize=13)
plt.title('Sound Intensity per Bin (Fahy) - Outdoor vs Indoor (NFFT = %d)' % NFFT_C)
plt.legend(fontsize=12)
plt.xlim(0, 8000)
plt.grid(True)

# ----------------------------------------------------------------
# 4. COHERENCE AND PHASE CALCULATION
# ----------------------------------------------------------------
# ==================== FREE FIELD (OUTDOOR) ====================
coe_1_CL = np.abs(G12_CL) ** 2 / (G11_CL * G22_CL)
coe_s_CL = np.abs(G12s_CL) ** 2 / (G11s_CL * G22s_CL)
coe_corr_CL = (coe_1_CL + coe_s_CL) / 2
fase_g12_corr_CL = np.angle(G12_corr_CL) * 180 / np.pi

# ==================== REVERBERANT FIELD (INDOOR) ====================
coe_1_CR = np.abs(G12_CR) ** 2 / (G11_CR * G22_CR)
coe_s_CR = np.abs(G12s_CR) ** 2 / (G11s_CR * G22s_CR)
coe_corr_CR = (coe_1_CR + coe_s_CR) / 2
fase_g12_corr_CR = np.angle(G12_corr_CR) * 180 / np.pi

fig4, (ax41, ax42) = plt.subplots(2, 1, num=4)
ax41.plot(f, coe_corr_CL, 'g', linewidth=1.2, label='Free Field (Outdoor)')
ax41.plot(f, coe_corr_CR, 'm', linewidth=1.2, label='Reverberant Field (Indoor)')
ax41.set_xlabel('Frequency [Hz]')
ax41.set_ylabel('Coherence')
ax41.set_title('Probe Coherence - Outdoor vs Indoor (NFFT = %d)' % NFFT_C)
ax41.legend(loc='lower left', fontsize=12)
ax41.set_xlim(0, 8100)
ax41.set_ylim(0, 1.05)
ax41.grid(True)

ax42.plot(f, fase_g12_corr_CL, 'g', linewidth=1.2, label='Free Field (Outdoor)')
ax42.plot(f, fase_g12_corr_CR, 'm', linewidth=1.2, label='Reverberant Field (Indoor)')
ax42.set_xlabel('Frequency [Hz]', fontsize=13)
ax42.set_ylabel('Phase [Degrees]', fontsize=13)
ax42.set_title('Cross-Spectral Density Phase - Outdoor vs Indoor (NFFT = %d)' % NFFT_C, fontsize=13)
ax42.legend(loc='upper left', fontsize=12)
ax42.set_xlim(0, 8100)
ax42.grid(True)

# ----------------------------------------------------------------
# 5. 1/3 OCTAVE BAND ANALYSIS (Frequency-Domain Integration)
# ----------------------------------------------------------------
print('Calculating 1/3 Octave Bands via Frequency-Domain Integration...')

# Standard nominal 1/3 Octave Center Frequencies (Hz)
# Bounded 50 Hz to 5000 Hz to avoid DC noise and spatial aliasing
fc_nominal = np.array([50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500,
                       630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000])
num_bands = len(fc_nominal)

# Pre-allocate arrays
L_ref_1_3_CL = np.zeros(num_bands);   L_ref_1_3_CR = np.zeros(num_bands)
L_sonda_1_3_CL = np.zeros(num_bands); L_sonda_1_3_CR = np.zeros(num_bands)
L_I_1_3_CL = np.zeros(num_bands);     L_I_1_3_CR = np.zeros(num_bands)
coe_1_3_CL = np.zeros(num_bands);     coe_1_3_CR = np.zeros(num_bands)
fase_1_3_CL = np.zeros(num_bands);    fase_1_3_CR = np.zeros(num_bands)

for i in range(num_bands):
    fc = fc_nominal[i]
    f_lower = fc * 2 ** (-1 / 6)
    f_upper = fc * 2 ** (1 / 6)
    idx_band = (f >= f_lower) & (f < f_upper)

    # Fig 5: Reference Pressure (Sum energy, convert to dB)
    L_ref_1_3_CL[i] = 10 * np.log10(np.sum(G_ref_L[idx_band] * df) / P0 ** 2)
    L_ref_1_3_CR[i] = 10 * np.log10(np.sum(G_ref_R[idx_band] * df) / P0 ** 2)

    # Fig 6: Probe Pressure (Sum energy, convert to dB)
    L_sonda_1_3_CL[i] = 10 * np.log10(np.sum(G_sonda_CL[idx_band] * df) / P0 ** 2)
    L_sonda_1_3_CR[i] = 10 * np.log10(np.sum(G_sonda_CR[idx_band] * df) / P0 ** 2)

    # Fig 7: Intensity (Sum linear intensity, convert absolute to dB)
    L_I_1_3_CL[i] = 10 * np.log10(np.abs(np.sum(I_bin_CL[idx_band])) / I0)
    L_I_1_3_CR[i] = 10 * np.log10(np.abs(np.sum(I_bin_CR[idx_band])) / I0)

    # Fig 8: Coherence & Phase (Mean within the band)
    coe_1_3_CL[i] = np.mean(coe_corr_CL[idx_band])
    coe_1_3_CR[i] = np.mean(coe_corr_CR[idx_band])
    fase_1_3_CL[i] = np.mean(fase_g12_corr_CL[idx_band])
    fase_1_3_CR[i] = np.mean(fase_g12_corr_CR[idx_band])


def formata_eixo_terco(ax):
    """set(gca,'XTick',fc_nominal,'XTickLabel',fc_nominal); xtickangle(45)"""
    ax.xaxis.set_major_locator(FixedLocator(fc_nominal))
    ax.xaxis.set_major_formatter(FixedFormatter([fmt_fc(v) for v in fc_nominal]))
    ax.xaxis.set_minor_locator(FixedLocator([]))
    plt.setp(ax.get_xticklabels(), rotation=45)


# ==================== PLOTTING 1/3 OCTAVE RESULTS ====================
plt.figure(5)
plt.semilogx(fc_nominal, L_ref_1_3_CL, 'b-o', linewidth=1.2, markerfacecolor='b', label='Free Field (Outdoor)')
plt.semilogx(fc_nominal, L_ref_1_3_CR, 'r-o', linewidth=1.2, markerfacecolor='r', label='Reverberant Field (Indoor)')
plt.xlabel('1/3 Octave Center Frequency [Hz]', fontsize=12)
plt.ylabel('Sound Pressure Level [dB]', fontsize=12)
plt.title('1/3 Octave: Sound Pressure (Ref Mic) - Outdoor vs Indoor', fontsize=13)
plt.legend(loc='lower left', fontsize=13)
plt.grid(True); plt.xlim(40, 6000); formata_eixo_terco(plt.gca())

plt.figure(6)
plt.semilogx(fc_nominal, L_sonda_1_3_CL, 'b-o', linewidth=1.2, markerfacecolor='b', label='Free Field (Average)')
plt.semilogx(fc_nominal, L_sonda_1_3_CR, 'r-o', linewidth=1.2, markerfacecolor='r', label='Reverberant Field (Average)')
plt.xlabel('1/3 Octave Center Frequency [Hz]', fontsize=12)
plt.ylabel('Sound Pressure Level [dB]', fontsize=12)
plt.title('1/3 Octave: Sound Pressure (Corrected Probe) - Outdoor vs Indoor', fontsize=13)
plt.legend(loc='lower left', fontsize=13)
plt.grid(True); plt.xlim(40, 6000); formata_eixo_terco(plt.gca())

plt.figure(7)
plt.semilogx(fc_nominal, L_I_1_3_CL, 'b-o', linewidth=1.2, markerfacecolor='b', label='Free Field (Outdoor)')
plt.semilogx(fc_nominal, L_I_1_3_CR, 'r-o', linewidth=1.2, markerfacecolor='r', label='Reverberant Field (Indoor)')
plt.xlabel('1/3 Octave Center Frequency [Hz]', fontsize=12)
plt.ylabel('Intensity Level [dB]', fontsize=12)
plt.title('1/3 Octave: Sound Intensity (Fahy) - Outdoor vs Indoor', fontsize=13)
plt.legend(loc='lower right', fontsize=13)
plt.grid(True); plt.xlim(40, 6000); formata_eixo_terco(plt.gca())

fig8, (ax81, ax82) = plt.subplots(2, 1, num=8)
ax81.semilogx(fc_nominal, coe_1_3_CL, 'g-o', linewidth=1.2, label='Free Field')
ax81.semilogx(fc_nominal, coe_1_3_CR, 'm-o', linewidth=1.2, label='Reverberant Field')
ax81.set_xlabel('1/3 Octave Center Frequency [Hz]', fontsize=12)
ax81.set_ylabel('Coherence', fontsize=12)
ax81.set_title('1/3 Octave: Probe Coherence - Outdoor vs Indoor', fontsize=12)
ax81.legend(loc='lower left', fontsize=13)
ax81.grid(True); ax81.set_xlim(40, 6000); ax81.set_ylim(0, 1.1); formata_eixo_terco(ax81)

ax82.semilogx(fc_nominal, fase_1_3_CL, 'g-o', linewidth=1.2, label='Free Field')
ax82.semilogx(fc_nominal, fase_1_3_CR, 'm-o', linewidth=1.2, label='Reverberant Field')
ax82.set_xlabel('1/3 Octave Center Frequency [Hz]', fontsize=12)
ax82.set_ylabel('Phase [Degrees]', fontsize=12)
ax82.set_title('1/3 Octave: Cross-Spectral Phase - Outdoor vs Indoor', fontsize=12)
ax82.legend(loc='lower left', fontsize=13)
ax82.grid(True); ax82.set_xlim(40, 6000); ax82.set_ylim(-60, 10); formata_eixo_terco(ax82)

# ============================================================
# MÉDIAS E DIFERENÇAS ENTRE CAMPO LIVRE E CAMPO REVERBERANTE
# (INTEGRAÇÃO GLOBAL COM LIMITES DE FREQUÊNCIA 50 Hz - 5000 Hz)
# ============================================================

# Mask to avoid low-freq noise and high-freq spatial aliasing (10mm probe)
f_min = 50    # Hz
f_max = 2000  # Hz
valid_idx = (f >= f_min) & (f <= f_max)

# ----------------------------
# 1. MICROFONE DE REFERÊNCIA
# ----------------------------
# Sum only the valid frequency bins
Total_P2_ref_L = np.sum(G_ref_L[valid_idx] * df)
Total_P2_ref_R = np.sum(G_ref_R[valid_idx] * df)

L_ref_total_L = 10 * np.log10(Total_P2_ref_L / P0 ** 2)
L_ref_total_R = 10 * np.log10(Total_P2_ref_R / P0 ** 2)
Delta_ref = L_ref_total_L - L_ref_total_R

# ----------------------------
# 2. SONDA
# ----------------------------
# Sum only the valid frequency bins
Total_P2_CL = np.sum(G_sonda_CL[valid_idx] * df)
Total_P2_CR = np.sum(G_sonda_CR[valid_idx] * df)

L_sonda_total_CL = 10 * np.log10(Total_P2_CL / P0 ** 2)
L_sonda_total_CR = 10 * np.log10(Total_P2_CR / P0 ** 2)
Delta_sonda = L_sonda_total_CL - L_sonda_total_CR

# ----------------------------
# 3. INTENSIDADE
# ----------------------------
# Sum linear energy first, ONLY for valid bins, then log10
Total_I_CL = np.sum(I_bin_CL[valid_idx])
Total_I_CR = np.sum(I_bin_CR[valid_idx])

L_inten_total_CL = 10 * np.log10(np.abs(Total_I_CL) / I0)
L_inten_total_CR = 10 * np.log10(np.abs(Total_I_CR) / I0)
Delta_intensidade = L_inten_total_CL - L_inten_total_CR

# ============================================================
# RESULTADOS
# ============================================================
print('\n============================================')
print(' INTEGRAÇÃO GLOBAL (Banda Válida: %d a %d Hz)' % (f_min, f_max))
print('============================================')

print('\n--- MICROFONE DE REFERÊNCIA ---')
print('Nível Global Campo Livre (CL)       : %.2f dB' % L_ref_total_L)
print('Nível Global Campo Reverberante (CR): %.2f dB' % L_ref_total_R)
print('Diferença CL - CR                   : %.2f dB' % Delta_ref)

print('\n--- SONDA (Pressão Média) ---')
print('Nível Global Campo Livre (CL)       : %.2f dB' % L_sonda_total_CL)
print('Nível Global Campo Reverberante (CR): %.2f dB' % L_sonda_total_CR)
print('Diferença CL - CR                   : %.2f dB' % Delta_sonda)

print('\n--- INTENSIDADE ATIVA NORMAL ---')
print('Nível Global Campo Livre (CL)       : %.2f dB' % L_inten_total_CL)
print('Nível Global Campo Reverberante (CR): %.2f dB' % L_inten_total_CR)
print('Diferença CL - CR                   : %.2f dB' % Delta_intensidade)

print('\n============================================')

# ----------------------------------------------------------------
# 6. FIELD PRESSURE-INTENSITY INDICATOR (Delta_pI or F2)
# ----------------------------------------------------------------
print('Calculating Field Pressure-Intensity Indicator (Delta_pI)...')

# The indicator is simply the difference between the mean pressure level
# and the active intensity level in each band.
Delta_pI_CL = L_sonda_1_3_CL - L_I_1_3_CL
Delta_pI_CR = L_sonda_1_3_CR - L_I_1_3_CR

fig9, ax9 = plt.subplots(num=9)
x = np.arange(1, num_bands + 1)
larg = 0.8 / 2  # largura de cada barra (grouped, largura total 0.8 como no MATLAB)
ax9.bar(x - larg / 2, Delta_pI_CL, larg, color='b', label='Free Field (Outdoor)')
ax9.bar(x + larg / 2, Delta_pI_CR, larg, color='r', label='Reverberant Field (Indoor)')

ax9.set_xticks(x)
ax9.set_xticklabels([fmt_fc(v) for v in fc_nominal], rotation=45)
ax9.set_xlabel('1/3 Octave Center Frequency [Hz]', fontsize=12)
ax9.set_ylabel(r'$\Delta_{pI}$ = $L_p$ - $L_I$ [dB]', fontsize=12)
ax9.set_title(r'Pressure-Intensity Field Indicator ($\Delta_{pI}$) - Reactivity of Field', fontsize=13)

# Add a hypothetical dynamic capability line (L_d) just for visual reference
# Assuming a typical PRI (delta_pI0) of 14 dB, and an ISO 9614 bias factor of 7 dB
ax9.axhline(14 - 7, ls='--', color='g', lw=1.5, label='ISO 9614 Engineering Limit (Hypothetical 7 dB)')
ax9.set_xlim(0.5, num_bands + 0.5)
ax9.legend(loc='upper right', fontsize=12)
ax9.grid(True)

# ---------- formatação figuras
# (O laço `for i = length(allFigs):1` do original nunca executa, então nenhuma
#  formatação em negrito é aplicada; mantido apenas o grid final da figura atual.)
ax9.grid(True, color=(0.15, 0.15, 0.15), alpha=0.5, linestyle='-')

# ---------- impressão figuras (comentado no original)

if __name__ == "__main__":
    plt.show()
