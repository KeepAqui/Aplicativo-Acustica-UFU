"""Funções compartilhadas pelos scripts de aquisição (placa NI via nidaqmx).

Todas as aquisições salvam o sinal em VOLTS (média removida). A conversão para Pascal
(sensibilidade em Pa/V) é feita somente na análise (05_analise_9.py).
Mapeamento dos canais: c1 = ai0, c2 = ai2 (como nos .m originais).
"""
import sys
from pathlib import Path

import numpy as np

from comum import PASTA_DADOS

FS_PADRAO = 2 ** 14          # 16384 Hz
CANAIS_AI = {"c1": "ai0", "c2": "ai2"}


def caminho_saida(nome, sobrescrever=False):
    """Caminho dentro de dados/. Recusa sobrescrever dados já coletados, salvo --sobrescrever."""
    PASTA_DADOS.mkdir(exist_ok=True)
    p = PASTA_DADOS / nome
    if p.exists() and not sobrescrever:
        sys.exit(f"ERRO: {p.name} já existe em dados/. Use --sobrescrever se for mesmo regravar.")
    return p


def adquirir(canais, duracao, dispositivo="Dev1", fs=FS_PADRAO):
    """Adquire `duracao` segundos nos canais pedidos (ex.: ['c1','c2']).

    Retorna (tempo, [sinal_canal1, ...]) em volts, com a média removida.
    """
    import nidaqmx  # importado aqui para o módulo funcionar sem a placa/driver instalados
    from nidaqmx.constants import AcquisitionType

    n = int(duracao * fs)
    with nidaqmx.Task() as s:
        for c in canais:
            s.ai_channels.add_ai_voltage_chan(f"{dispositivo}/{CANAIS_AI[c]}")
        s.timing.cfg_samp_clk_timing(fs, sample_mode=AcquisitionType.FINITE, samps_per_chan=n)
        fs_real = s.timing.samp_clk_rate
        s.start()
        dados = s.read(number_of_samples_per_channel=n, timeout=n / fs_real + 10.0)
        s.stop()
    dados = np.asarray(dados, dtype=float).reshape(len(canais), -1)
    if dados.size == 0:
        raise RuntimeError("Nenhum dado foi adquirido.")
    tempo = np.arange(dados.shape[1]) / fs_real
    return tempo, [d - d.mean() for d in dados]


def salvar(caminho, tempo, sinal, delimitador="\t"):
    """Salva duas colunas [tempo, sinal] (formato lido por carregar_txt)."""
    np.savetxt(caminho, np.column_stack([tempo, sinal]), fmt="%.7e", delimiter=delimitador)
    print("Salvo:", caminho)


def mostrar(tempo, sinais, titulos):
    """Gráfico rápido dos sinais para conferir a gravação."""
    import matplotlib.pyplot as plt
    fig, eixos = plt.subplots(len(sinais), 1, sharex=True, squeeze=False)
    for ax, y, t in zip(eixos[:, 0], sinais, titulos):
        ax.plot(tempo, y)
        ax.set_ylabel("Amplitude [V]")
        ax.set_title(t)
        ax.grid(True)
    eixos[-1, 0].set_xlabel("Tempo [s]")
    fig.tight_layout()
    plt.show()
