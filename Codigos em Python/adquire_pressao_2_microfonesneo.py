"""Tradução de adquire_pressao_2_microfonesneo.m (aquisição de 2 microfones com placa NI - requer hardware)."""
import matplotlib.pyplot as plt
import numpy as np
import nidaqmx
from nidaqmx.constants import AcquisitionType

# MATLAB: global time sinal (preenchidos pelo callback plotData: time = TimeStamps, sinal = Data)
time = []
sinal = []

# daq.getDevices   % colocar no prompt de comando para buscar o nome da placa de aquisição

fs = 2 ** 14     # frequência de aquisição: 16384 Hz
n = 20 * fs      # determina o df, o multiplicador de fs é o tempo em segundos

# aquisicao dos sinais
s = nidaqmx.Task()
s.ai_channels.add_ai_voltage_chan('Dev1/ai0')
s.ai_channels.add_ai_voltage_chan('Dev1/ai2')
# s.ai_channels.add_ai_voltage_chan('Dev3/ai2')
# s.ai_channels.add_ai_voltage_chan('Dev3/ai3')
s.timing.cfg_samp_clk_timing(fs, sample_mode=AcquisitionType.FINITE, samps_per_chan=n)  # s.Rate=fs; NumberOfScans=n
fs = s.timing.samp_clk_rate   # fs=s.Rate;
T = n / fs
dt = T / n
df = fs / n

na = 1  # número de médias

for j in range(1, na + 1):

    canal1 = np.zeros(n)
    canal2 = np.zeros(n)
    media = j
    print('media =', media)
    # prepare / startBackground / wait + callback plotData: aqui a leitura bloqueante já devolve os dados
    s.start()
    dados = s.read(number_of_samples_per_channel=n, timeout=T + 10.0)   # lista [canal][amostra]
    s.stop()
    sinal = np.asarray(dados, dtype=float).T          # (n, 2) como event.Data
    time = np.arange(sinal.shape[0]) / fs             # como event.TimeStamps

    if sinal.size == 0:
        raise RuntimeError('Nenhum dado foi adquirido.')

    posicao = 0  # MATLAB: posicao=1
    tamanho = len(sinal[posicao:, 0])
    canal1[:tamanho] = sinal[posicao:, 0]
    canal2[:tamanho] = sinal[posicao:, 1]

    canal1 = canal1 - canal1.mean()
    canal2 = canal2 - canal2.mean()

    t = time
    tempo = np.arange(n) * dt   # 0:dt:(n-1)*dt

    plt.figure(1)
    plt.subplot(3, 1, 1)
    plt.plot(tempo, canal1)
    plt.xlabel(' Tempo  [s]')
    plt.ylabel(' Amplitude [V]')
    plt.title('Sinal do Canal 1')
    plt.grid(True)
    plt.subplot(3, 1, 2)
    plt.plot(tempo, canal2)
    plt.xlabel(' Tempo  [sec]')
    plt.ylabel(' Amplitude [V]')
    plt.title('Sinal do Canal 2')
    plt.grid(True)
    plt.subplot(3, 1, 3)
    plt.plot(tempo, canal1)
    plt.plot(tempo, canal2)
    plt.xlabel(' Tempo  [sec]')
    plt.ylabel(' Amplitude [V]')
    plt.title('Sinais Canal 1 e Canal 2')
    plt.grid(True)

s.close()

final_t1 = np.column_stack([tempo, canal1])
np.savetxt('Ruido_Rosa_CampoAberto_aq1_48mm_ch1semsps.txt', final_t1, fmt='%.7e', delimiter='  ')  # save ... -ASCII
# template oXX.txt final_t1 -ASCII

final_t2 = np.column_stack([tempo, canal2])
np.savetxt('Ruido_Rosa_CampoAberto_aq1_48mm_ch2semsps.txt', final_t2, fmt='%.7e', delimiter='  ')

# 1002 mm

# Ruido_Rosa_CampoReverberante_aq1_spacB_c1s
# Ruido_Rosa_CampoReverberante_aq1_spacB_c2s

plt.show()
