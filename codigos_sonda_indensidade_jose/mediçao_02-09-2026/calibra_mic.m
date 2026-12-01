
clear all;

%  Função para Calibração de Microfones
%  Desenvolvido em 20/08/2025

%% --- Dados de entrada
load XX114_sem_bocal_c2.txt;  % 02/09 | c1 = 19.954921 Pa/V  | c2 = 21.639887 Pa/V

sinal_volts =  XX114_sem_bocal_c2(:, 2);
LSPL_ref = 114;

%% --- Parâmetros do calibrador
p_ref = 20e-6;              % pressão de referência (Pa)
p_rms_ref = p_ref * 10^(LSPL_ref/20); % pressão RMS real em Pa

%% --- Cálculo do RMS do sinal
v_rms = rms(sinal_volts);

%% --- Fator de calibração
% Fator que converte de Volts para Pascal
fator_calib = p_rms_ref / v_rms;

fprintf('Fator de calibração: %.6f Pa/V\n', fator_calib);

%% --- Aplicação do fator
sinal_calibrado_Pa = sinal_volts * fator_calib;
sinal_calibrado_dB = 20*log10(rms(sinal_calibrado_Pa)/p_ref);

%% --- Verificação
fprintf('Nível calculado: %.2f dB SPL\n',sinal_calibrado_dB);

