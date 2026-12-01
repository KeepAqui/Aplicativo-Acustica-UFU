"""Tradução de analise_3_intensidade_sonora_Jose_filtrooitava_swapping_05_06.m"""
# ANALISE_1 29/03
import warnings

import numpy as np
import matplotlib.pyplot as plt

from comum import carregar_txt, welch_cruzado, rms

eps = np.finfo(float).eps


def hanning(N):
    """hanning(N) do MATLAB: janela simétrica sem os zeros das pontas."""
    n = np.arange(1, N + 1)
    return 0.5 * (1 - np.cos(2 * np.pi * n / (N + 1)))


def num2str(x):
    """Aproximação do num2str do MATLAB para escalares."""
    x = float(x)
    if x == int(x):
        return str(int(x))
    nd = max(int(np.floor(np.log10(abs(x)))) + 5, 5)
    return f"{x:.{nd}g}"


plt.close("all")
# ----------------------------------
#           Parâmetros de aquisição e arquivo
# ----------------------------------

# sensibilidade=[20.33 21.98];  % sensibilidade dos microfones e canais: do sistema de medição completo, linear em V/Pa, não dB
S_lin_1 = 20.33 / 1000  # Converte mV/Pa para V/Pa
S_lin_2 = 21.98 / 1000

# Carregando os arquivos de pressão sonora x tempo

sinal_tempo_canal_1 = carregar_txt("sinal_tempo_canal_1.txt")
sinal_tempo_canal_2 = carregar_txt("sinal_tempo_canal_2.txt")

## Segunda medida com microfones trocadas swapping
sinal_tempo_canal_1_trocado = carregar_txt("sinal_tempo_canal_1_trocado.txt")  # (94db)
sinal_tempo_canal_2_trocado = carregar_txt("sinal_tempo_canal_2_trocado.txt")

A = sinal_tempo_canal_1
B = sinal_tempo_canal_2

As = sinal_tempo_canal_1_trocado
Bs = sinal_tempo_canal_2_trocado


Vrms = rms(A[:, 1])
print("Vrms =", Vrms)
Prms = Vrms / S_lin_1
print("Prms =", Prms)
Lp = 20 * np.log10(Prms / 20e-6)
print("Lp =", Lp)


# p1=A(:,2).*sensibilidade(1); % sinal do microfone de canal 1L
# p2=B(:,2).*sensibilidade(2); % sinal do microfone de canal 2R
#
# p1s=As(:,2).*sensibilidade(1); % sinal do microfone deo canal 2L
# p2s=Bs(:,2).*sensibilidade(2); % sinal do microfone de canal 1R

p1 = A[:, 1] / S_lin_1  # Divide Volts por V/Pa para obter Pascals
p2 = B[:, 1] / S_lin_2
p1s = As[:, 1] / S_lin_1
p2s = Bs[:, 1] / S_lin_2


# EXPERIMENT PARAMETERS — change these for each measurement
d = 0.01      # mic spacing [m]  <- MEASURE ACCURATELY
fs = 2 ** 14  # acquisition sample rate [Hz]
rho = 1.225   # air density [kg/m³]
c = 343       # speed of sound [m/s]
I0 = 1e-12    # reference intensity [W/m²]
P0 = 20e-6    # reference pressure [Pa]
NFFT_C = 2 ** 13  # FFT window size — MUST be power of 2

tempo = A[:, 0]  # vetor de tempo

# deve ser a mesma utilizada na aquisição dos sinais
# obs: experimentar fs = 44.1kHz e observar o efeito no janelamento e no
# range

n = len(p1)           # determina o df
df = fs / n           # resolução em frequência
f = np.arange(0, n // 2) * df  # vetor das frequências (0:df:((n/2)-1)*df)

# ----------------------------------
#                  Plot no tempo
# ----------------------------------

fig1, ax = plt.subplots(6, 1, num=1, figsize=(8, 11))
ax[0].plot(tempo, p1)
# axis([0 20 -.05 0.05])
ax[0].set_xlabel(' Tempo  [s]')
ax[0].set_ylabel(' Amplitude [Pa]')
ax[0].set_title('Sinal do Canal 1')
ax[0].grid(True)
ax[1].plot(tempo, p2)
ax[1].set_xlabel(' Tempo  [s]')
ax[1].set_ylabel(' Amplitude [Pa]')
ax[1].set_title('Sinal do Canal 2')
ax[1].grid(True)
ax[2].plot(tempo, p1)
ax[2].plot(tempo, p2)
ax[2].set_xlabel(' Tempo  [s]')
ax[2].set_ylabel(' Amplitude [Pa]')
ax[2].set_title('Sinais Canal 1 e Canal 2')
ax[2].grid(True)
ax[3].plot(tempo, p1s)
ax[3].set_xlabel(' Tempo  [s]')
ax[3].set_ylabel(' Amplitude [Pa]')
ax[3].set_title('Sinal do Canal 1 SWAP')
ax[3].grid(True)
ax[4].plot(tempo, p2s)
ax[4].set_xlabel(' Tempo  [s]')
ax[4].set_ylabel(' Amplitude [Pa]')
ax[4].set_title('Sinal do Canal 2 SWAP')
ax[4].grid(True)
ax[5].plot(tempo, p1s)
ax[5].plot(tempo, p2s)
ax[5].set_xlabel(' Tempo  [s]')
ax[5].set_ylabel(' Amplitude [Pa]')
ax[5].set_title('Sinais Canal 1 e Canal 2 Trocados de lugar')
fig1.tight_layout()

# ----------------------------------
#                  Estimativa intensidade RMS
# ----------------------------------

rms_p1 = rms(p1)
rms_p2 = rms(p2)
Pmed = np.mean([rms_p1, rms_p2])
Imed = (Pmed ** 2) / (rho * 343)
print('Intensidade média no tempo linear Imed =  ' + num2str(Imed) + ' W/m^2 sem swapping')

# Cálculo da intensidade média em dB
Imed_dB = 10 * np.log10(Imed / I0)
print('Intensidade média em db Imed = ' + num2str(Imed_dB) + ' dB sem swapping')


# ----------------------------------
# Cálculo da média espectral pelo método de Welch
# Janela et Welch   MEdida 1
# ----------------------------------

w_C = hanning(NFFT_C)          # Janela de Hanning
w_norm = np.sum(w_C ** 2)      # Normalização da janela
noverlap = NFFT_C // 2         # Sobreposição (50%)
step = NFFT_C - noverlap

# Laço de segmentos (no MATLAB está inline: remove DC por janela, aplica Hanning,
# FFT, metade positiva, G11/G22/G12 = X1*conj(X1), X2*conj(X2), X1*conj(X2)).
# Aqui usa welch_cruzado de comum.py, que faz exatamente isso (somas, não médias).
G11, G22, G12, n_seg = welch_cruzado(p1, p2, NFFT_C, w_C, step)

# Média espectral convertida para Densidade Espectral de Potência (Pa²/Hz)
# O fator 2 recupera a energia da metade negativa da FFT descartada.
# w_norm (sum(w^2)) junto com fs garante a unidade Pa²/Hz.
fator_escala = 2 / (fs * w_norm)

G11 = (G11 / n_seg) * fator_escala
G22 = (G22 / n_seg) * fator_escala
G12 = (G12 / n_seg) * fator_escala

# Vetor de frequências
df = fs / NFFT_C
f = np.arange(0, NFFT_C // 2) * df

# Cálculo de coerência e magnitude/fase
coe = np.abs(G12) ** 2 / (G11 * G22)  # coerência: relação causal entre os sinais, quanto mais em fase, mais perto de 1
mag_g12 = np.abs(G12)
fase_g12 = np.angle(G12) * 180 / np.pi


# ----------------------------------
# Cálculo da média espectral pelo método de Welch
# Janela du Welch  Medida 2 (ou swapping)
# ----------------------------------

G11s, G22s, G12s, n_seg = welch_cruzado(p1s, p2s, NFFT_C, w_C, step)

# Média espectral convertida para Densidade Espectral de Potência (Pa²/Hz)
G11s = (G11s / n_seg) * fator_escala
G22s = (G22s / n_seg) * fator_escala
G12s = (G12s / n_seg) * fator_escala

# Vetor de frequências
# o mesmo do sem swapping

# Cálculo de coerência e magnitude/fase
coe = np.abs(G12s) ** 2 / (G11s * G22s)  # coerência: relação causal entre os sinais, quanto mais em fase, mais perto de 1
mag_g12s = np.abs(G12s)
fase_g12s = np.angle(G12s) * 180 / np.pi

# ----------------------------------
# ----------- Correção do espectro: swapping


G11_corr = (G11 + G11s) / 2
G22_corr = (G22 + G22s) / 2
G12_corr = (G12 + G12s) / 2  # média das densidades não subtração... comparar com chung

mag_g12_corr = np.abs(G12_corr)
fase_g12_corr = np.angle(G12_corr) * 180 / np.pi

# A coerência deve refletir a qualidade física do campo sonoro, não o
# artifício matemático do swapping. Calculamos a média das coerências reais.
coe_1 = np.abs(G12) ** 2 / (G11 * G22)      # Coerência da Medida 1
coe_s = np.abs(G12s) ** 2 / (G11s * G22s)   # Coerência da Medida 2 (swap)

coe_corr = (coe_1 + coe_s) / 2              # Coerência média representativa


# ----------------------------------
# --- CÁLCULOS ADICIONAIS NECESSÁRIOS Para espectro cruzado  ---
with np.errstate(divide="ignore", invalid="ignore"):
    H1 = G12_corr / G11_corr                 # Função transferência H1
    H2 = G22_corr / np.conj(G12_corr)        # Função transferência H2 (usualmente G22/G21, onde G21 = conj(G12))

# Magnitudes e fases das Funções de Transferência
mag_H1 = np.abs(H1)
fase_H1 = np.angle(H1) * (180 / np.pi)
mag_H2 = np.abs(H2)
fase_H2 = np.angle(H2) * (180 / np.pi)
# -------------------------------------------------------


# ----------------------------------
# Construção dos graficos
# ----------------------------------

with np.errstate(divide="ignore", invalid="ignore"):
    fig2, ax = plt.subplots(2, 1, num=2)
    ax[0].plot(f, np.sqrt(G11_corr))
    ax[0].set_xlabel('Frequência [Hz]')
    ax[0].set_ylabel('Amplitude [Pa]')
    ax[0].set_title('Espectro de Frequências do Canal 1 (Linear)')
    ax[0].grid(True)

    ax[1].plot(f, np.sqrt(G22_corr))
    ax[1].set_xlabel('Frequência [Hz]')
    ax[1].set_ylabel('Amplitude [Pa]')
    ax[1].set_title('Espectro de Frequências do Canal 2 (Linear)')
    ax[1].grid(True)
    fig2.tight_layout()

    # --- Figura 3: Espectros em dB (Equivalente à Fig 3 original) ---
    fig3, ax = plt.subplots(2, 1, num=3)
    ax[0].plot(f, 20 * np.log10(np.sqrt(G11_corr) / P0))
    ax[0].set_xlabel('Frequência [Hz]')
    ax[0].set_ylabel('Amplitude [dB]')
    ax[0].set_title('Espectro de Frequências do Canal 1 (dB)')
    ax[0].grid(True)

    ax[1].plot(f, 20 * np.log10(np.sqrt(G22_corr) / P0))
    ax[1].set_xlabel('Frequência [Hz]')
    ax[1].set_ylabel('Amplitude [dB]')
    ax[1].set_title('Espectro de Frequências do Canal 2 (dB)')
    ax[1].grid(True)
    fig3.tight_layout()

    # --- Figura 4: Densidade Espectral de Potência ---
    fig4, ax = plt.subplots(2, 1, num=4)
    ax[0].plot(f, 10 * np.log10(G11_corr / (P0 ** 2)))  # PSD é potência, logo 10*log10
    ax[0].set_xlabel('Frequência [Hz]')
    ax[0].set_ylabel('G11 [dB]')
    ax[0].set_title('Densidade Espectral de Potência')
    ax[0].grid(True)

    ax[1].plot(f, 10 * np.log10(G22_corr / (P0 ** 2)))
    ax[1].set_xlabel('Frequência [Hz]')
    ax[1].set_ylabel('G22 [dB]')
    ax[1].grid(True)
    fig4.tight_layout()

    # --- Figura 5: Espectro Cruzado e Coerência ---
    fig5, ax = plt.subplots(3, 1, num=5)
    ax[0].plot(f, 10 * np.log10(mag_g12_corr / (P0 ** 2)))
    ax[0].set_xlabel('Frequência [Hz]')
    ax[0].set_ylabel('Magnitude de G12 [dB]')
    ax[0].set_title('Densidade Espectral Cruzada Pura')
    ax[0].grid(True)

    ax[1].plot(f, fase_g12_corr)
    ax[1].set_xlabel('Frequência [Hz]')
    ax[1].set_ylabel('Fase de G12 [Graus]')
    ax[1].grid(True)

    ax[2].plot(f, coe_corr, 'g')  # Correção
    ax[2].set_xlabel('Frequência [Hz]')
    ax[2].set_ylabel('Coerência')
    ax[2].grid(True)
    fig5.tight_layout()

    # --- Figura 6: Função Transferência H1 ---
    fig6, ax = plt.subplots(2, 1, num=6)
    ax[0].plot(f, 20 * np.log10(mag_H1), 'r')  # H1 é adimensional (Pa/Pa), não divide por P0
    ax[0].set_xlabel('Frequência [Hz]')
    ax[0].set_ylabel('Magnitude da H1 [dB]')
    ax[0].set_title('Função Transferência H1')
    ax[0].grid(True)

    ax[1].plot(f, fase_H1, 'r')
    ax[1].set_xlabel('Frequência [Hz]')
    ax[1].set_ylabel('Fase da FT H1 [Graus]')
    ax[1].grid(True)
    fig6.tight_layout()

    # --- Figura 7: Função Transferência H2 ---
    fig7, ax = plt.subplots(2, 1, num=7)
    ax[0].plot(f, 20 * np.log10(mag_H2), 'r')  # H2 também é adimensional
    ax[0].set_xlabel('Frequência [Hz]')
    ax[0].set_ylabel('Magnitude da H2 [dB]')
    ax[0].set_title('Função Transferência H2')
    ax[0].grid(True)

    ax[1].plot(f, fase_H2, 'r')
    ax[1].set_xlabel('Frequência [Hz]')
    ax[1].set_ylabel('Fase da FT H2 [Graus]')
    ax[1].grid(True)
    fig7.tight_layout()


# ----------------------------------
# Intensidade pelo método de Fahy
# ----------------------------------

f_use = f.copy()
f_use[0] = f_use[0] + eps


# o erro parece estar no valor das linha abaixo:
I = (1 / (rho * d * 2 * np.pi * f_use)) * np.imag(G12_corr)
# I = (1 ./ (rho * d * 2 * pi .* f_use)) .* imag(G12);  usando a imag(G12),
# sem swapping o resultado dá 81 db no gráfico da figura 8 ( o esperado é
# 94db
# usando imag(g12_corr) pra plotar o mesmo gráfico, dá 67db
# o cálculo de filtro (no gráfico 10) também está distorcendo a intensidade final

I_bin = I * df  # Converte Densidade (W/m²/Hz) para Intensidade no bin (W/m²)

# Plot da intensidade
with np.errstate(divide="ignore", invalid="ignore"):
    fig8, ax = plt.subplots(num=8)
    # plot(f, 10*log10(abs(I ./ I0)));
    ax.plot(f, 10 * np.log10(np.abs(I_bin / I0)))
    ax.set_xlabel('Frequência [Hz]')
    ax.set_ylabel('Intensidade [dB]')
    ax.set_title('Intensidade por bin de frequência de Fahy com janelamento')
    ax.grid(True)


# implementar f max <=  c/(2d) e  fmin >=  c/(10d)  com base na norma ISO 9614-1:1993


# Para graves: diferença de pressão entre microfones pequenos é menor → mais sensível a ruído elétrico ou ambiental.
# Para agudos: microfones muito próximos podem gerar aliasing na detecção de diferença de pressão se o sistema não tiver largura de banda suficiente.

# Maior d → maior chance de interferências de fases múltiplas (reflexões do ambiente) afetarem a leitura.
# Menor d → reduz efeito de reverberação, mas mede uma diferença de pressão muito pequena, tornando a intensidade instável.

# Diferenças de fase entre microfones aumentam com d

# obs: fazer tabela de variáveis
# investigar o leve desvio leve de freq
# frequencia de 1000Hz pode ser por campo
# reverberante ou por -3db

# desvio correções:

# Interpolação espectral (Zero-padding)
# janela com sidelobes menores, como Blackman-Harris ou Kaiser

# ISO 9614 exige janelas com energia corretamente ponderada para estimativa
# espectral.

# --------------------------------
#       Filtro 1/3 em pós-processamento
# -------------------------------

# === Verificação da resolução ===
print('Resolução frequencial FFT : ' + num2str(df) + ' Hz')

# Para baixas frequências (< 100 Hz), são necessárias pelo menos 3 linhas FFT por banda
n_raies_31_5Hz = int(np.sum((f >= 28) & (f <= 35.5)))  # banda centrada em 31.5 Hz
print('Número de linhas na banda 31.5 Hz : ' + num2str(n_raies_31_5Hz))

if n_raies_31_5Hz < 3:
    warnings.warn('Resolução FFT insuficiente para baixas frequências! Aumente NFFT')

# ----------------------------------
#    Limites de validade ISO 9614-1
# ----------------------------------


# Cálculo das frequências limites
f_min_ISO = c / (10 * d)   # frequência mínima válida
f_max_ISO = c / (2 * d)    # frequência máxima válida

print('========================================')
print('Limites de validade ISO 9614-1:1993')
print('Distância entre microfones (d) = ' + num2str(d * 1000) + ' mm')
print('Velocidade do som (c) = ' + num2str(c) + ' m/s')
print('→ f_min válida = ' + num2str(f_min_ISO) + ' Hz')
print('→ f_max válida = ' + num2str(f_max_ISO) + ' Hz')
print('========================================')


# ----------------------------------
#    Filtragem por bandas de 1/3 de oitava
# ----------------------------------

# === 1. Definição das frequências centrais 1/3 de oitava (norma CEI 61260) ===
f_ref = 1000  # frequência de referência
bands_1_3 = 1 / 3  # terço de oitava

# Geração das frequências centrais de 20 Hz a 20 kHz
f_centre = np.array([20, 25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400,
                     500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000,
                     6300, 8000, 10000, 12500, 16000, 20000])

# === 2. Cálculo das frequências de corte para cada banda ===
f_min = f_centre / (2 ** (1 / 6))   # limite inferior
f_max = f_centre * (2 ** (1 / 6))   # limite superior

n_bands = len(f_centre)

# === 3. Inicialização dos espectros filtrados ===
G11_oct = np.zeros(n_bands)
G22_oct = np.zeros(n_bands)
G12_oct = np.zeros(n_bands, dtype=complex)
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
        coe_oct[band] = np.mean(coe_corr[idx_band])

        # Intensidade por banda (método de Fahy)
        f_centre_band = f_centre[band]
        if f_centre_band > 0:
            # 1. Calcula o espectro de intensidade apenas nos bins desta banda
            I_espectral_banda = (1 / (rho * d * 2 * np.pi * f[idx_band])) * np.imag(G12_corr[idx_band])

            # 2. Integra a intensidade na banda multiplicando por df
            I_oct[band] = np.sum(I_espectral_banda) * df
    else:
        G11_oct[band] = 0
        G22_oct[band] = 0
        G12_oct[band] = 0
        coe_oct[band] = 0
        I_oct[band] = 0

# ----------------------------------
#    Gráficos modificados com bandas de 1/3 de oitava e limites ISO 9614-1
# ----------------------------------

VERDE = (0, 0.6, 0)


def zona_iso(ax, cor, ylim_current):
    """patch(x_fill, y_fill, cor, 'FaceAlpha', 0.3, 'EdgeColor', 'none')"""
    x_fill = [f_min_ISO, f_max_ISO, f_max_ISO, f_min_ISO]
    y_fill = [ylim_current[0], ylim_current[0], ylim_current[1], ylim_current[1]]
    h = ax.fill(x_fill, y_fill, color=cor, alpha=0.3, edgecolor='none')[0]
    ax.set_ylim(ylim_current)
    return h


def xline(ax, x, label=None):
    h = ax.axvline(x, color='r', linestyle='--', linewidth=1.5)
    if label:
        ax.text(x, 0.98, label, transform=ax.get_xaxis_transform(), color='r',
                ha='right', va='top', fontsize=8, rotation=90)
    return h


with np.errstate(divide="ignore", invalid="ignore"):
    fig9, ax = plt.subplots(3, 1, num=9)
    ax[0].semilogx(f_centre, 10 * np.log10(G11_oct / (P0 ** 2)), 'o-', linewidth=2, color=VERDE)
    # Recuperação dos limites Y após o primeiro gráfico
    ylim_current = ax[0].get_ylim()
    # Adição das linhas de validade
    xline(ax[0], f_min_ISO, 'f_min = %.0f Hz' % f_min_ISO)
    xline(ax[0], f_max_ISO, 'f_max = %.0f Hz' % f_max_ISO)
    # Área sombreada para a região válida (corrigida)
    zona_iso(ax[0], (0.8, 0.8, 0.8), ylim_current)
    ax[0].set_xlabel('Frequência central [Hz]')
    ax[0].set_ylabel('Nível de pressão [dB]')
    ax[0].set_title('Espectro 1/3 de oitava - Canal 1 (zona sombreada = válida ISO 9614)')
    ax[0].grid(True)
    ax[0].set_xlim([20, 20000])

    ax[1].semilogx(f_centre, 10 * np.log10(G22_oct / (P0 ** 2)), 's-', linewidth=2, color=VERDE)
    ylim_current = ax[1].get_ylim()
    xline(ax[1], f_min_ISO, 'f_min = %.0f Hz' % f_min_ISO)
    xline(ax[1], f_max_ISO, 'f_max = %.0f Hz' % f_max_ISO)
    zona_iso(ax[1], (0.8, 0.8, 0.8), ylim_current)
    ax[1].set_xlabel('Frequência central [Hz]')
    ax[1].set_ylabel('Nível de pressão [dB]')
    ax[1].set_title('Espectro 1/3 de oitava - Canal 2 (zona sombreada = válida ISO 9614)')
    ax[1].grid(True)
    ax[1].set_xlim([20, 20000])

    h_coe, = ax[2].semilogx(f_centre, coe_oct, '^-', linewidth=2, color=VERDE)
    # Recuperação dos limites Y
    ylim_current = ax[2].get_ylim()
    # Zona de validade ISO
    h_zona = zona_iso(ax[2], (0.7, 0.9, 0.7), ylim_current)
    # Linhas
    xline(ax[2], f_min_ISO)
    xline(ax[2], f_max_ISO)
    # Linha de coerência mínima aceitável (ISO 9614)
    h_y = ax[2].axhline(0.95, color='k', linestyle='-', linewidth=1)
    ax[2].text(0.01, 0.95, 'γ² = 0.95 (norma ISO)', transform=ax[2].get_yaxis_transform(),
               ha='left', va='bottom', fontsize=8)
    ax[2].set_xlabel('Frequência central [Hz]')
    ax[2].set_ylabel('Coerência')
    ax[2].set_title('Coerência por banda de 1/3 de oitava (verde = zona válida ISO 9614)')
    ax[2].grid(True)
    ax[2].set_xlim([20, 20000])
    ax[2].set_ylim([0, 1.05])
    ax[2].legend([h_coe, h_zona, h_y],
                 ['Coerência medida', 'Zona válida ISO', 'Coerência γ² maior que 0.95'],
                 loc='lower right')
    fig9.tight_layout()

    # ----------

    fig10, ax = plt.subplots(num=10)
    L_oct = 10 * np.log10(np.abs(I_oct) / I0)
    ax.semilogx(f_centre, L_oct, 'd-', linewidth=2, color=VERDE)
    # Recuperação dos limites Y
    ylim_current = ax.get_ylim()
    # Linhas de validade
    ax.plot([f_min_ISO, f_min_ISO], list(ylim_current), color='r', linestyle='--', linewidth=1.5)
    ax.plot([f_max_ISO, f_max_ISO], list(ylim_current), color='r', linestyle='--', linewidth=1.5)
    # Texto explicativo
    ax.text(f_min_ISO * 1.2, np.max(L_oct[np.isfinite(L_oct)]) - 5,
            'Região válida\nISO 9614\n%.0f Hz → %.0f Hz' % (f_min_ISO, f_max_ISO),
            fontsize=9, bbox=dict(facecolor='w', edgecolor='none'))
    ax.set_ylim(ylim_current)
    ax.set_xlabel('Frequência central [Hz]')
    ax.set_ylabel('Intensidade [dB]')
    ax.set_title('Intensidade por bandas de 1/3 de oitava (Método de Fahy)')
    ax.grid(True)
    ax.set_xlim([20, 20000])

if __name__ == "__main__":
    plt.show()
