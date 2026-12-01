% --- 0. Configuração dos Arquivos (Mude apenas aqui no futuro) ---
arquivo1 = 'pink_pd.wav';
arquivo2 = 'pink_matlab.wav';
nome_sinal1 = 'Sinal 1 (PD)';
nome_sinal2 = 'Sinal 2 (MATLAB)';

% --- 1. Carregamento e Preparação ---
[amostra_sinal1, fs_sinal1] = audioread(arquivo1);
[amostra_sinal2, fs_sinal2] = audioread(arquivo2);

if fs_sinal1 ~= fs_sinal2
    fprintf('Atenção: Reamostrando %s (%d Hz) para igualar a %s (%d Hz)...\n', ...
            nome_sinal2, fs_sinal2, nome_sinal1, fs_sinal1);
    
    % Reamostra o Sinal 2 para ter a mesma taxa do Sinal 1
    amostra_sinal2 = resample(amostra_sinal2, fs_sinal1, fs_sinal2);
    
    % Atualiza a taxa de amostragem do Sinal 2 para a nova taxa
    fs_sinal2 = fs_sinal1; 
end
fs = fs_sinal1;

% Garante mono
if size(amostra_sinal1, 2) > 1, amostra_sinal1 = amostra_sinal1(:, 1); end
if size(amostra_sinal2, 2) > 1, amostra_sinal2 = amostra_sinal2(:, 1); end

% Trunca para o mesmo comprimento
num_amostras = min(length(amostra_sinal1), length(amostra_sinal2));
amostra_sinal1 = amostra_sinal1(1:num_amostras);
amostra_sinal2 = amostra_sinal2(1:num_amostras);

% --- 1.5 "Blindagem": Remoção do Nível DC e Normalização RMS ---
% Subtrai a média global do sinal para forçar o nível DC (0 Hz) a ser zero.
amostra_sinal1 = amostra_sinal1 - mean(amostra_sinal1);
amostra_sinal2 = amostra_sinal2 - mean(amostra_sinal2);

% NORMALIZAÇÃO RMS: Iguala a "energia" (volume) dos dois sinais.
% Isso garante que a diferença de magnitude foque apenas no "EQ" do ruído, 
% e não em qual arquivo foi gravado com volume mais alto.
amostra_sinal1 = amostra_sinal1 / rms(amostra_sinal1);
amostra_sinal2 = amostra_sinal2 / rms(amostra_sinal2);

% --- 2. Parâmetros de Análise ---
NFFT = 2^13;                        
overlap = 0.5;                      
noverlap = round(NFFT * overlap);
janela = hann(NFFT);                     

% --- 3. FFT Pura (Espectro de Magnitude) ---
fft_sinal1 = fft(amostra_sinal1);
fft_sinal2 = fft(amostra_sinal2);

mag_pura_sinal1 = abs(fft_sinal1 / num_amostras); 
mag_pura_sinal1 = mag_pura_sinal1(1:floor(num_amostras/2)+1); 
mag_pura_sinal1(2:end-1) = 2 * mag_pura_sinal1(2:end-1);

mag_pura_sinal2 = abs(fft_sinal2 / num_amostras); 
mag_pura_sinal2 = mag_pura_sinal2(1:floor(num_amostras/2)+1); 
mag_pura_sinal2(2:end-1) = 2 * mag_pura_sinal2(2:end-1);

eixo_freq_fft = fs * (0:floor(num_amostras/2)) / num_amostras;

figure(1);
plot(eixo_freq_fft, 20*log10(mag_pura_sinal1 + eps), 'b-', 'DisplayName', nome_sinal1);
hold on;
plot(eixo_freq_fft, 20*log10(mag_pura_sinal2 + eps), 'r-', 'DisplayName', nome_sinal2);
hold off;
title('1. Espectro FFT Puro (Magnitude Crua)');
xlabel('Frequência (Hz)'); ylabel('Magnitude (dBFS)');
legend('show'); xlim([0 8200]); ylim([-100 0]); grid on;

% --- 4. Método de Welch (Densidade Espectral de Potência - PSD) ---
[psd_sinal1, eixo_freq_welch] = pwelch(amostra_sinal1, janela, noverlap, NFFT, fs);
[psd_sinal2, ~]               = pwelch(amostra_sinal2, janela, noverlap, NFFT, fs);

figure(2);
plot(eixo_freq_welch, 10*log10(psd_sinal1 + eps), 'b-', 'LineWidth', 1.2, 'DisplayName', nome_sinal1);
hold on;
plot(eixo_freq_welch, 10*log10(psd_sinal2 + eps), 'r-', 'LineWidth', 1.2, 'DisplayName', nome_sinal2);
hold off;
title(sprintf('2. Densidade Espectral de Potência (Welch, NFFT=%d)', NFFT));
xlabel('Frequência (Hz)'); ylabel('PSD (dB/Hz)');
legend('show'); xlim([0 8200]); grid on;

% --- 5. Análise de Magnitude (Diferença Relativa) ---
% Subtrai a magnitude de um sinal pela do outro em decibéis.
% - Se o valor for Positivo (> 0): O Sinal 1 é mais forte naquela frequência.
% - Se o valor for Negativo (< 0): O Sinal 2 é mais forte naquela frequência.
diferenca_magnitude = 10*log10(psd_sinal1 + eps) - 10*log10(psd_sinal2 + eps);

figure(3);
% Plota a diferença real sem nenhum tipo de alteração ou suavização
plot(eixo_freq_welch, diferenca_magnitude, 'b-', 'LineWidth', 1, 'DisplayName', 'Diferença (Sinal 1 - Sinal 2)');
hold on;

% Plota a linha de referência no 0 dB (onde ambos são exatamente iguais)
yline(0, 'k--', 'LineWidth', 1.5, 'DisplayName', 'Referência (0 dB = Iguais)');
hold off;

title(sprintf('3. Diferença de Magnitude (%s vs %s)', nome_sinal1, nome_sinal2));
xlabel('Frequência (Hz)'); 
ylabel('Diferença (dB)');
legend('show'); 
xlim([0 8200]); 
ylim([-20 10]); % Um limite de 15 dB para cima e para baixo costuma ser ideal para áudio
grid on;

% --- 6. Análise de Coerência (Usando a Fórmula Explícita) ---
% Para aplicar a fórmula C = |G12|^2 / (G11 * G22), precisamos dos espectros
% calculados exatamente com os mesmos parâmetros de Welch.
% G11 e G22 (Auto-espectros) são idênticos aos Pxx calculados no Passo 4.
auto_espectro_sinal1 = psd_sinal1;
auto_espectro_sinal2 = psd_sinal2;

% G12 (Espectro Cruzado / Cross-Power Spectral Density) 
% Usamos 'cpsd' que aplica o método de Welch cruzado sob o capô
[espectro_cruzado, eixo_freq_coh] = cpsd(amostra_sinal1, amostra_sinal2, janela, noverlap, NFFT, fs);

% Aplicação exata da fórmula matemática da Coerência Magnitude-Quadrada
coerencia_manual = (abs(espectro_cruzado).^2) ./ (auto_espectro_sinal1 .* auto_espectro_sinal2);

figure(4);
plot(eixo_freq_coh, coerencia_manual, 'g-', 'LineWidth', 1.2);
title('4. Coerência Magnitude-Quadrada (Física espera ~0 aqui)');
xlabel('Frequência (Hz)'); ylabel('Coerência (0 a 1)');
xlim([0 8200]); ylim([0 1.1]); grid on;