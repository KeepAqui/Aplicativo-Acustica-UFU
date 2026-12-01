"""Tradução de analise_espectral_wav.m (compara espectros de dois arquivos .wav de ruído rosa)."""
import numpy as np
import matplotlib.pyplot as plt
import soundfile as sf
from scipy import signal

from comum import caminho_dados, rms

eps = np.finfo(float).eps


def hann(N):
    """hann(N) do MATLAB (janela simétrica, extremos nulos)."""
    return signal.get_window('hann', N, fftbins=False)


# --- 0. Configuração dos Arquivos (Mude apenas aqui no futuro) ---
arquivo1 = 'pink_pd.wav'
arquivo2 = 'pink_matlab.wav'
nome_sinal1 = 'Sinal 1 (PD)'
nome_sinal2 = 'Sinal 2 (MATLAB)'

# --- 1. Carregamento e Preparação ---
amostra_sinal1, fs_sinal1 = sf.read(str(caminho_dados(arquivo1)), always_2d=True)   # audioread
amostra_sinal2, fs_sinal2 = sf.read(str(caminho_dados(arquivo2)), always_2d=True)

if fs_sinal1 != fs_sinal2:
    print('Atenção: Reamostrando %s (%d Hz) para igualar a %s (%d Hz)...' %
          (nome_sinal2, fs_sinal2, nome_sinal1, fs_sinal1))

    # Reamostra o Sinal 2 para ter a mesma taxa do Sinal 1
    amostra_sinal2 = signal.resample_poly(amostra_sinal2, fs_sinal1, fs_sinal2, axis=0)   # resample

    # Atualiza a taxa de amostragem do Sinal 2 para a nova taxa
    fs_sinal2 = fs_sinal1
fs = fs_sinal1

# Garante mono
if amostra_sinal1.shape[1] > 1:
    amostra_sinal1 = amostra_sinal1[:, [0]]
if amostra_sinal2.shape[1] > 1:
    amostra_sinal2 = amostra_sinal2[:, [0]]
amostra_sinal1 = amostra_sinal1[:, 0]   # vetor 1-D
amostra_sinal2 = amostra_sinal2[:, 0]

# Trunca para o mesmo comprimento
num_amostras = min(len(amostra_sinal1), len(amostra_sinal2))
amostra_sinal1 = amostra_sinal1[:num_amostras]
amostra_sinal2 = amostra_sinal2[:num_amostras]

# --- 1.5 "Blindagem": Remoção do Nível DC e Normalização RMS ---
# Subtrai a média global do sinal para forçar o nível DC (0 Hz) a ser zero.
amostra_sinal1 = amostra_sinal1 - amostra_sinal1.mean()
amostra_sinal2 = amostra_sinal2 - amostra_sinal2.mean()

# NORMALIZAÇÃO RMS: Iguala a "energia" (volume) dos dois sinais.
# Isso garante que a diferença de magnitude foque apenas no "EQ" do ruído,
# e não em qual arquivo foi gravado com volume mais alto.
amostra_sinal1 = amostra_sinal1 / rms(amostra_sinal1)
amostra_sinal2 = amostra_sinal2 / rms(amostra_sinal2)

# --- 2. Parâmetros de Análise ---
NFFT = 2 ** 13
overlap = 0.5
noverlap = int(round(NFFT * overlap))
janela = hann(NFFT)

# --- 3. FFT Pura (Espectro de Magnitude) ---
fft_sinal1 = np.fft.fft(amostra_sinal1)
fft_sinal2 = np.fft.fft(amostra_sinal2)

mag_pura_sinal1 = np.abs(fft_sinal1 / num_amostras)
mag_pura_sinal1 = mag_pura_sinal1[:num_amostras // 2 + 1]
mag_pura_sinal1[1:-1] = 2 * mag_pura_sinal1[1:-1]

mag_pura_sinal2 = np.abs(fft_sinal2 / num_amostras)
mag_pura_sinal2 = mag_pura_sinal2[:num_amostras // 2 + 1]
mag_pura_sinal2[1:-1] = 2 * mag_pura_sinal2[1:-1]

eixo_freq_fft = fs * np.arange(num_amostras // 2 + 1) / num_amostras

plt.figure(1)
plt.plot(eixo_freq_fft, 20 * np.log10(mag_pura_sinal1 + eps), 'b-', label=nome_sinal1)
plt.plot(eixo_freq_fft, 20 * np.log10(mag_pura_sinal2 + eps), 'r-', label=nome_sinal2)
plt.title('1. Espectro FFT Puro (Magnitude Crua)')
plt.xlabel('Frequência (Hz)')
plt.ylabel('Magnitude (dBFS)')
plt.legend()
plt.xlim(0, 8200)
plt.ylim(-100, 0)
plt.grid(True)

# --- 4. Método de Welch (Densidade Espectral de Potência - PSD) ---
# pwelch(x, janela, noverlap, NFFT, fs): PSD unilateral, sem detrend
eixo_freq_welch, psd_sinal1 = signal.welch(amostra_sinal1, fs=fs, window=janela, noverlap=noverlap,
                                           nfft=NFFT, detrend=False, return_onesided=True, scaling='density')
_, psd_sinal2 = signal.welch(amostra_sinal2, fs=fs, window=janela, noverlap=noverlap,
                             nfft=NFFT, detrend=False, return_onesided=True, scaling='density')

plt.figure(2)
plt.plot(eixo_freq_welch, 10 * np.log10(psd_sinal1 + eps), 'b-', linewidth=1.2, label=nome_sinal1)
plt.plot(eixo_freq_welch, 10 * np.log10(psd_sinal2 + eps), 'r-', linewidth=1.2, label=nome_sinal2)
plt.title('2. Densidade Espectral de Potência (Welch, NFFT=%d)' % NFFT)
plt.xlabel('Frequência (Hz)')
plt.ylabel('PSD (dB/Hz)')
plt.legend()
plt.xlim(0, 8200)
plt.grid(True)

# --- 5. Análise de Magnitude (Diferença Relativa) ---
# Subtrai a magnitude de um sinal pela do outro em decibéis.
# - Se o valor for Positivo (> 0): O Sinal 1 é mais forte naquela frequência.
# - Se o valor for Negativo (< 0): O Sinal 2 é mais forte naquela frequência.
diferenca_magnitude = 10 * np.log10(psd_sinal1 + eps) - 10 * np.log10(psd_sinal2 + eps)

plt.figure(3)
# Plota a diferença real sem nenhum tipo de alteração ou suavização
plt.plot(eixo_freq_welch, diferenca_magnitude, 'b-', linewidth=1, label='Diferença (Sinal 1 - Sinal 2)')

# Plota a linha de referência no 0 dB (onde ambos são exatamente iguais)
plt.axhline(0, color='k', linestyle='--', linewidth=1.5, label='Referência (0 dB = Iguais)')   # yline

plt.title('3. Diferença de Magnitude (%s vs %s)' % (nome_sinal1, nome_sinal2))
plt.xlabel('Frequência (Hz)')
plt.ylabel('Diferença (dB)')
plt.legend()
plt.xlim(0, 8200)
plt.ylim(-20, 10)  # Um limite de 15 dB para cima e para baixo costuma ser ideal para áudio
plt.grid(True)

# --- 6. Análise de Coerência (Usando a Fórmula Explícita) ---
# Para aplicar a fórmula C = |G12|^2 / (G11 * G22), precisamos dos espectros
# calculados exatamente com os mesmos parâmetros de Welch.
# G11 e G22 (Auto-espectros) são idênticos aos Pxx calculados no Passo 4.
auto_espectro_sinal1 = psd_sinal1
auto_espectro_sinal2 = psd_sinal2

# G12 (Espectro Cruzado / Cross-Power Spectral Density)
# Usamos 'csd' (cpsd do MATLAB), que aplica o método de Welch cruzado sob o capô
# (scipy.csd é o conjugado do cpsd do MATLAB; só o módulo é usado aqui)
eixo_freq_coh, espectro_cruzado = signal.csd(amostra_sinal1, amostra_sinal2, fs=fs, window=janela,
                                             noverlap=noverlap, nfft=NFFT, detrend=False,
                                             return_onesided=True, scaling='density')

# Aplicação exata da fórmula matemática da Coerência Magnitude-Quadrada
coerencia_manual = (np.abs(espectro_cruzado) ** 2) / (auto_espectro_sinal1 * auto_espectro_sinal2)

plt.figure(4)
plt.plot(eixo_freq_coh, coerencia_manual, 'g-', linewidth=1.2)
plt.title('4. Coerência Magnitude-Quadrada (Física espera ~0 aqui)')
plt.xlabel('Frequência (Hz)')
plt.ylabel('Coerência (0 a 1)')
plt.xlim(0, 8200)
plt.ylim(0, 1.1)
plt.grid(True)

plt.show()
