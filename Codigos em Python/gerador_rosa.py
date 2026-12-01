"""Tradução de gerador_rosa.m."""
import numpy as np
import soundfile as sf


def pinknoise(N, rng=None):
    """Gerador de ruído rosa (equivalente ao pinknoise do MATLAB): densidade de potência ~ 1/f,
    obtido por modelagem espectral (1/sqrt(f) na amplitude) de ruído branco gaussiano; desvio padrão ajustado a ~0.033, o
    valor observado no pink_matlab.wav gerado originalmente pelo pinknoise do MATLAB (pico ~0.14, sem saturação)."""
    rng = np.random.default_rng() if rng is None else rng
    X = np.fft.rfft(rng.standard_normal(N))
    f = np.arange(X.size, dtype=float)
    f[0] = 1.0                      # evita divisão por zero (DC)
    X = X / np.sqrt(f)
    X[0] = 0.0                      # sem nível DC
    y = np.fft.irfft(X, N)
    return 0.033 * y / np.std(y)


# 1. Defina a taxa de amostragem e a duração
fs = 44100
duracao = 60         # Alterado para 10 segundos
N = fs * duracao     # Número total de amostras

# 2. Gere o ruído rosa mono
y = pinknoise(N)

# 3. Salve o áudio em um arquivo .wav
# (audiowrite do MATLAB satura amostras fora de [-1,1]; soundfile faz o mesmo em PCM_16)
sf.write('pink_matlab.wav', y, fs)
