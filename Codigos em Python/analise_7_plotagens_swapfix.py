# COMPARATIVE_ANALYSIS_FIELDS_EXPLICIT  03/09  (tradução de analise_7_plotagens_swapfix.m)
import numpy as np
import matplotlib.pyplot as plt

from comum import carregar_txt, welch_cruzado, filtro_terc

plt.close('all')


def hanning(N):
    """hanning(N) do MATLAB: Hann simétrica SEM os zeros das pontas (difere de scipy.signal.windows.hann)."""
    n = np.arange(1, N + 1)
    return 0.5 * (1 - np.cos(2 * np.pi * n / (N + 1)))


EPS = np.finfo(float).eps

# ###################################
# Acquisition and Experiment Parameters
# ###################################
sensibilidade1 = 19.9549
sensibilidade2 = 21.6398
d = 0.01        # mic spacing [m]
fs = 2 ** 14    # acquisition sample rate [Hz]
rho = 1.225     # air density [kg/m³]
c = 343         # speed of sound [m/s]
I0 = 1e-12      # reference intensity [W/m²]
P0 = 20e-6      # reference pressure [Pa]
NFFT_C = 2 ** 10  # FFT window size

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
f_use[0] = EPS  # Prevent division by zero for intensity
f_corte = 15    # Hz (High-pass filter for mechanical noise)

# ###############################################################################
# 1. SOUND PRESSURE - REFERENCE MICROPHONE (Channel 1 Only)
# ###############################################################################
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
plt.plot(f, 10 * np.log10(G_ref_L / (P0 ** 2)), 'b', linewidth=1.2)
plt.plot(f, 10 * np.log10(G_ref_R / (P0 ** 2)), 'r', linewidth=1.2)
plt.xlabel('Frequency [Hz]', fontsize=13)
plt.ylabel('Sound Pressure Level [dB]', fontsize=13)
plt.title('Sound Pressure (Reference Mic) - Outdoor vs Indoor (NFFT = %d)' % NFFT_C)
plt.legend(['Free Field (Outdoor)', 'Reverberant Field (Indoor)'], fontsize=13)
plt.xlim([0, 8100])
plt.grid(True)

# ###############################################################################
# 2. SOUND PRESSURE - PROBE (With Explicit Swapping)
# ###############################################################################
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
plt.plot(f, 10 * np.log10(G_sonda_CL / (P0 ** 2)), 'b', linewidth=1.2)
plt.plot(f, 10 * np.log10(G_sonda_CR / (P0 ** 2)), 'r', linewidth=1.2)
plt.xlabel('Frequency [Hz]')
plt.ylabel('Sound Pressure Level [dB]', fontsize=12)
plt.title('Sound Pressure (P-P Proobe) - Outdoor vs Indoor (NFFT = %d)' % NFFT_C)
plt.legend(['Free Field (Outdoor)', 'Reverberant Field (Indoor)'], fontsize=12)
plt.xlim([0, 8100])
plt.grid(True)

# ###############################################################################
# 3. SOUND INTENSITY PER BIN (Fahy's Method)
# ###############################################################################
# Free Field
I_CL = (1 / (rho * d * 2 * np.pi * f_use)) * np.imag(G12_corr_CL)
I_CL[f < f_corte] = I0  # Truncation
I_bin_CL = I_CL * df

# Reverberant Field
I_CR = (1 / (rho * d * 2 * np.pi * f_use)) * np.imag(G12_corr_CR)
I_CR[f < f_corte] = I0  # Truncation
I_bin_CR = I_CR * df

plt.figure(3)
plt.plot(f, 10 * np.log10(np.abs(I_bin_CL / I0)), 'b', linewidth=1.2)
plt.plot(f, 10 * np.log10(np.abs(I_bin_CR / I0)), 'r', linewidth=1.2)
plt.xlabel('Frequency [Hz]', fontsize=13)
plt.ylabel('Intensity Level [dB]', fontsize=13)
plt.title('Sound Intensity per Bin (Fahy) - Outdoor vs Indoor (NFFT = %d)' % NFFT_C)
plt.legend(['Free Field (Outdoor)', 'Reverberant Field (Indoor)'], fontsize=12)
plt.xlim([0, 8000])
plt.grid(True)

# ###############################################################################
# 4. COHERENCE AND PHASE CALCULATION
# ###############################################################################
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

plt.figure(4)
plt.subplot(2, 1, 1)
plt.plot(f, coe_corr_CL, 'g', linewidth=1.2)
plt.plot(f, coe_corr_CR, 'm', linewidth=1.2)
plt.xlabel('Frequency [Hz]')
plt.ylabel('Coherence')
plt.title('Probe Coherence - Outdoor vs Indoor (NFFT = %d)' % NFFT_C)
plt.legend(['Free Field (Outdoor)', 'Reverberant Field (Indoor)'], loc='lower left')
plt.xlim([0, 8100])
plt.ylim([0, 1.05])
plt.grid(True)

plt.subplot(2, 1, 2)
plt.plot(f, fase_g12_corr_CL, 'g', linewidth=1.2)
plt.plot(f, fase_g12_corr_CR, 'm', linewidth=1.2)
plt.xlabel('Frequency [Hz]', fontsize=13)
plt.ylabel('Phase [Degrees]', fontsize=13)
plt.title('Cross-Spectral Density Phase - Outdoor vs Indoor (NFFT = %d)' % NFFT_C, fontsize=13)
plt.legend(['Free Field (Outdoor)', 'Reverberant Field (Indoor)'], fontsize=12)
plt.xlim([0, 8100])
plt.grid(True)
plt.tight_layout()

# ###############################################################################
# HELPER FUNCTIONS
# ###############################################################################
# welch_cruzado: importada de comum.py

# ###############################################################################
# 5. TIME-DOMAIN BANDPASS FILTERING (1/3 OCTAVE EXAMPLE)
# ###############################################################################
fc_ex = 1000  # Example center frequency
np_filt = 3   # Filter order

print('Applying time-domain 1/3 octave filter for fc = %d Hz...' % fc_ex)

# Filter Reference Mics
p_ref_L_filt = filtro_terc(p_ref_L, np_filt, fc_ex, fs)
p_ref_R_filt = filtro_terc(p_ref_R, np_filt, fc_ex, fs)

# Filter Free Field Probe Mics
p1_CL_filt = filtro_terc(p1_CL, np_filt, fc_ex, fs)
p2_CL_filt = filtro_terc(p2_CL, np_filt, fc_ex, fs)
p1s_CL_filt = filtro_terc(p1s_CL, np_filt, fc_ex, fs)
p2s_CL_filt = filtro_terc(p2s_CL, np_filt, fc_ex, fs)

# Filter Reverberant Field Probe Mics
p1_CR_filt = filtro_terc(p1_CR, np_filt, fc_ex, fs)
p2_CR_filt = filtro_terc(p2_CR, np_filt, fc_ex, fs)
p1s_CR_filt = filtro_terc(p1s_CR, np_filt, fc_ex, fs)
p2s_CR_filt = filtro_terc(p2s_CR, np_filt, fc_ex, fs)

# --- Welch on Filtered Reference Mics ---
G_ref_L_f, _, _, n_L_f = welch_cruzado(p_ref_L_filt, p_ref_L_filt, NFFT_C, w_C, step)
G_ref_R_f, _, _, n_R_f = welch_cruzado(p_ref_R_filt, p_ref_R_filt, NFFT_C, w_C, step)
G_ref_L_f = (G_ref_L_f / n_L_f) * fator_escala
G_ref_R_f = (G_ref_R_f / n_R_f) * fator_escala

# --- Welch & Swap on Filtered Free Field Probe ---
G11_CL_f, G22_CL_f, G12_CL_f, n1 = welch_cruzado(p1_CL_filt, p2_CL_filt, NFFT_C, w_C, step)
G11s_CL_f, G22s_CL_f, G12s_CL_f, n2 = welch_cruzado(p1s_CL_filt, p2s_CL_filt, NFFT_C, w_C, step)
G11_corr_CL_f = (((G11_CL_f / n1) + (G11s_CL_f / n2)) / 2) * fator_escala
G22_corr_CL_f = (((G22_CL_f / n1) + (G22s_CL_f / n2)) / 2) * fator_escala
G12_corr_CL_f = (((G12_CL_f / n1) + (G12s_CL_f / n2)) / 2) * fator_escala
G_sonda_CL_f = (G11_corr_CL_f + G22_corr_CL_f) / 2

# --- Welch & Swap on Filtered Reverberant Field Probe ---
G11_CR_f, G22_CR_f, G12_CR_f, n1 = welch_cruzado(p1_CR_filt, p2_CR_filt, NFFT_C, w_C, step)
G11s_CR_f, G22s_CR_f, G12s_CR_f, n2 = welch_cruzado(p1s_CR_filt, p2s_CR_filt, NFFT_C, w_C, step)
G11_corr_CR_f = (((G11_CR_f / n1) + (G11s_CR_f / n2)) / 2) * fator_escala
G22_corr_CR_f = (((G22_CR_f / n1) + (G22s_CR_f / n2)) / 2) * fator_escala
G12_corr_CR_f = (((G12_CR_f / n1) + (G12s_CR_f / n2)) / 2) * fator_escala
G_sonda_CR_f = (G11_corr_CR_f + G22_corr_CR_f) / 2

# --- Fahy Intensity on Filtered Signals ---
I_CL_f = (1 / (rho * d * 2 * np.pi * f_use)) * np.imag(G12_corr_CL_f)
I_CL_f[f < f_corte] = I0
I_CR_f = (1 / (rho * d * 2 * np.pi * f_use)) * np.imag(G12_corr_CR_f)
I_CR_f[f < f_corte] = I0

# --- Coherence & Phase on Filtered Signals ---
coe_CL_f = (np.abs(G12_CL_f) ** 2 / (G11_CL_f * G22_CL_f) + np.abs(G12s_CL_f) ** 2 / (G11s_CL_f * G22s_CL_f)) / 2
coe_CR_f = (np.abs(G12_CR_f) ** 2 / (G11_CR_f * G22_CR_f) + np.abs(G12s_CR_f) ** 2 / (G11s_CR_f * G22s_CR_f)) / 2
fase_CL_f = np.angle(G12_corr_CL_f) * 180 / np.pi
fase_CR_f = np.angle(G12_corr_CR_f) * 180 / np.pi

# ==================== PLOTTING FILTERED RESULTS ====================
plt.figure(5)
plt.plot(f, 10 * np.log10(G_ref_L_f / (P0 ** 2)), 'b', linewidth=1.2)
plt.plot(f, 10 * np.log10(G_ref_R_f / (P0 ** 2)), 'r', linewidth=1.2)
plt.xlabel('Frequency [Hz]')
plt.ylabel('Sound Pressure Level [dB]', fontsize=13)
plt.title('FILTERED: Sound Pressure (Ref Mic) - Outdoor vs Indoor (fc = %d Hz)' % fc_ex, fontsize=13)
plt.legend(['Free Field (Outdoor)', 'Reverberant Field (Indoor)'], fontsize=12)
plt.xlim([0, 8000])
plt.grid(True)

plt.figure(6)
plt.plot(f, 10 * np.log10(G_sonda_CL_f / (P0 ** 2)), 'b', linewidth=1.2)
plt.plot(f, 10 * np.log10(G_sonda_CR_f / (P0 ** 2)), 'r', linewidth=1.2)
plt.xlabel('Frequency [Hz]', fontsize=13)
plt.ylabel('Sound Pressure Level [dB]', fontsize=13)
plt.title('FILTERED: Sound Pressure (Corrected Probe) - Outdoor vs Indoor (fc = %d Hz)' % fc_ex, fontsize=13)
plt.legend(['Free Field (Average)', 'Reverberant Field (Average)'], fontsize=12)
plt.xlim([0, 8000])
plt.grid(True)

plt.figure(7)
plt.plot(f, 10 * np.log10(np.abs(I_CL_f * df / I0)), 'b', linewidth=1.2)
plt.plot(f, 10 * np.log10(np.abs(I_CR_f * df / I0)), 'r', linewidth=1.2)
plt.xlabel('Frequency [Hz]', fontsize=13)
plt.ylabel('Intensity Level [dB]', fontsize=13)
plt.title('FILTERED: Sound Intensity per Bin (Fahy) - Outdoor vs Indoor (fc = %d Hz)' % fc_ex, fontsize=13)
plt.legend(['Free Field (Outdoor)', 'Reverberant Field (Indoor)'], fontsize=12)
plt.xlim([0, 8000])
plt.grid(True)

plt.figure(8)
plt.subplot(2, 1, 1)
plt.plot(f, coe_CL_f, 'g', linewidth=1.2)
plt.plot(f, coe_CR_f, 'm', linewidth=1.2)
plt.xlabel('Frequency [Hz]', fontsize=12)
plt.ylabel('Coherence', fontsize=12)
# No MATLAB 'FontSize',12 foi parar dentro do sprintf (não é aplicado ao título); aqui o título fica limpo.
plt.title('FILTERED: Probe Coherence - Outdoor vs Indoor (fc = %d Hz)' % fc_ex)
plt.legend(['Free Field (Outdoor)', 'Reverberant Field (Indoor)'], loc='lower left', fontsize=11)
plt.xlim([0, 8000])
plt.ylim([0, 1.05])
plt.grid(True)
plt.subplot(2, 1, 2)
plt.plot(f, fase_CL_f, 'g', linewidth=1.2)
plt.plot(f, fase_CR_f, 'm', linewidth=1.2)
plt.xlabel('Frequency [Hz]')
plt.ylabel('Phase [Degrees]', fontsize=12)
plt.title('FILTERED: Cross-Spectral Phase - Outdoor vs Indoor (fc = %d Hz)' % fc_ex)
plt.legend(['Free Field (Outdoor)', 'Reverberant Field (Indoor)'], fontsize=12)
plt.xlim([0, 8000])
plt.grid(True)
plt.tight_layout()

# ###############################################################################
# HELPER FUNCTIONS
# ###############################################################################
# filtro_ter(sc,np,f_c,fs): equivale a filtro_terc de comum.py (butter bandpass 0.77*fc..1.23*fc + filter)
filtro_ter = filtro_terc


# ============================================================
# MÉDIAS E DIFERENÇAS ENTRE CAMPO LIVRE E CAMPO REVERBERANTE
# ============================================================

# ----------------------------
# 1. MICROFONE DE REFERÊNCIA
# ----------------------------
L_ref_L = 10 * np.log10(G_ref_L / P0 ** 2)
L_ref_R = 10 * np.log10(G_ref_R / P0 ** 2)

media_ref_CL = np.mean(L_ref_L)
media_ref_CR = np.mean(L_ref_R)

Delta_ref = media_ref_CL - media_ref_CR


# ----------------------------
# 2. SONDA
# ----------------------------
L_sonda_CL = 10 * np.log10(G_sonda_CL / P0 ** 2)
L_sonda_CR = 10 * np.log10(G_sonda_CR / P0 ** 2)

media_sonda_CL = np.mean(L_sonda_CL)
media_sonda_CR = np.mean(L_sonda_CR)

Delta_sonda = media_sonda_CL - media_sonda_CR


# ----------------------------
# 3. INTENSIDADE
# ----------------------------
L_inten_CL = 10 * np.log10(np.abs(I_bin_CL / I0))
L_inten_CR = 10 * np.log10(np.abs(I_bin_CR / I0))

media_inten_CL = np.mean(L_inten_CL)
media_inten_CR = np.mean(L_inten_CR)

Delta_intensidade = media_inten_CL - media_inten_CR


# ============================================================
# RESULTADOS
# ============================================================

print('\n============================================')
print(' MÉDIAS E DIFERENÇAS CL - CR')
print('============================================')

print('\n--- MICROFONE DE REFERÊNCIA ---')
print('Média Campo Livre (CL)       : %.2f dB' % media_ref_CL)
print('Média Campo Reverberante (CR): %.2f dB' % media_ref_CR)
print('Diferença CL - CR             : %.2f dB' % Delta_ref)

print('\n--- SONDA ---')
print('Média Campo Livre (CL)       : %.2f dB' % media_sonda_CL)
print('Média Campo Reverberante (CR): %.2f dB' % media_sonda_CR)
print('Diferença CL - CR             : %.2f dB' % Delta_sonda)

print('\n--- INTENSIDADE ---')
print('Média Campo Livre (CL)       : %.2f dB' % media_inten_CL)
print('Média Campo Reverberante (CR): %.2f dB' % media_inten_CR)
print('Diferença CL - CR             : %.2f dB' % Delta_intensidade)

print('\n============================================')

if __name__ == '__main__':
    plt.show()
