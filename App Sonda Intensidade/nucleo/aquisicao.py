"""Aquisição com a placa NI (nidaqmx) ou simulada. Tudo salvo em VOLTS, média removida.

c1 = Dev1/ai0, c2 = Dev1/ai2, fs = 2^14 Hz (como nos scripts 01/03/04).
"""
import time

import numpy as np

FS_PADRAO = 2 ** 14
CANAIS_AI = {"c1": "ai0", "c2": "ai2"}

try:
    import nidaqmx  # noqa: F401
    from nidaqmx.constants import AcquisitionType
    TEM_DAQ = True
except Exception:  # driver/placa ausentes
    TEM_DAQ = False


def listar_dispositivos():
    """Nomes dos dispositivos NI visíveis (lista vazia sem driver)."""
    if not TEM_DAQ:
        return []
    try:
        from nidaqmx.system import System
        return [d.name for d in System.local().devices]
    except Exception:
        return []


def _simular(canais, duracao, fs, tipo, rng):
    n = int(duracao * fs)
    t = np.arange(n) / fs
    if tipo == "calibrador":
        # tom de 1 kHz: 114 dB ≈ 10 Pa rms ≈ 0,5 V rms para ~20 Pa/V
        base = 0.5 * np.sqrt(2) * np.sin(2 * np.pi * 1000 * t)
        return t, [base * (1.0 + 0.03 * i) + 1e-3 * rng.standard_normal(n) for i, _ in enumerate(canais)]
    # ruído "rosa" aproximado (integração leve do branco) comum aos canais + ruído próprio
    branco = rng.standard_normal(n)
    rosa = np.convolve(branco, np.ones(8) / 8, mode="same") + 0.3 * branco
    rosa *= 0.05 / rosa.std()
    sinais = []
    for i, _ in enumerate(canais):
        atraso = np.roll(rosa, i * 1)   # pequena defasagem entre os microfones
        sinais.append(atraso + 0.005 * rng.standard_normal(n))
    return t, sinais


def adquirir(canais, duracao, dispositivo="Dev1", fs=FS_PADRAO, simular=False, tipo="ruido"):
    """Adquire `duracao` s nos canais (ex.: ['c1','c2']). Devolve (tempo, [sinal,...]) em volts."""
    if simular or not TEM_DAQ:
        if not simular:
            raise RuntimeError("nidaqmx indisponível neste computador. Use o modo de simulação.")
        tempo, sinais = _simular(canais, duracao, fs, tipo, np.random.default_rng())
        return tempo, [s - s.mean() for s in sinais]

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


def monitorar(parar, dispositivo="Dev1", fs=FS_PADRAO, simular=False, canais=("c1", "c2"), bloco_s=0.1):
    """Gerador do monitor ao vivo: devolve blocos (n_canais, n) em volts, média removida, até `parar()` ser True.

    Com a placa abre UMA tarefa contínua e a fecha ao sair (criar/destruir a tarefa a cada bloco era o que
    travava o monitor). A leitura tem timeout curto para a thread sair logo ao parar.
    """
    n = max(64, int(bloco_s * fs))
    if simular or not TEM_DAQ:
        if not simular:
            raise RuntimeError("nidaqmx indisponível neste computador. Use o modo de simulação.")
        rng = np.random.default_rng()
        while not parar():
            _, sinais = _simular(list(canais), n / fs, fs, "ruido", rng)
            yield np.vstack([s - s.mean() for s in sinais])
            time.sleep(bloco_s)
        return

    with nidaqmx.Task() as tarefa:
        for c in canais:
            tarefa.ai_channels.add_ai_voltage_chan(f"{dispositivo}/{CANAIS_AI[c]}")
        tarefa.timing.cfg_samp_clk_timing(fs, sample_mode=AcquisitionType.CONTINUOUS, samps_per_chan=n * 20)
        tarefa.start()
        try:
            while not parar():
                d = np.asarray(tarefa.read(number_of_samples_per_channel=n, timeout=1.0), dtype=float)
                d = d.reshape(len(canais), -1)
                yield d - d.mean(axis=1, keepdims=True)
        finally:
            tarefa.stop()


def salvar_txt(caminho, tempo, sinal, delimitador="\t"):
    """Duas colunas [tempo, volts] (formato lido por carregar_txt)."""
    np.savetxt(caminho, np.column_stack([tempo, sinal]), fmt="%.7e", delimiter=delimitador)
