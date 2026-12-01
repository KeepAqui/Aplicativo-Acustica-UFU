"""Tradução de analise_thd_calibrador.m

SCRIPT: analise_thd_calibrador
Objetivo: Quantificar a Distorção Harmônica Total (THD) do hardware
sob excitação de 114 dB a 1000 Hz, sem swapping.
"""
import matplotlib.pyplot as plt
import numpy as np
from scipy import signal

from comum import carregar_txt, welch_cruzado   # welch_cruzado (embutida no final do .m original)


def hanning(N):
    """hanning(N) do MATLAB (janela de Hann simétrica SEM os extremos nulos)."""
    return 0.5 * (1 - np.cos(2 * np.pi * np.arange(1, N + 1) / (N + 1)))


# ------------------------------------
# 1. Parâmetros de Aquisição e Sensibilidade
# ------------------------------------
sensibilidade1 = 20.92838  # V/Pa
sensibilidade2 = 21.57817  # V/Pa
fs = 2 ** 14               # Taxa de amostragem
NFFT_C = 2 ** 14           # Tamanho da janela da FFT

# ------------------------------------
# 2. Carregamento e Escalonamento dos Sinais
# ------------------------------------
A = carregar_txt('XX114_sem_bocal_c1.txt')
B = carregar_txt('XX114_sem_bocal_c2.txt')

# Conversão direta de Volts para Pascal
p1 = A[:, 1] * sensibilidade1
p2 = B[:, 1] * sensibilidade2

# ------------------------------------
# 3. Estimativa Espectral (Método de Welch)
# ------------------------------------
w_C = hanning(NFFT_C)
w_norm = np.sum(w_C ** 2)
noverlap = NFFT_C // 2
step = NFFT_C - noverlap

# Chama a função de Welch (embutida no final do script)
G11_bruto, G22_bruto, _, n_seg = welch_cruzado(p1, p2, NFFT_C, w_C, step)

# Fator de escala para Densidade Espectral de Potência (Pa²/Hz)
fator_escala = 2 / (fs * w_norm)
G11 = (G11_bruto / n_seg) * fator_escala
G22 = (G22_bruto / n_seg) * fator_escala

# Vetor de frequências
df = fs / NFFT_C
f = np.arange(NFFT_C // 2) * df

# ------------------------------------
# 4. Análise de Distorção Harmônica Total (THD)
# ------------------------------------
f_fund = 1000       # Frequência fundamental do calibrador [Hz]
num_harmonics = 5   # Avaliar até o 5º harmônico

# Encontrar o índice da frequência fundamental
idx_fund = np.argmin(np.abs(f - f_fund))

# Energia (potência) na frequência fundamental
energia_fund_ch1 = G11[idx_fund] * df
energia_fund_ch2 = G22[idx_fund] * df

# Inicializar somatório da energia das harmônicas
soma_energia_harm_ch1 = 0
soma_energia_harm_ch2 = 0

# Somar a energia dos múltiplos inteiros da fundamental
for k in range(2, num_harmonics + 1):
    f_harm = k * f_fund
    idx_harm = np.argmin(np.abs(f - f_harm))

    if f_harm <= f[-1]:
        soma_energia_harm_ch1 = soma_energia_harm_ch1 + (G11[idx_harm] * df)
        soma_energia_harm_ch2 = soma_energia_harm_ch2 + (G22[idx_harm] * df)

# Cálculo do THD em porcentagem (Razão RMS)
THD_ch1 = (np.sqrt(soma_energia_harm_ch1) / np.sqrt(energia_fund_ch1)) * 100
THD_ch2 = (np.sqrt(soma_energia_harm_ch2) / np.sqrt(energia_fund_ch2)) * 100

# ------------------------------------
# 5. Resultados e Gráficos de Validação
# ------------------------------------
print('====================================================')
print('   Análise de THD no Calibrador (114 dB @ 1000 Hz)  ')
print('====================================================')
print('THD Canal 1: ' + '%.3f' % THD_ch1 + ' %')
print('THD Canal 2: ' + '%.3f' % THD_ch2 + ' %')
print('====================================================')

# Plot de verificação visual
plt.figure(1)
plt.subplot(2, 1, 1)
plt.plot(f, 10 * np.log10(G11 / (20e-6) ** 2))
plt.xlim(0, 6500)
plt.xlabel('Frequência [Hz]')
plt.ylabel('Amplitude [dB]')
plt.title('Espectro Canal 1 - THD = %.2f%%' % THD_ch1)
plt.grid(True)

plt.subplot(2, 1, 2)
plt.plot(f, 10 * np.log10(G22 / (20e-6) ** 2))
plt.xlim(0, 6500)
plt.xlabel('Frequência [Hz]')
plt.ylabel('Amplitude [dB]')
plt.title('Espectro Canal 2 - THD = %.2f%%' % THD_ch2)
plt.grid(True)

plt.show()
