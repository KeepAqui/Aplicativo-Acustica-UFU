% SCRIPT: analise_thd_calibrador.m
% Objetivo: Quantificar a Distorção Harmônica Total (THD) do hardware 
% sob excitação de 114 dB a 1000 Hz, sem swapping.

clear all
close all
clc

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% 1. Parâmetros de Aquisição e Sensibilidade
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
sensibilidade1 = 20.92838; % V/Pa
sensibilidade2 = 21.57817; % V/Pa
fs = 2^14;                 % Taxa de amostragem
NFFT_C = 2^14;             % Tamanho da janela da FFT

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% 2. Carregamento e Escalonamento dos Sinais
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
A = load('XX114_sem_bocal_c1.txt');
B = load('XX114_sem_bocal_c2.txt');

% Conversão direta de Volts para Pascal
p1 = A(:,2) * sensibilidade1;
p2 = B(:,2) * sensibilidade2;

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% 3. Estimativa Espectral (Método de Welch)
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
w_C = hanning(NFFT_C);            
w_norm = sum(w_C.^2);             
noverlap = floor(NFFT_C / 2);     
step = NFFT_C - noverlap;

% Chama a função de Welch (embutida no final do script)
[G11_bruto, G22_bruto, ~, n_seg] = welch_cruzado(p1, p2, NFFT_C, w_C, step);

% Fator de escala para Densidade Espectral de Potência (Pa²/Hz)
fator_escala = 2 / (fs * w_norm);
G11 = (G11_bruto / n_seg) * fator_escala;
G22 = (G22_bruto / n_seg) * fator_escala;

% Vetor de frequências
df = fs / NFFT_C;
f = (0:NFFT_C/2 - 1)' * df;

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% 4. Análise de Distorção Harmônica Total (THD)
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
f_fund = 1000; % Frequência fundamental do calibrador [Hz]
num_harmonics = 5; % Avaliar até o 5º harmônico

% Encontrar o índice da frequência fundamental
[~, idx_fund] = min(abs(f - f_fund));

% Energia (potência) na frequência fundamental
energia_fund_ch1 = G11(idx_fund) * df;
energia_fund_ch2 = G22(idx_fund) * df;

% Inicializar somatório da energia das harmônicas
soma_energia_harm_ch1 = 0;
soma_energia_harm_ch2 = 0;

% Somar a energia dos múltiplos inteiros da fundamental
for k = 2:num_harmonics
    f_harm = k * f_fund;
    [~, idx_harm] = min(abs(f - f_harm)); 
    
    if f_harm <= f(end) 
        soma_energia_harm_ch1 = soma_energia_harm_ch1 + (G11(idx_harm) * df);
        soma_energia_harm_ch2 = soma_energia_harm_ch2 + (G22(idx_harm) * df);
    end
end

% Cálculo do THD em porcentagem (Razão RMS)
THD_ch1 = (sqrt(soma_energia_harm_ch1) / sqrt(energia_fund_ch1)) * 100;
THD_ch2 = (sqrt(soma_energia_harm_ch2) / sqrt(energia_fund_ch2)) * 100;

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% 5. Resultados e Gráficos de Validação
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
disp('====================================================');
disp('   Análise de THD no Calibrador (114 dB @ 1000 Hz)  ');
disp('====================================================');
disp(['THD Canal 1: ', num2str(THD_ch1, '%.3f'), ' %']);
disp(['THD Canal 2: ', num2str(THD_ch2, '%.3f'), ' %']);
disp('====================================================');

% Plot de verificação visual
figure(1)
subplot(2,1,1)
plot(f, 10*log10(G11 / (20e-6)^2))
xlim([0 6500])
xlabel('Frequência [Hz]'); ylabel('Amplitude [dB]')
title(sprintf('Espectro Canal 1 - THD = %.2f%%', THD_ch1))
grid on

subplot(2,1,2)
plot(f, 10*log10(G22 / (20e-6)^2))
xlim([0 6500])
xlabel('Frequência [Hz]'); ylabel('Amplitude [dB]')
title(sprintf('Espectro Canal 2 - THD = %.2f%%', THD_ch2))
grid on

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Função Auxiliar
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
function [G11, G22, G12, n_seg] = welch_cruzado(p1, p2, NFFT, w, step)
    G11 = zeros(NFFT/2, 1); 
    G22 = zeros(NFFT/2, 1); 
    G12 = zeros(NFFT/2, 1);
    n_seg = 0; 
    
    for k = 1:step:(length(p1)-NFFT+1)
        idx = k:(k+NFFT-1);
        x1 = (p1(idx) - mean(p1(idx))) .* w; 
        x2 = (p2(idx) - mean(p2(idx))) .* w; 
        
        X1 = fft(x1, NFFT); X1 = X1(1:NFFT/2);
        X2 = fft(x2, NFFT); X2 = X2(1:NFFT/2);
        
        G11 = G11 + X1.*conj(X1);
        G22 = G22 + X2.*conj(X2);
        G12 = G12 + X1.*conj(X2);
        n_seg = n_seg + 1;
    end
end