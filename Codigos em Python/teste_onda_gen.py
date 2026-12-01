"""Tradução de teste_onda_gen.m (onda com decaimento exponencial / Doppler, FFT, Welch e 1/3 de oitava)."""
import os

import matplotlib.pyplot as plt
import numpy as np
import sounddevice as sd
from scipy import signal


def hanning(N):
    """hanning(N) do MATLAB (janela de Hann simétrica SEM os extremos nulos)."""
    return 0.5 * (1 - np.cos(2 * np.pi * np.arange(1, N + 1) / (N + 1)))


plt.close('all')  # Fecha janelas antigas para não confundir

A = 1
f = 440            # Hz
c = 343            # velocidade do som (m/s)
lambda_ = c / f    # 'lambda' é palavra reservada em Python
k = 2 * np.pi / lambda_
omega = 2 * np.pi * f

# Equação da onda com decaimento exponencial
# onda = @(x,t) exp(-0.3*x).*sin(k*x - omega*t) + exp(-0.8*x)*0.5*A*sin(k*x - omega*t) + exp(-0.2*x).*sin(k*x - 2*omega*t);


def onda(x, t):
    return (np.exp(-0.3 * x) * np.sin(k * x - omega * t)
            + np.exp(-0.8 * x) * 0.5 * A * np.sin(k * x - omega * t)
            + np.exp(-0.2 * x) * np.sin(k * x - 0.82 * omega * t)
            + np.exp(-0.3 * x) * np.sin(k * x - 2 * omega * t)
            + np.exp(-0.8 * x) * 0.5 * A * np.sin(k * x - 2 * omega * t)
            + np.exp(-0.2 * x) * np.sin(k * x - 2 * 0.82 * omega * t))


x = np.linspace(0, 2 * lambda_, 300)
t = np.linspace(0, 2 / f, 300)
X, T = np.meshgrid(x, t)
P = onda(X, T)

# CORREÇÃO 1: Criar uma figura exclusiva para o plot 3D
fig1 = plt.figure(1)
ax = fig1.add_subplot(projection='3d')
ax.plot_surface(X, T, P, cmap='viridis', linewidth=0, antialiased=True)   # surf + shading interp
ax.set_xlabel('Posição (m)')
ax.set_ylabel('Tempo (s)')
ax.set_zlabel('Pressão')
ax.set_title('Propagação da Onda no Tempo e Espaço')

# ---------- Discretizando a onda ----------
dur = 4
# CORREÇÃO 2: Usar uma frequência de amostragem padrão de áudio
fs = 44100
N = fs * dur
audio = np.zeros(N)
v = 10   # m/s

for n in range(1, N + 1):
    t = (n - 1) / fs
    x = v * t              # posição do microfone
    audio[n - 1] = onda(x, t)

# CORREÇÃO 3: Normalizar o áudio entre -1 e 1 para poder ouvir o decaimento
audio_norm = audio / np.max(np.abs(audio))
if not os.environ.get('SEM_SOM'):   # (defina SEM_SOM=1 para não tocar o áudio)
    try:
        sd.play(audio_norm, fs)     # sound(audio_norm, fs)
    except Exception as e:
        print('Aviso: não foi possível tocar o áudio:', e)

# ---------- Passando para o Domínio da Frequência ----------
N_audio = len(audio)
Y = np.fft.fft(audio)
# Criando o eixo de frequências (apenas a metade positiva)
f_axis = np.arange(0, N_audio // 2 + 1) * (fs / N_audio)   # (0:(N_audio/2))
# Calculando a magnitude normalizada
P2 = np.abs(Y / N_audio)
P1 = P2[:len(f_axis)].copy()
P1[1:-1] = 2 * P1[1:-1]  # Ajuste de amplitude
Pref = 1

# Plotando o espectro
plt.figure(2)  # Mudamos para a Figura 2
plt.plot(f_axis, 20 * np.log10(P1 / Pref), linewidth=1.5)
plt.xlabel('Frequência (Hz)')
plt.ylabel('|P(f)| (dB)')
plt.title('Espectro do Sinal Captado (Doppler)')
plt.xlim(0, 1000)
plt.grid(True)

# ---------- Espectro janelado (Hanning) ----------
w = hanning(len(audio))
audio_janelado = audio * w
Y_jan = np.fft.fft(audio_janelado)
Pn2 = np.abs(Y_jan / N_audio)
Pn1 = Pn2[:len(f_axis)].copy()
Pn1[1:-1] = 2 * Pn1[1:-1]

plt.figure(3)
plt.plot(f_axis, 20 * np.log10(Pn1 / Pref), linewidth=1.5)
plt.xlabel('Frequência (Hz)')
plt.ylabel('|P(f)| (dB)')
plt.title('Espectro do Sinal (Janela Hanning)')
plt.xlim(0, 1000)
plt.grid(True)

# ---------- Método de Welch ----------
plt.figure(4)
# Tamanho da janela e sobreposição (overlap)
window_length = 2 ** 15
overlap = 0  # window_length *10;
f_welch, Pxx_welch = signal.welch(audio, fs=fs, window=hanning(window_length), noverlap=overlap,
                                  nfft=window_length, detrend=False, return_onesided=True,
                                  scaling='density')   # pwelch(audio, hanning(window_length), overlap, window_length, fs)

plt.plot(f_welch, 10 * np.log10(Pxx_welch), linewidth=1.5)
plt.xlabel('Frequência (Hz)')
plt.ylabel('Densidade de Potência (dB/Hz)')
plt.title('Espectro de Frequência - Método de Welch')
plt.xlim(0, 1000)
plt.grid(True)

# ---------- Filtro de 1/3 de Oitava ----------
# Nota: A função poctave requer o Audio Toolbox (MATLAB). Sem equivalente direto em Python:
# aqui é calculada a potência em bandas de 1/3 de oitava (base 2, fc = 1000*2^(m/3)) integrando a PSD de Welch
# (mesma ideia do poctave: potência por banda em escala linear), com gráfico de barras e eixo X logarítmico.
plt.figure(5)
try:
    f_oct = 1000.0 * 2.0 ** (np.arange(-12, 13) / 3.0)          # frequências centrais (~100 Hz a ~2.5 kHz)
    df_w = f_welch[1] - f_welch[0]
    P_oct = np.zeros(len(f_oct))
    for i, fc in enumerate(f_oct):
        dentro = (f_welch >= fc / 2 ** (1 / 6)) & (f_welch < fc * 2 ** (1 / 6))
        P_oct[i] = np.sum(Pxx_welch[dentro]) * df_w

    # Para 1/3 de oitava, o ideal é visualizar com gráfico de barras
    plt.bar(f_oct, 10 * np.log10(P_oct + np.finfo(float).tiny), width=f_oct * (2 ** (1 / 6) - 2 ** (-1 / 6)) * 0.8)
    plt.gca().set_xscale('log')  # Escala logarítmica no eixo X é padrão para oitavas
    plt.xlabel('Frequência Central (Hz)')
    plt.ylabel('Potência (dB)')
    plt.title('Análise em Bandas de 1/3 de Oitava')
    plt.grid(True)
    # Ajustando os limites de visualização para focar no somatório perto de 440Hz
    plt.xlim(100, 2000)
except Exception:
    print('Aviso: O gráfico de 1/3 de oitava não pôde ser gerado.')

plt.show()
