"""Tradução de adquire_pressao_sonora.m (aquisição de 1 microfone com placa NI - requer hardware)."""
import matplotlib.pyplot as plt
import numpy as np
import nidaqmx
from nidaqmx.constants import AcquisitionType

# MATLAB: global time sinal (preenchidos pelo callback plotData)
time = []
sinal = []

# daq.getDevices

fs = 2 ** 14  # frequencia de aquisicao
n = 10 * fs   # determina o df

# aquisicao dos sinais
s = nidaqmx.Task()
s.ai_channels.add_ai_voltage_chan('Dev1/ai2')
# s.ai_channels.add_ai_voltage_chan('Dev2/ai1')  # IEPE
# s.ai_channels.add_ai_voltage_chan('Dev5/ai2')

s.timing.cfg_samp_clk_timing(fs, sample_mode=AcquisitionType.FINITE, samps_per_chan=n)
fs = s.timing.samp_clk_rate   # fs=s.Rate;
T = n / fs
dt = T / n
df = fs / n

na = 1  # nro de medias

for j in range(1, na + 1):

    canal1 = np.zeros(n)
    # canal2=canal1;
    media = j
    print('media =', media)
    s.start()
    dados = s.read(number_of_samples_per_channel=n, timeout=T + 10.0)
    s.stop()
    sinal = np.asarray(dados, dtype=float).reshape(1, -1).T   # (n, 1) como event.Data
    time = np.arange(sinal.shape[0]) / fs

    # usar sensibilidade=1 para a medição com o calibrador, ou fc caso tenha usado o programa de calibração
    sensibilidade = [1]

    posicao = 0  # MATLAB: posicao=1
    tamanho = len(sinal[posicao:, 0])
    canal1[:tamanho] = sinal[posicao:, 0] * sensibilidade[0]
    # canal2(1:tamanho)=sinal(posicao:end,2)./sensibilidade(2);
    del posicao

    t = time
    n = len(canal1)
    tempo = np.arange(n) * dt            # 0:dt:(n-1)*dt
    frequencia = np.arange(n) * df       # vetor das frequencias

    # Cálculo das Transformadas de Fourier
    if j == 1:
        gff = np.zeros(n, dtype=complex)   # inicializa vetores

    P = np.fft.fft(canal1) * (2 / n)  # Cálculo das Transformadas de Fourier
    gff = gff + np.conj(P) * P        # soma dos espectros da força

    y = np.fft.fft(canal1) / canal1.size

    plt.figure(1)
    plt.plot(tempo, canal1)
    plt.xlabel(' Tempo  [s]')
    plt.ylabel(' Amplitude [V]')
    plt.title('Sinal do Canal1')
    plt.grid(True)

s.close()

# Calculo dos estimadores
gff = gff / na  # estimador Gaa

C = np.zeros((n // 2, 1), dtype=complex)
C[:, 0] = P[:n // 2]
freq = frequencia[:n // 2]

# construção dos graficos
plt.figure(2)
plt.plot(freq, np.abs(y[:y.size // 2]))
plt.xlabel(' Frequencia  [ Hz ]')
plt.ylabel('Amplitude dB')
plt.grid(True)

# usar "save X114.txt final_t -ASCII" para a calibração
# usar "sinal_tempo.txt final_t -ASCII" para a calibração

final_t = np.column_stack([tempo, canal1])
final_t[:, 1] = final_t[:, 1] - final_t[:, 1].mean()
# save X114.txt final_t -ASCII
np.savetxt('X114_c2.txt', final_t, fmt='%.7e', delimiter='\t')  # save ... -ASCII -tabs

# final_f=[freq' C(:,1)];
# save f_espec.txt final_f -ASCII

plt.show()
