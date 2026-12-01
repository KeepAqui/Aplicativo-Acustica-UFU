"""ANALISE_8 comparaçao com filtro de 1/3 de oitava 04 / 09 (tradução de analise_8.m)"""
import numpy as np
import matplotlib.pyplot as plt

from comum import PASTA_DADOS, carregar_txt as _carregar_txt, welch_cruzado, filtro_terc, rms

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


# filtro_ter (função auxiliar do .m) == filtro_terc de comum.py
filtro_ter = filtro_terc

# ----------------------------------
#   Parâmetros de aquisição, experimento e arquivo
# ----------------------------------
# sensibilidade dos microfones e canais: do sistema de medição completo, linear em V/Pa, não dB
sensibilidade1 = 19.9549
sensibilidade2 = 21.6398

# Carregando os arquivos de pressão sonora x tempo
arquivos = [
    'Ruido_Rosa_CampoLivre_aq2_spacB_c1.txt',
    'Ruido_Rosa_CampoLivre_aq2_spacB_c2.txt',
    'Ruido_Rosa_CampoLivre_aq2_spacB_c1s.txt',
    'Ruido_Rosa_CampoLivre_aq2_spacB_c2s.txt',
]

A = carregar_txt(arquivos[0])
B = carregar_txt(arquivos[1])
As = carregar_txt(arquivos[2])
Bs = carregar_txt(arquivos[3])

# ------- conversão em mVolt pra Pa através da sensibiliade:
p1 = A[:, 1] * sensibilidade1
p2 = B[:, 1] * sensibilidade2
p1s = As[:, 1] * sensibilidade1
p2s = Bs[:, 1] * sensibilidade2

# Parametros principais do experimento
d = 0.01          # mic spacing [m]
fs = 2 ** 14      # acquisition sample rate [Hz]
rho = 1.225       # air density [kg/m³]
c = 343           # speed of sound [m/s]
I0 = 1e-12        # reference intensity [W/m²]
P0 = 20e-6        # reference pressure [Pa]
NFFT_C = 2 ** 12  # FFT window size — MUST be power of 2

tempo = A[:, 0]   # vetor de tempo

n = len(p1)                              # determina o df
df = fs / n                              # resolução em frequência
f = np.arange(0, n // 2) * df            # vetor das frequências

# ----------------------------------
#                  Plot no tempo
# ----------------------------------
fig1, ax = plt.subplots(6, 1, num=1)
ax[0].plot(tempo, p1)
ax[0].set_title('Sinal do Canal 1')
ax[1].plot(tempo, p2)
ax[1].set_title('Sinal do Canal 2')
ax[2].plot(tempo, p1)
ax[2].plot(tempo, p2)
ax[2].set_title('Sinais Canal 1 e Canal 2')
ax[3].plot(tempo, p1s)
ax[3].set_title('Sinal do Canal 1 SWAP')
ax[4].plot(tempo, p2s)
ax[4].set_title('Sinal do Canal 2 SWAP')
ax[5].plot(tempo, p1s)
ax[5].plot(tempo, p2s)
ax[5].set_title('Sinais Canal 1 e Canal 2 Trocados de lugar')
for a in ax:
    a.set_xlabel(' Tempo  [s]')
    a.set_ylabel(' Amplitude [Pa]')
    a.grid(True)
fig1.tight_layout()

# ----------------------------------
#                  Estimativa intensidade RMS
# ----------------------------------
rms_p1 = rms(p1)
rms_p2 = rms(p2)
Pmed = np.mean([rms_p1, rms_p2])
Imed = (Pmed ** 2) / (rho * 343)
print('Intensidade média no tempo linear Imed =  ', Imed, ' W/m^2 sem swapping')

# Cálculo da intensidade média em dB
Imed_dB = 10 * np.log10(Imed / I0)
print('Intensidade média em db Imed = ', Imed_dB, ' dB sem swapping')

# ----------------------------------
# Cálculo da média espectral pelo método de Welch
# ----------------------------------
w_C = hanning(NFFT_C)             # Janela de Hanning
w_norm = np.sum(w_C ** 2)         # Normalização da janela
noverlap = NFFT_C // 2            # Sobreposição (50%)
step = NFFT_C - noverlap

G11, G22, G12, n_seg1 = welch_cruzado(p1, p2, NFFT_C, w_C, step)

fator_escala = 2 / (fs * w_norm)

G11 = (G11 / n_seg1) * fator_escala
G22 = (G22 / n_seg1) * fator_escala
G12 = (G12 / n_seg1) * fator_escala

# Vetor de frequências sobrescrito por Welch
df = fs / NFFT_C
f = np.arange(0, NFFT_C // 2) * df

G11s, G22s, G12s, n_seg2 = welch_cruzado(p1s, p2s, NFFT_C, w_C, step)

G11s = (G11s / n_seg2) * fator_escala
G22s = (G22s / n_seg2) * fator_escala
G12s = (G12s / n_seg2) * fator_escala

# ------------ Correção do espectro: swapping
G11_corr = (G11 + G11s) / 2
G22_corr = (G22 + G22s) / 2
G12_corr = (G12 + G12s) / 2

mag_g12_corr = np.abs(G12_corr)
fase_g12_corr = np.angle(G12_corr) * 180 / np.pi

coe_1 = np.abs(G12) ** 2 / (G11 * G22)
coe_s = np.abs(G12s) ** 2 / (G11s * G22s)
coe_corr = (coe_1 + coe_s) / 2

H1 = G12_corr / G11_corr
H2 = G22_corr / np.conj(G12_corr)

mag_H1 = np.abs(H1)
mag_H2 = np.abs(H2)

# ----------------------------------
# Intensidade pelo método de Fahy
# ----------------------------------
f_use = f.copy()
f_use[0] = np.finfo(float).eps
I = (1 / (rho * d * 2 * np.pi * f_use)) * np.imag(G12_corr)
f_corte = 15  # Hz
I[f < f_corte] = I0
I_bin = I * df

# ----------------------------------
#       Limites de validade ISO 9614-1
# ----------------------------------
if d >= 0.049:
    f_min_ISO = 20
    f_max_ISO = 1250
elif d >= 0.010:
    f_min_ISO = 250
    f_max_ISO = 5000
elif d >= 0.006:
    f_min_ISO = 250
    f_max_ISO = 10000
else:
    f_min_ISO = np.nan
    f_max_ISO = np.nan

# ----------------------------------
#    1. Filtragem por Integração de FFT (Método Original)
# ----------------------------------
f_centre = np.array([20, 25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400,
                     500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000,
                     6300, 8000])

f_min = f_centre / (2 ** (1 / 6))
f_max = f_centre * (2 ** (1 / 6))
n_bands = len(f_centre)

G11_oct = np.zeros(n_bands)
G22_oct = np.zeros(n_bands)
G12_oct = np.zeros(n_bands, dtype=complex)
I_oct = np.zeros(n_bands)
coe_oct = np.zeros(n_bands)

for band in range(n_bands):
    idx_band = np.where((f >= f_min[band]) & (f <= f_max[band]))[0]

    if idx_band.size > 0:
        G11_oct[band] = np.sum(G11_corr[idx_band]) * df
        G22_oct[band] = np.sum(G22_corr[idx_band]) * df
        G12_oct[band] = np.sum(G12_corr[idx_band]) * df

        coe_oct[band] = np.abs(G12_oct[band]) ** 2 / (G11_oct[band] * G22_oct[band])

        if f_centre[band] >= 10:
            I_espectral_banda = (1 / (rho * d * 2 * np.pi * f[idx_band])) * np.imag(G12_corr[idx_band])
            I_espectral_banda[f[idx_band] < f_corte] = 0
            I_oct[band] = np.sum(I_espectral_banda) * df
        else:
            I_oct[band] = I0
    else:
        G11_oct[band] = 0; G22_oct[band] = 0; G12_oct[band] = 0; coe_oct[band] = 0; I_oct[band] = 0

# ----------------------------------
#    2. Filtragem Temporal Alternativa (filtro_ter)
# ----------------------------------
print('Calculando método de filtragem temporal (Butterworth)...')

np_filt = 3  # Ordem do filtro temporal
G11_oct_alt = np.full(n_bands, np.nan)
G22_oct_alt = np.full(n_bands, np.nan)
coe_oct_alt = np.full(n_bands, np.nan)
I_oct_alt = np.full(n_bands, np.nan)

for band in range(n_bands):
    fc = f_centre[band]

    # Proteção de Nyquist: o filtro exige que limite superior < fs/2
    if fc * 1.23 < fs / 2:
        # Filtra os sinais no tempo
        p1_f = filtro_ter(p1, np_filt, fc, fs)
        p2_f = filtro_ter(p2, np_filt, fc, fs)
        p1s_f = filtro_ter(p1s, np_filt, fc, fs)
        p2s_f = filtro_ter(p2s, np_filt, fc, fs)

        # Extrai espectro via Welch das séries já filtradas para recuperar G12 e Coerência Fahy
        G11_f, G22_f, G12_f, n1_f = welch_cruzado(p1_f, p2_f, NFFT_C, w_C, step)
        G11s_f, G22s_f, G12s_f, n2_f = welch_cruzado(p1s_f, p2s_f, NFFT_C, w_C, step)

        # Escala
        G11_f = (G11_f / n1_f) * fator_escala; G22_f = (G22_f / n1_f) * fator_escala; G12_f = (G12_f / n1_f) * fator_escala
        G11s_f = (G11s_f / n2_f) * fator_escala; G22s_f = (G22s_f / n2_f) * fator_escala; G12s_f = (G12s_f / n2_f) * fator_escala

        # Swap
        G11_corr_f = (G11_f + G11s_f) / 2
        G22_corr_f = (G22_f + G22s_f) / 2
        G12_corr_f = (G12_f + G12s_f) / 2

        # Integra em todo o espectro (o sinal já está fatiado na banda pelo butterworth)
        G11_oct_alt[band] = np.sum(G11_corr_f) * df
        G22_oct_alt[band] = np.sum(G22_corr_f) * df
        G12_oct_alt_val = np.sum(G12_corr_f) * df

        coe_oct_alt[band] = np.abs(G12_oct_alt_val) ** 2 / (G11_oct_alt[band] * G22_oct_alt[band])

        # Intensidade
        I_espectral_f = (1 / (rho * d * 2 * np.pi * f_use)) * np.imag(G12_corr_f)
        I_espectral_f[f_use < f_corte] = 0
        I_oct_alt[band] = np.sum(I_espectral_f) * df

# ----------------------------------
#       Gráficos comparativos - Figura 9
# ----------------------------------
verde = (0, 0.6, 0)
azul = (0, 0.4, 0.9)
fig9, ax = plt.subplots(3, 1, num=9)

# subplot 1
a = ax[0]
a.semilogx(f_centre, 10 * np.log10(G11_oct / (P0 ** 2)), 'o-', linewidth=2, color=verde,
           label='FFT Bin Integration (Original)')
a.semilogx(f_centre, 10 * np.log10(G11_oct_alt / (P0 ** 2)), 'd--', linewidth=1.5, color=azul,
           label='Time-domain Filter (New)')
ylim_current = a.get_ylim()
a.axvline(f_min_ISO, ls='--', color='r', lw=1.5)
a.text(f_min_ISO, ylim_current[1], '$f_{min}$ = %.0f Hz' % f_min_ISO, color='r', va='top', ha='right')
a.axvline(f_max_ISO, ls='--', color='r', lw=1.5)
a.text(f_max_ISO, ylim_current[1], '$f_{max}$ = %.0f Hz' % f_max_ISO, color='r', va='top', ha='right')
x_fill = [f_min_ISO, f_max_ISO, f_max_ISO, f_min_ISO]
y_fill = [ylim_current[0], ylim_current[0], ylim_current[1], ylim_current[1]]
a.fill(x_fill, y_fill, color=(0.8, 0.8, 0.8), alpha=0.3, linewidth=0)
a.set_xlabel('Frequência central [Hz]')
a.set_ylabel('Nível de pressão [dB]')
a.set_title('Espectro 1/3 de oitava - Canal 1')
a.legend(loc='best')
a.grid(True)
a.set_xlim(20, 8192)

# subplot 2
a = ax[1]
a.semilogx(f_centre, 10 * np.log10(G22_oct / (P0 ** 2)), 's-', linewidth=2, color=verde,
           label='FFT Bin Integration (Original)')
a.semilogx(f_centre, 10 * np.log10(G22_oct_alt / (P0 ** 2)), 'd--', linewidth=1.5, color=azul,
           label='Time-domain Filter (New)')
ylim_current = a.get_ylim()
a.axvline(f_min_ISO, ls='--', color='r', lw=1.5)
a.axvline(f_max_ISO, ls='--', color='r', lw=1.5)
y_fill = [ylim_current[0], ylim_current[0], ylim_current[1], ylim_current[1]]
a.fill(x_fill, y_fill, color=(0.8, 0.8, 0.8), alpha=0.3, linewidth=0)
a.set_xlabel('Frequência central [Hz]')
a.set_ylabel('Nível de pressão [dB]')
a.set_title('Espectro 1/3 de oitava - Canal 2')
a.legend(loc='best')
a.grid(True)
a.set_xlim(20, 8192)

# subplot 3
a = ax[2]
a.semilogx(f_centre, coe_oct, '^-', linewidth=2, color=verde, label='FFT Integration')
a.semilogx(f_centre, coe_oct_alt, 'd--', linewidth=1.5, color=azul, label='Time-domain Filter')
ylim_current = a.get_ylim()
y_fill = [ylim_current[0], ylim_current[0], ylim_current[1], ylim_current[1]]
a.fill(x_fill, y_fill, color=(0.7, 0.9, 0.7), alpha=0.3, linewidth=0, label='Valid ISO Zone')
a.axvline(f_min_ISO, ls='--', color='r', lw=1.5)
a.axvline(f_max_ISO, ls='--', color='r', lw=1.5)
a.axhline(0.95, ls='-', color='k', lw=1)
a.text(8192, 0.95, r'$\gamma^2$ = 0.95', ha='right', va='bottom')
a.set_xlabel('Frequência central [Hz]')
a.set_ylabel('Coerência')
a.set_title('Coerência por banda de 1/3 de oitava')
a.grid(True)
a.set_xlim(20, 8192)
a.set_ylim(0, 1.05)
a.legend(loc='best')
fig9.tight_layout()

# ----------------------------------
#       Gráficos comparativos - Figura 10
# ----------------------------------
fig10, a = plt.subplots(num=10)
a.semilogx(f_centre, 10 * np.log10(np.abs(I_oct) / I0), 'd-', linewidth=2, color=verde,
           label='FFT Bin Integration (Original)')
a.semilogx(f_centre, 10 * np.log10(np.abs(I_oct_alt) / I0), 's--', linewidth=1.5, color=azul,
           label='Time-domain Butterworth Filter (New)')
a.set_xlabel('Frequency [Hz]')
a.set_ylabel('Intensity [dB]')
a.set_title('Sound Intensity Comparison: Frequency bins vs Time-domain Filtering')
a.legend(loc='best')
a.grid(True)
a.set_xlim(20, 8192)

# Resumo numérico (verificação)
print('n_seg1, n_seg2 =', n_seg1, n_seg2)
print('SPL canal 1 FFT (dB):', np.round(10 * np.log10(G11_oct / P0 ** 2), 1))
print('SPL canal 1 filtro (dB):', np.round(10 * np.log10(G11_oct_alt / P0 ** 2), 1))
print('I_oct (dB):', np.round(10 * np.log10(np.abs(I_oct) / I0), 1))
print('I_oct_alt (dB):', np.round(10 * np.log10(np.abs(I_oct_alt) / I0), 1))

if __name__ == "__main__":
    plt.show()
