"""Tradução de calibra_mic.m."""
import numpy as np

from comum import carregar_txt, rms

#  Função para Calibração de Microfones
#  Desenvolvido em 20/08/2025

# --- Dados de entrada
X114_c1 = carregar_txt('X114_c1.txt')  # 13/10 | c1 = 19.954921 Pa/V  | c2 = 21.639887 Pa/V

# 28/10 c1 = 19.998078 Pa/V  | c2 = 21.504186 Pa/V

sinal_volts = X114_c1[:, 1]
LSPL_ref = 114

# --- Parâmetros do calibrador
p_ref = 20e-6                              # pressão de referência (Pa)
p_rms_ref = p_ref * 10 ** (LSPL_ref / 20)  # pressão RMS real em Pa

# --- Cálculo do RMS do sinal
v_rms = rms(sinal_volts)

# --- Fator de calibração
# Fator que converte de Volts para Pascal
fator_calib = p_rms_ref / v_rms

print('Fator de calibração: %.6f Pa/V' % fator_calib)

# --- Aplicação do fator
sinal_calibrado_Pa = sinal_volts * fator_calib
sinal_calibrado_dB = 20 * np.log10(rms(sinal_calibrado_Pa) / p_ref)

# --- Verificação
print('Nível calculado: %.2f dB SPL' % sinal_calibrado_dB)
