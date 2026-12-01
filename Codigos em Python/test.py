"""Tradução de test.m (onda com efeito Doppler, espectro simples e janelado)."""
import os

import matplotlib.pyplot as plt
import numpy as np
import sounddevice as sd


def hanning(N):
    """hanning(N) do MATLAB (janela de Hann simétrica SEM os extremos nulos)."""
    return 0.5 * (1 - np.cos(2 * np.pi * np.arange(1, N + 1) / (N + 1)))


A = 1
f = 440           # Hz
c = 343           # velocidade do som (m/s)

lambda_ = c / f   # 'lambda' é palavra reservada em Python
k = 2 * np.pi / lambda_
omega = 2 * np.pi * f

# onda = @(x,t) 0.5*A*sin(k*x - omega*t)  -0.2*A*cos(2*k*x - omega*t);
# onda = @(x,t) exp(-0.3*x).*sin(k*x - omega*t) + exp(-0.8*x)*0.5*A*sin(k*x - omega*t);


def onda(x, t):
    return (np.exp(-0.3 * x) * np.sin(k * x - omega * t)
            + np.exp(-0.8 * x) * 0.5 * A * np.sin(k * x - omega * t)
            + np.exp(-0.2 * x) * np.sin(k * x - 0.82 * omega * t))


x = np.linspace(0, 2 * lambda_, 300)
t = np.linspace(0, 2 / f, 300)

X, T = np.meshgrid(x, t)

P = onda(X, T)

fig0 = plt.figure()
ax = fig0.add_subplot(projection='3d')
ax.plot_surface(X, T, P, cmap='viridis', linewidth=0, antialiased=True)   # surf + shading interp
ax.set_xlabel('Posição (m)')
ax.set_ylabel('Tempo (s)')
ax.set_zlabel('Pressão')


# ---------- discretizando a onda ----------


dur = 4
fs = 4100

N = fs * dur
audio = np.zeros(N)

v = 10   # m/s

for n in range(1, N + 1):
    t = (n - 1) / fs
    x = v * t              # posição do microfone
    audio[n - 1] = onda(x, t)

if not os.environ.get('SEM_SOM'):   # (defina SEM_SOM=1 para não tocar o áudio)
    try:
        sd.play(audio, fs)          # sound(audio,fs)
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
P1[1:-1] = 2 * P1[1:-1]  # Ajuste de amplitude para espectro unilateral

Pref = 1

# Plotando o espectro
plt.figure(1)
plt.plot(f_axis, 20 * np.log10(P1 / Pref), linewidth=1.5)
plt.xlabel('Frequência (Hz)')
plt.ylabel('|P(f)|')
plt.title('Espectro de Frequência do Sinal Captado (Efeito Doppler)')
plt.xlim(0, 1000)  # Limitando o zoom para ver melhor perto de 440 Hz
plt.grid(True)


# ---------- Plotando e criando o espectro janelado ----------


w = hanning(len(audio))
audio_janelado = audio * w


# ---------- Passando para o Domínio da Frequência ----------
N_audio_janelado = len(audio_janelado)
Y = np.fft.fft(audio_janelado)

# Criando o eixo de frequências (apenas a metade positiva)
f_axis = np.arange(0, N_audio_janelado // 2 + 1) * (fs / N_audio_janelado)

# Calculando a magnitude normalizada
Pn2 = np.abs(Y / N_audio_janelado)
Pn1 = Pn2[:len(f_axis)].copy()
Pn1[1:-1] = 2 * Pn1[1:-1]  # Ajuste de amplitude para espectro unilateral


plt.figure(2)
plt.plot(f_axis, 20 * np.log10(Pn1 / Pref), linewidth=1.5)
plt.xlabel('Frequência (Hz)')
plt.ylabel('|P(f)|')
plt.title('Espectro de Frequência do Sinal Captado (Efeito Doppler) janelado en hanning')
plt.xlim(0, 1000)  # Limitando o zoom para ver melhor perto de 440 Hz
plt.grid(True)

plt.show()
