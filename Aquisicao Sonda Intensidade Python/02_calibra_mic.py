"""PASSO 2 - Calcular a sensibilidade (Pa/V) de cada microfone a partir da gravação do calibrador.

    python 02_calibra_mic.py --canal c1
    python 02_calibra_mic.py --canal c2

Anote os valores e coloque em `sensibilidade1` (c1) e `sensibilidade2` (c2) no início de 05_analise_9.py.
Baseado em calibra_mic.m (calibrador de 114 dB SPL).
"""
import argparse

import numpy as np

from comum import carregar_txt, rms

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--canal", choices=["c1", "c2"], default="c1")
ap.add_argument("--nivel", type=float, default=114.0, help="nível do calibrador em dB SPL (padrão 114)")
a = ap.parse_args()

# --- Dados de entrada
X114 = carregar_txt(f"X114_{a.canal}.txt")
sinal_volts = X114[:, 1]
LSPL_ref = a.nivel

# --- Parâmetros do calibrador
p_ref = 20e-6                                # pressão de referência (Pa)
p_rms_ref = p_ref * 10 ** (LSPL_ref / 20)    # pressão RMS real em Pa

# --- Fator de calibração (Volts -> Pascal)
v_rms = rms(sinal_volts)
fator_calib = p_rms_ref / v_rms
print(f"[{a.canal}] Fator de calibração: {fator_calib:.6f} Pa/V")

# --- Verificação
sinal_calibrado_Pa = sinal_volts * fator_calib
sinal_calibrado_dB = 20 * np.log10(rms(sinal_calibrado_Pa) / p_ref)
print(f"[{a.canal}] Nível calculado: {sinal_calibrado_dB:.2f} dB SPL")
