% Adaptação Sonda multi spacer - Análise Completa de Coerência
% Gráfico 1 (Cima): 1/3 Oitava (IEC 61260 Classe 1, Zero-Phase) com NFFT = 4096
% Gráfico 2 (Baixo): Banda Estreita Padrão com NFFT = 1024
clear all
close all
clc

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Parâmetros Iniciais Globais
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
sensibilidade1 = 19.8922; 
sensibilidade2 = 21.6250; 
fs    = 2^14;       % sample rate [Hz] = 16384

% --- Parâmetros Welch para Subplot 1 (1/3 Oitava) ---
NFFT_1 = 2^12;      % Resolução fina de 4 Hz para criar a máscara do filtro
w_1 = hanning(NFFT_1);
step_1 = NFFT_1 - floor(NFFT_1 / 2);
df_1 = fs / NFFT_1;
f_1 = (0:NFFT_1/2 - 1)' * df_1;
w_norm_1 = sum(w_1.^2);
fator_escala_1 = 2 / (fs * w_norm_1);

% --- Parâmetros Welch para Subplot 2 (Banda Estreita) ---
NFFT_2 = 2^12;      % Resolução original solicitada
w_2 = hanning(NFFT_2);
step_2 = NFFT_2 - floor(NFFT_2 / 2);
df_2 = fs / NFFT_2;
f_2 = (0:NFFT_2/2 - 1)' * df_2;

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Frequências de 1/3 de Oitava (IEC 61260)
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
f_centre = [20, 25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, ...
            400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000];

% Limites exatos (Base 2) para as frequências
f_min = f_centre / (2^(1/6));
f_max = f_centre * (2^(1/6));

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Configuração dos Dados
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
d_list = [0.00685, 0.01035, 0.04820];
d_labels = {'6.85 mm', '10.35 mm', '48.2 mm'};
cores = {'b', 'r', 'g'};
marcadores = {'o', 's', '^'};

arquivos = {
    {'Ruido_Rosa_CampoReverb_aq2_6mm_ch1.txt', 'Ruido_Rosa_CampoReverb_aq2_6mm_ch2.txt', 'Ruido_Rosa_CampoReverb_aq2_6mm_ch1s.txt', 'Ruido_Rosa_CampoReverb_aq2_6mm_ch2s.txt'},
    {'Ruido_Rosa_CampoReverb_aq2_10mm_ch1.txt', 'Ruido_Rosa_CampoReverb_aq2_10mm_ch2.txt', 'Ruido_Rosa_CampoReverb_aq2_10mm_ch1s.txt', 'Ruido_Rosa_CampoReverb_aq2_10mm_ch2s.txt'},
    {'Ruido_Rosa_CampoReverb_aq2_48mm_ch1.txt', 'Ruido_Rosa_CampoReverb_aq2_48mm_ch2.txt', 'Ruido_Rosa_CampoReverb_aq2_48mm_ch1s.txt', 'Ruido_Rosa_CampoReverb_aq2_48mm_ch2s.txt'}
};

% Abre UMA única janela grande
figure('Name', 'Análise de Coerência - Sonda Multi Spacer', 'Position', [100, 100, 900, 800]);

bandas_validas = []; 

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Processamento e Plotagem
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
for i = 1:length(d_list)
    
    % --- 1. Carregando os dados ---
    A  = load(arquivos{i}{1}); B  = load(arquivos{i}{2});
    As = load(arquivos{i}{3}); Bs = load(arquivos{i}{4});
    
    p1 = A(:,2) * sensibilidade1; p2 = B(:,2) * sensibilidade2;
    p1s = As(:,2) * sensibilidade1; p2s = Bs(:,2) * sensibilidade2;
    
    % =====================================================================
    % ANÁLISE 1: Filtros de 1/3 de Oitava IEC 61260 (NFFT_1 = 4096)
    % =====================================================================
    [G11_1, G22_1, G12_1, n_seg1] = welch_cruzado(p1, p2, NFFT_1, w_1, step_1);
    [G11s_1, G22s_1, G12s_1, n_segs1] = welch_cruzado(p1s, p2s, NFFT_1, w_1, step_1);
    
    G11_1 = (G11_1 / n_seg1) * fator_escala_1; G22_1 = (G22_1 / n_seg1) * fator_escala_1; G12_1 = (G12_1 / n_seg1) * fator_escala_1;
    G11s_1 = (G11s_1 / n_segs1) * fator_escala_1; G22s_1 = (G22s_1 / n_segs1) * fator_escala_1; G12s_1 = (G12s_1 / n_segs1) * fator_escala_1;
    
    G11_corr_1 = (G11_1 + G11s_1) / 2;
    G22_corr_1 = (G22_1 + G22s_1) / 2;
    G12_corr_1 = sqrt(G12_1 .* conj(G12s_1));
    
    coe_oct_temp = [];
    bandas_validas_temp = [];
    
    for band = 1:length(f_centre)
        if f_max(band) >= (fs/2)
            if i == 1; warning('Banda de %.0f Hz ignorada devido ao limite de Nyquist.', f_centre(band)); end
            continue;
        end
        bandas_validas_temp(end+1) = f_centre(band);
        
        Wn = [f_min(band), f_max(band)] / (fs/2);
        [B_filt, A_filt] = butter(3, Wn, 'bandpass');
        [H_filt, ~] = freqz(B_filt, A_filt, f_1, fs);
        Filtro_ZeroPhase = abs(H_filt).^2;
        
        G11_band = sum(G11_corr_1 .* Filtro_ZeroPhase) * df_1;
        G22_band = sum(G22_corr_1 .* Filtro_ZeroPhase) * df_1;
        G12_band = sum(G12_corr_1 .* Filtro_ZeroPhase) * df_1;
        
        if G11_band > 0 && G22_band > 0
            coe_oct_temp(end+1) = abs(G12_band)^2 / (G11_band * G22_band);
        else
            coe_oct_temp(end+1) = 0;
        end
    end
    
    % Plota no Gráfico de Cima
    subplot(2,1,1);
    hold on;
    semilogx(bandas_validas_temp, coe_oct_temp, ['-' marcadores{i} cores{i}], 'LineWidth', 1.5, ...
             'MarkerFaceColor', cores{i}, 'DisplayName', ['d = ' d_labels{i}]);
    bandas_validas = bandas_validas_temp;
    
    % =====================================================================
    % ANÁLISE 2: Banda Estreita Padrão (NFFT_2 = 1024)
    % =====================================================================
    [G11_2, G22_2, G12_2, ~] = welch_cruzado(p1, p2, NFFT_2, w_2, step_2);
    [G11s_2, G22s_2, G12s_2, ~] = welch_cruzado(p1s, p2s, NFFT_2, w_2, step_2);
    
    coe_1 = abs(G12_2).^2  ./ (G11_2  .* G22_2);
    coe_s = abs(G12s_2).^2 ./ (G11s_2 .* G22s_2);
    coe_corr_2 = (coe_1 + coe_s) / 2;
    
    % Plota no Gráfico de Baixo
    subplot(2,1,2);
    hold on;
    plot(f_2, coe_corr_2, cores{i}, 'LineWidth', 1.2, 'DisplayName', ['d = ' d_labels{i}]);

end

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Estética Subplot 1 (1/3 Oitava)
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
subplot(2,1,1);
xlabel('Frequência Central de 1/3 de Oitava [Hz]');
ylabel('Coerência (\gamma^2)');
title('Coerência com Filtros IEC 61260 (Classe 1, Zero-Phase)');
grid on;
xlim([20 bandas_validas(end)]);
ylim([0 1.05]);
set(gca, 'XTick', bandas_validas([1, 4, 7, 10, 13, 16, 19, 22, 25, end])); 
set(gca, 'XTickLabel', string(bandas_validas([1, 4, 7, 10, 13, 16, 19, 22, 25, end])));
yline(0.95, '--k', 'Coerência aceitável (\gamma^2 = 0.95)', 'LabelHorizontalAlignment', 'left');
legend('Location', 'southwest');
hold off;

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Estética Subplot 2 (Banda Estreita)
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
subplot(2,1,2);
xlabel('Frequência [Hz]');
ylabel('Coerência');
title('Comparação de Coerência em Banda Estreita (NFFT = 1024)');
grid on;
xlim([0 8200]);   
ylim([0 1.05]);   
legend('Location', 'southwest');
hold off;