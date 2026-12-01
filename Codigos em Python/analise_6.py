# ANALISE_5 29/03  (tradução de analise_6.m)
import warnings

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter

from comum import carregar_txt, welch_cruzado, rms

plt.close('all')


def hanning(N):
    """hanning(N) do MATLAB: Hann simétrica SEM os zeros das pontas (difere de scipy.signal.windows.hann)."""
    n = np.arange(1, N + 1)
    return 0.5 * (1 - np.cos(2 * np.pi * n / (N + 1)))


EPS = np.finfo(float).eps

# ###################################
#           Parâmetros de aquisição, experimento e arquivo
# ###################################
# sensibilidade dos microfones e canais: do sistema de medição completo, linear em V/Pa, não dB
sensibilidade1 = 19.9549  # dia21 tava 20.92838; #  dia 28 tava 19.845828
sensibilidade2 = 21.6398  # dia21 tava  21.57817 # dia 28 tava 21.519514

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

# ######## conversão em mVolt pra Pa através da sensibiliade:

p1 = A[:, 1] * sensibilidade1  # multiplica Volts por V/Pa para obter Pascals
p2 = B[:, 1] * sensibilidade2
p1s = As[:, 1] * sensibilidade1
p2s = Bs[:, 1] * sensibilidade2

# Parametros principais do experimento
d = 0.01        # mic spacing [m]  <- (comparar com 9614 e medir em cada experimento)
fs = 2 ** 14    # acquisition sample rate [Hz] (verificar no script de aquisição se igual) 2^14
rho = 1.225     # air density [kg/m³]
c = 343         # speed of sound [m/s]
I0 = 1e-12      # reference intensity [W/m²]
P0 = 20e-6      # reference pressure [Pa]
NFFT_C = 2 ** 12  # 2^15 increase fluctuations but increase accuracy FFT window size - MUST be power of 2

tempo = A[:, 0]  # vetor de tempo

# obs: experimentar fs = 44.1kHz e observar o efeito no janelamento e no
# range

n = len(p1)          # determina o df
df = fs / n          # resolução em frequência
f = np.arange(0, n // 2) * df  # vetor das frequências (0:df:((n/2)-1)*df)

# ###################################
#                  Plot no tempo
# ###################################

plt.figure(1)
plt.subplot(6, 1, 1)
plt.plot(tempo, p1)
# axis([0 20 -.05 0.05])
plt.xlabel(' Tempo  [s]')
plt.ylabel(' Amplitude [Pa]')
plt.title('Sinal do Canal 1')
plt.grid(True)
plt.subplot(6, 1, 2)
plt.plot(tempo, p2)
# axis([0 20 -0.05 0.05])
plt.xlabel(' Tempo  [s]')
plt.ylabel(' Amplitude [Pa]')
plt.title('Sinal do Canal 2')
plt.grid(True)
plt.subplot(6, 1, 3)
plt.plot(tempo, p1)
plt.plot(tempo, p2)
# axis([0 20 -0.05 0.05])
plt.xlabel(' Tempo  [s]')
plt.ylabel(' Amplitude [Pa]')
plt.title('Sinais Canal 1 e Canal 2')
plt.grid(True)
plt.subplot(6, 1, 4)
plt.plot(tempo, p1s)
# axis([0 20 -0.05 0.05])
plt.xlabel(' Tempo  [s]')
plt.ylabel(' Amplitude [Pa]')
plt.title('Sinal do Canal 1 SWAP')
plt.grid(True)
plt.subplot(6, 1, 5)
plt.plot(tempo, p2s)
# axis([0 20 -0.05 0.05])
plt.xlabel(' Tempo  [s]')
plt.ylabel(' Amplitude [Pa]')
plt.title('Sinal do Canal 2 SWAP')
plt.grid(True)
plt.subplot(6, 1, 6)
plt.plot(tempo, p1s)
plt.plot(tempo, p2s)
# axis([0 20 -0.05 0.05])
plt.xlabel(' Tempo  [s]')
plt.ylabel(' Amplitude [Pa]')
plt.title('Sinais Canal 1 e Canal 2 Trocados de lugar')
plt.tight_layout()

# ###################################
#                  Estimativa intensidade RMS
# ###################################

rms_p1 = rms(p1)
rms_p2 = rms(p2)
Pmed = np.mean([rms_p1, rms_p2])
Imed = (Pmed ** 2) / (rho * 343)
print('Intensidade média no tempo linear Imed =  ', Imed, ' W/m^2 sem swapping')

# Cálculo da intensidade média em dB
Imed_dB = 10 * np.log10(Imed / I0)
print('Intensidade média em db Imed = ', Imed_dB, ' dB sem swapping')


# ###################################
# Cálculo da média espectral pelo método de Welch
# Janela et Welch   Medida 1
# ###################################

w_C = hanning(NFFT_C)            # Janela de Hanning
w_norm = np.sum(w_C ** 2)        # Normalização da janela
noverlap = NFFT_C // 2           # Sobreposição (50%)
step = NFFT_C - noverlap

G11, G22, G12, n_seg1 = welch_cruzado(p1, p2, NFFT_C, w_C, step)

# Média espectral convertida para Densidade Espectral de Potência (Pa²/Hz)
# O fator 2 recupera a energia da metade negativa da FFT descartada.
# w_norm (sum(w^2)) junto com fs garante a unidade Pa²/Hz.
fator_escala = 2 / (fs * w_norm)

G11 = (G11 / n_seg1) * fator_escala
G22 = (G22 / n_seg1) * fator_escala
G12 = (G12 / n_seg1) * fator_escala

# Vetor de frequências sobrescrito por Welch
df = fs / NFFT_C
f = np.arange(0, NFFT_C // 2) * df


# ###################################
# Cálculo da média espectral pelo método de Welch
# Janela du Welch  Medida 2 ( swapping)
# ###################################

G11s, G22s, G12s, n_seg2 = welch_cruzado(p1s, p2s, NFFT_C, w_C, step)

# Média espectral convertida para Densidade Espectral de Potência (Pa²/Hz)
G11s = (G11s / n_seg2) * fator_escala
G22s = (G22s / n_seg2) * fator_escala
G12s = (G12s / n_seg2) * fator_escala

# Vetor de frequências
# o mesmo do sem swapping


# ########################################5
# ############ Correção do espectro: swapping


G11_corr = (G11 + G11s) / 2
G22_corr = (G22 + G22s) / 2
G12_corr = (G12 + G12s) / 2  # média das densidades, não subtração... comparar com chung

mag_g12_corr = np.abs(G12_corr)
fase_g12_corr = np.angle(G12_corr) * 180 / np.pi

# A coerência deve refletir a qualidade física do campo sonoro, não o
# artifício matemático do swapping. Calculamos a média das coerências
# reais:
coe_1 = np.abs(G12) ** 2 / (G11 * G22)      # Coerência da Medida 1
coe_s = np.abs(G12s) ** 2 / (G11s * G22s)   # Coerência da Medida 2 (swap)

coe_corr = (coe_1 + coe_s) / 2              # Coerência média representativa
# coe_corr = abs(G12_corr).^2 ./ (G11_corr .* G22_corr);

# ###################################
# --- CÁLCULOS ADICIONAIS NECESSÁRIOS Para espectro cruzado  ---
H1 = G12_corr / G11_corr                    # Função transferência H1
H2 = G22_corr / np.conj(G12_corr)           # Função transferência H2 (usualmente G22/G21, onde G21 = conj(G12))

# Magnitudes e fases das Funções de Transferência
mag_H1 = np.abs(H1)
mag_H2 = np.abs(H2)
# -------------------------------------------------------


# ###################################
# Construção dos graficos
# ###################################

plt.figure(2)
plt.subplot(2, 1, 1)
plt.plot(f, np.sqrt(G11_corr))
plt.xlabel('Frequência [Hz]')
plt.ylabel('Amplitude [Pa]')
plt.title('Espectro de Frequências do Canal 1 (Linear)')
plt.grid(True)

plt.subplot(2, 1, 2)

plt.plot(f, np.sqrt(G22_corr))
plt.xlabel('Frequência [Hz]')
plt.ylabel('Amplitude [Pa]')
plt.title('Espectro de Frequências do Canal 2 (Linear)')
plt.grid(True)
plt.tight_layout()


# --- Figura 3: Espectros em dB (Equivalente à Fig 3 original) ---
plt.figure(3)
plt.subplot(2, 1, 1)
plt.plot(f, 20 * np.log10(np.sqrt(G11_corr) / P0))
plt.xlabel('Frequency [Hz]')
if fs == 2048:
    plt.xlim([0, 1100])
plt.ylabel('Amplitude [dB]')
plt.title('Self-Spectrum Frequency G11 - Channel 1 (dB)')
plt.grid(True)

plt.subplot(2, 1, 2)
plt.plot(f, 20 * np.log10(np.sqrt(G22_corr) / P0))
plt.xlabel('Frequency [Hz]')
if fs == 2048:
    plt.xlim([0, 1100])
plt.ylabel('Amplitude [dB]')
plt.title('Self Sspectrum Frequency G22 -Channel 2 (dB)')
plt.grid(True)
plt.tight_layout()

# --- Figura 4: Densidade Espectral de Potência ---
plt.figure(4)
plt.subplot(2, 1, 1)
plt.plot(f, 10 * np.log10(G11_corr / (P0 ** 2)))  # PSD é potência, logo 10*log10
plt.xlabel('Frequência [Hz]')
plt.ylabel('G11 [dB]')
plt.title('Densidade Espectral de Potência')
plt.grid(True)

plt.subplot(2, 1, 2)
plt.plot(f, 10 * np.log10(G22_corr / (P0 ** 2)))
plt.xlabel('Frequência [Hz]')
plt.ylabel('G22 [dB]')
plt.grid(True)
plt.tight_layout()

# --- Figura 5: Espectro Cruzado e Coerência ---
plt.figure(5)
plt.subplot(3, 1, 1)


plt.plot(f, 10 * np.log10(mag_g12_corr / (P0 ** 2)))

# xlabel('Frequency [Hz]','FontSize', 14)
plt.ylabel(' Magnitude [dB]', fontsize=13)
plt.xlim([0, 8100])
plt.title('Cross Spectrum Density (G12) ', fontsize=14)
plt.grid(True)

plt.subplot(3, 1, 2)
plt.plot(f, fase_g12_corr)
# xlabel('Frequency [Hz]','FontSize', 14)
plt.xlim([0, 8100])
plt.ylabel('Phase [Degrees]', fontsize=13)
plt.grid(True)

plt.subplot(3, 1, 3)
plt.plot(f, coe_corr, 'g')  # Correção
plt.xlabel('Frequency [Hz]', fontsize=14)
plt.xlim([0, 8100])
plt.ylabel('Coherence', fontsize=13)
plt.grid(True)
plt.tight_layout()

# --- Figura 6: Função Transferência H1 e H2 ---
plt.figure(6)
plt.subplot(2, 1, 1)
plt.plot(f, 20 * np.log10(mag_H1), 'r')  # H1 é adimensional (Pa/Pa), não divide por P0
plt.xlabel('Frequency [Hz]')
plt.ylabel('Magnitude da H1 [dB]')
plt.title('Função Transferência H1 e H2')
plt.grid(True)

plt.subplot(2, 1, 2)
plt.plot(f, 20 * np.log10(mag_H2), 'r')  # H2 também é adimensional
plt.xlabel('Frequência [Hz]')
plt.ylabel('Magnitude da H2 [dB]')
plt.grid(True)
plt.tight_layout()

# ###################################
# Intensidade pelo método de Fahy
# ###################################

f_use = f.copy()
# Substitui o bin zero (DC) por um valor minúsculo para evitar erro de divisão
f_use[0] = EPS

# Cálculo original usando a densidade espectral cruzada
I = (1 / (rho * d * 2 * np.pi * f_use)) * np.imag(G12_corr)

# --- TRUNCAMENTO (Corte em 30 Hz) ---
# Força a intensidade abaixo de 30 Hz a ser muito pequena (I0) para que
# o ruído mecânico do motor e a divisão por f_use não explodam o cálculo.
f_corte = 15  # Hz
I[f < f_corte] = I0
# ------------------------------------

I_bin = I * df  # Converte Densidade (W/m²/Hz) para Intensidade no bin (W/m²)

# Plot da intensidade
plt.figure(8)
plt.plot(f, 10 * np.log10(np.abs(I_bin / I0)))
plt.xlabel('Frequency [Hz]', fontsize=14)
plt.ylabel('Intensity [dB]', fontsize=14)
plt.title('Intensity per bin of frequency, using Welch and Fahy method', fontsize=14)
plt.xlim([0, 2000])  # Limita o eixo X para facilitar a visualização dos picos. Mudar ao analizar altas frequencias
plt.grid(True)


# ###################################
#       Limites de validade ISO 9614-1
# ###################################


# não existe um valor absoluto naiso 9614-1 mas através das
# recomendações da  IEC 1043 + ISO 9614-1 + ISO 9614-2 e também os espaçadores disponíveis, dá pra criar um critério:
# esses valores não são absolutos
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
    # Spacer too small
    spacer = "Outside validated range"
    print('spacer =', spacer)
    f_min_ISO = np.nan
    f_max_ISO = np.nan


# ###################################
#    Filtragem por bandas de 1/3 de oitava
# ###################################

# === 1. Definição das frequências centrais 1/3 de oitava (norma CEI 61260) ===

# Geração das frequências centrais de 20 Hz a 20 kHz
f_centre = np.array([20, 25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400,
                     500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000,
                     6300, 8000])

# === 2. Cálculo das frequências de corte para cada banda ===
f_min = f_centre / (2 ** (1 / 6))   # limite inferior
f_max = f_centre * (2 ** (1 / 6))   # limite superior

n_bands = len(f_centre)

# === 3. Inicialização dos espectros filtrados ===
G11_oct = np.zeros(n_bands)
G22_oct = np.zeros(n_bands)
G12_oct = np.zeros(n_bands, dtype=complex)  # em MATLAB torna-se complexo ao receber G12_corr
I_oct = np.zeros(n_bands)
coe_oct = np.zeros(n_bands)

# === 4. Soma da energia em cada banda ===
for band in range(n_bands):
    # Índices das linhas FFT nesta banda
    idx_band = np.where((f >= f_min[band]) & (f <= f_max[band]))[0]

    if idx_band.size > 0:
        # Integração da Densidade Espectral de Potência (Pa²/Hz -> Pa²)
        # Multiplicar por df é obrigatório para converter densidade em energia total
        G11_oct[band] = np.sum(G11_corr[idx_band]) * df
        G22_oct[band] = np.sum(G22_corr[idx_band]) * df
        G12_oct[band] = np.sum(G12_corr[idx_band]) * df

        # Coerência na banda (média ponderada)
        coe_oct[band] = np.abs(G12_oct[band]) ** 2 / (G11_oct[band] * G22_oct[band])

        # Intensidade por banda (método de Fahy)
        f_centre_band = f_centre[band]
        if f_centre_band >= 10:  # IGNORA AS BANDAS iniciais
            # 1. Calcula o espectro de intensidade apenas nos bins desta banda
            I_espectral_banda = (1 / (rho * d * 2 * np.pi * f[idx_band])) * np.imag(G12_corr[idx_band])

            # Aplica o truncamento também dentro da banda (caso algum bin vaze)
            I_espectral_banda[f[idx_band] < f_corte] = 0

            # 2. Integra a intensidade na banda multiplicando por df
            I_oct[band] = np.sum(I_espectral_banda) * df
        else:
            I_oct[band] = I0  # Define como referência para zerar em dB
    else:
        G11_oct[band] = 0
        G22_oct[band] = 0
        G12_oct[band] = 0
        coe_oct[band] = 0
        I_oct[band] = 0


# ################################
#       Filtro 1/3 em pós-processamento
# ###############################

# === Verificação da resolução por banda ===
print('Resolução frequencial FFT: ', df, ' Hz')
n_raies_banda = np.zeros(n_bands)
for band in range(n_bands):
    n_raies_banda[band] = np.sum((f >= f_min[band]) & (f <= f_max[band]))
    if n_raies_banda[band] < 3:
        warnings.warn('Banda %.1f Hz: apenas %d linha(s) de FFT (mínimo recomendado: 3)'
                      % (f_centre[band], n_raies_banda[band]))


# ###################################
#       Gráficos modificados com bandas de 1/3 de oitava e limites ISO 9614-1
# ###################################

plt.figure(9)
ax = plt.subplot(3, 1, 1)
with np.errstate(divide='ignore'):
    ax.semilogx(f_centre, 10 * np.log10(G11_oct / (P0 ** 2)), 'o-', linewidth=2, color=[0, 0.6, 0])
# Recuperação dos limites Y após o primeiro gráfico
ylim_current = ax.get_ylim()
# Adição das linhas de validade
for xv, rot in ((f_min_ISO, 'f_min = %.0f Hz' % f_min_ISO), (f_max_ISO, 'f_max = %.0f Hz' % f_max_ISO)):
    ax.axvline(xv, linestyle='--', color='r', linewidth=1.5)
    ax.text(xv, ylim_current[1], rot, color='r', ha='right', va='top', rotation=90)
# Área sombreada para a região válida (corrigida)
x_fill = [f_min_ISO, f_max_ISO, f_max_ISO, f_min_ISO]
y_fill = [ylim_current[0], ylim_current[0], ylim_current[1], ylim_current[1]]
ax.fill(x_fill, y_fill, color=[0.8, 0.8, 0.8], alpha=0.3, linewidth=0)
ax.set_ylim(ylim_current)
ax.set_xlabel('Frequência central [Hz]')
ax.set_ylabel('Nível de pressão [dB]')
ax.set_title('Espectro 1/3 de oitava - Canal 1 (zona sombreada = válida ISO 9614)')
ax.grid(True)
ax.set_xlim([20, 8192])

ax = plt.subplot(3, 1, 2)
with np.errstate(divide='ignore'):
    ax.semilogx(f_centre, 10 * np.log10(G22_oct / (P0 ** 2)), 's-', linewidth=2, color=[0, 0.6, 0])
ylim_current = ax.get_ylim()
for xv, rot in ((f_min_ISO, 'f_min = %.0f Hz' % f_min_ISO), (f_max_ISO, 'f_max = %.0f Hz' % f_max_ISO)):
    ax.axvline(xv, linestyle='--', color='r', linewidth=1.5)
    ax.text(xv, ylim_current[1], rot, color='r', ha='right', va='top', rotation=90)
x_fill = [f_min_ISO, f_max_ISO, f_max_ISO, f_min_ISO]
y_fill = [ylim_current[0], ylim_current[0], ylim_current[1], ylim_current[1]]
ax.fill(x_fill, y_fill, color=[0.8, 0.8, 0.8], alpha=0.3, linewidth=0)
ax.set_ylim(ylim_current)
ax.set_xlabel('Frequência central [Hz]')
ax.set_ylabel('Nível de pressão [dB]')
ax.set_title('Espectro 1/3 de oitava - Canal 2 (zona sombreada = válida ISO 9614)')
ax.grid(True)
ax.set_xlim([20, 8192])


ax = plt.subplot(3, 1, 3)

h_line, = ax.semilogx(f_centre, coe_oct, '^-', linewidth=2, color=[0, 0.6, 0])
# Recuperação dos limites Y
ylim_current = ax.get_ylim()
# Zona de validade ISO
x_fill = [f_min_ISO, f_max_ISO, f_max_ISO, f_min_ISO]  # deve estar baseado no espaçador
y_fill = [ylim_current[0], ylim_current[0], ylim_current[1], ylim_current[1]]
h_patch, = ax.fill(x_fill, y_fill, color=[0.7, 0.9, 0.7], alpha=0.3, linewidth=0)
# Linhas
h_xl1 = ax.axvline(f_min_ISO, linestyle='--', color='r', linewidth=1.5)
h_xl2 = ax.axvline(f_max_ISO, linestyle='--', color='r', linewidth=1.5)
# Linha de coerência mínima aceitável (ISO 9614)
ax.axhline(0.95, color='k', linewidth=1)
ax.text(20, 0.95, 'γ² = 0.95 (norma ISO)', ha='left', va='bottom')
ax.set_xlabel('Frequência central [Hz]')
ax.set_ylabel('Coerência')
ax.set_title('Coerência por banda de 1/3 de oitava (verde = zona válida ISO 9614)')
ax.grid(True)
ax.set_xlim([20, 8192])
ax.set_ylim([0, 1.05])
# No MATLAB a legenda recebe 3 rótulos para os 3 primeiros objetos criados (linha, patch, xline f_min)
ax.legend([h_line, h_patch, h_xl1],
          ['Coerência medida', 'Zona válida ISO', 'Coerência γ² maior que 0.95'], loc='lower right')
plt.tight_layout()


# ###################################
#       Intensidade pelo método de Fahy: gráfico com tudo embutido
# ###################################

plt.figure(10)
plt.semilogx(f_centre, 10 * np.log10(np.abs(I_oct) / I0), 'd-', linewidth=2, color=[0, 0.6, 0])
# Recuperação dos limites Y
ylim_current = plt.ylim()
# Linhas de validade
# Texto explicativo
plt.xlabel('Frequency [Hz]')
plt.ylabel('Intensity [dB]')
plt.title('Sound Intensity per frequency using Fahy, Welch, 1/3 Octave Filtering')
plt.grid(True)
plt.xlim([20, 8192])

# ####################################################################
# COMPARAÇÃO: Sonda vs Decibelímetro (Ajustado para Bandas de 1 Oitava)
# ####################################################################

l = 0.4  # metros
d_caixa = 1  # distância de medição

a = 0.5 * l + d_caixa
b = 0.5 * l + d_caixa
c = l + d_caixa

# Área da superfície de medição [m²] - Paralelepípedo sobre plano refletor (ISO 3744)
# S = 4*(a*b + b*c + c*a);
S = 4 * (a * b + b * c + c * a)

# ------------------------------------------------------------
# 1. Dados da Medição de Pressão de Referência
# ------------------------------------------------------------
# Carrega o arquivo e aplica a sensibilidade para converter em Pa
dados_pressao = carregar_txt('Ruido_Rosa_CampoLivre_aq1Pressao_c1.txt')
p_ref = dados_pressao[:, 1] * sensibilidade1

# Calcula a Densidade Espectral de Potência usando o mesmo Welch
G_ref_raw, _, _, n_seg_ref = welch_cruzado(p_ref, p_ref, NFFT_C, w_C, step)
G_ref = (G_ref_raw / n_seg_ref) * fator_escala

# Frequências centrais de 1 oitava desejadas para comparação
f_centre_1oct = np.array([63, 125, 250, 500, 1000, 2000, 4000, 8000], dtype=float)
f_min_1oct = f_centre_1oct / np.sqrt(2)
f_max_1oct = f_centre_1oct * np.sqrt(2)
n_bands_1oct = len(f_centre_1oct)

Lp_ref = np.zeros(n_bands_1oct)

# Filtro por bandas de 1 oitava em pós-processamento
for band in range(n_bands_1oct):
    idx_band = np.where((f >= f_min_1oct[band]) & (f <= f_max_1oct[band]))[0]

    if idx_band.size > 0:
        # Integra a PSD de pressão na banda multiplicando pelo df (resulta em Pa^2)
        p_rms2_band = np.sum(G_ref[idx_band]) * df

        # Calcula o Lp na banda em dB (referência P0 = 20e-6 Pa)
        Lp_ref[band] = 10 * np.log10(p_rms2_band / (P0 ** 2))
    else:
        Lp_ref[band] = 0

# Cálculo do Nível de Potência (pressão de referência)
Lw_dB = Lp_ref + 10 * np.log10(S)

# ------------------------------------------------------------
# 2. Integração da Sonda para Bandas de 1 Oitava
# ------------------------------------------------------------
# As frequências centrais e de corte (f_centre_1oct, f_min_1oct, f_max_1oct)
# já foram definidas na etapa anterior.

I_1oct = np.zeros(n_bands_1oct)

for band in range(n_bands_1oct):
    idx_band = np.where((f >= f_min_1oct[band]) & (f <= f_max_1oct[band]))[0]

    if idx_band.size > 0:
        # Densidade de intensidade (Fahy)
        I_espectral = (1 / (rho * d * 2 * np.pi * f[idx_band])) * np.imag(G12_corr[idx_band])

        # Truncamento para ignorar ruído de baixa frequência abaixo do corte estipulado
        I_espectral[f[idx_band] < f_corte] = 0

        # Integração somando a energia dos bins (multiplicando pelo df)
        I_1oct[band] = np.sum(I_espectral) * df
    else:
        I_1oct[band] = I0

# Cálculo do Nível de Potência da Sonda em 1 Oitava
W_1oct = np.abs(I_1oct) * S
Lw_sonda_1oct = 10 * np.log10(W_1oct / 1e-12)

# ------------------------------------------------------------
# 3. Plotagem Corrigida (Figura 11)
# ------------------------------------------------------------
fig11 = plt.figure(11)
fig11.clf()
ax = fig11.gca()

# Desenhar as bandas reais (linhas horizontais de f_min a f_max)
for i in range(n_bands_1oct):
    # Plot Pressão de Referência (Vermelho)
    ax.plot([f_min_1oct[i], f_max_1oct[i]], [Lw_dB[i], Lw_dB[i]], 'r', linewidth=2.5)
    ax.plot(f_centre_1oct[i], Lw_dB[i], 'ro', markersize=6, markerfacecolor='r')

    # Plot Sonda (Azul)
    ax.plot([f_min_1oct[i], f_max_1oct[i]], [Lw_sonda_1oct[i], Lw_sonda_1oct[i]], 'b', linewidth=2.5)
    ax.plot(f_centre_1oct[i], Lw_sonda_1oct[i], 'bs', markersize=6, markerfacecolor='b')

ax.grid(True)
ax.set_xscale('log')  # Escala logarítmica

ax.set_xlabel('Frequency [Hz]', fontsize=14)
ax.set_ylabel('Sound Power Level L_w [dB]', fontsize=14)
ax.set_title('Sound Power comparison in Octave Band: Sound Intensity Probe vs Reference Sound Pressure', fontsize=12)

h1, = ax.plot(np.nan, np.nan, 'b-', linewidth=2)
h2, = ax.plot(np.nan, np.nan, 'r-', linewidth=2)
ax.legend([h1, h2], ['Probe (PCB microphones, Fahy method)', 'Sound Pressure (Reference mic / ISO 3744)'],
          loc='best', fontsize=14)

ax.set_xlim([40, 12000])
ax.set_ylim([0, 110])

ax.set_xticks(f_centre_1oct)
ax.set_xticklabels(['63', '125', '250', '500', '1k', '2k', '4k', '8k'])
ax.xaxis.set_minor_formatter(NullFormatter())

# Para graves: diferença de pressão entre microfones pequenos é menor -> mais sensível a ruído elétrico ou ambiental.
# Para agudos: microfones muito próximos podem gerar aliasing na detecção de diferença de pressão se o sistema não tiver largura de banda suficiente.
# Maior d -> maior chance de interferências de fases múltiplas (reflexões do ambiente) afetarem a leitura.
# Menor d -> reduz efeito de reverberação, mas mede uma diferença de pressão muito pequena, tornando a intensidade instável.
# Diferenças de fase entre microfones aumentam com d!!!!!!!

# desvio correções: (a janela e welch resolve quase tudo)
# Interpolação espectral (Zero-padding)
# investigar distorção harmonica total
# janela com sidelobes menores, como Blackman-Harris ou Kaiser
# ISO 9614 exige janelas com energia corretamente ponderada para estimativa
# espectral = ver se bate

if __name__ == '__main__':
    plt.show()
