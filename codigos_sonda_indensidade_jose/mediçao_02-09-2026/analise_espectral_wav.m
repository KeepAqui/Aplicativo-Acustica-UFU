% Carrega os áudios gerados pelo Pure Data
[y1, Fs1] = audioread('testerosa.wav');
[y2, Fs2] = audioread('testebranco.wav');

% Valida se as taxas de amostragem coincidem
if Fs1 ~= Fs2
    error('As taxas de amostragem de y1 e y2 são diferentes (%d Hz vs %d Hz).', Fs1, Fs2);
end
Fs = Fs1; % Define Fs global para o restante do script

% --- 2. Parâmetros do Método de Welch ---
NFFT = 2^16;                        % Tamanho do bloco FFT
overlap = 0.5;                      % 50% de sobreposição
step = round(NFFT * (1 - overlap)); % Passo de avanço
w = hann(NFFT);                     % Janela de Hanning

% Garante o uso de apenas um canal caso o arquivo seja estéreo
if size(y1, 2) > 1, y1 = y1(:, 1); end
if size(y2, 2) > 1, y2 = y2(:, 1); end

% Trunca ambos para o mesmo comprimento para facilitar a comparação direta
L = min(length(y1), length(y2));
y1 = y1(1:L);
y2 = y2(1:L);

% Executa a Transformada Rápida de Fourier
Y1 = fft(y1);
Y2 = fft(y2);

% Magnitude unilateral (Single-Sided Spectrum)
P21 = abs(Y1 / L);
P22 = abs(Y2 / L);
P11 = P21(1:floor(L/2)+1);
P11(2:end-1) = 2 * P11(2:end-1);
P12 = P22(1:floor(L/2)+1);
P12(2:end-1) = 2 * P12(2:end-1);

% Eixo de frequências
f = Fs * (0:floor(L/2)) / L;

% Plotagem FFT Pura
figure(1);
plot(f, 20*log10(P11 + eps), 'b-', 'DisplayName', 'Ruído Rosa');
hold on;
plot(f, 20*log10(P12 + eps), 'r-', 'DisplayName', 'Ruído Branco');
hold off;
title('Espectro de Frequência - Ruído Rosa vs Ruído Branco');
xlabel('Frequência (Hz)');
ylabel('Magnitude (dBFS)');
legend('show');
xlim([0 6000]); 
ylim([-100 0]);
grid on;

% --- 3. Execução do Welch Cruzado ---
[G11, G22, G12, n_seg] = welch_cruzado(y1, y2, NFFT, w, step);

% Normalização pela quantidade de segmentos e energia da janela
S11 = G11 / (n_seg * Fs * sum(w.^2)); % Correção para Densidade Espectral de Potência (PSD)
S22 = G22 / (n_seg * Fs * sum(w.^2));

% Correção de potência para espectro unilateral (single-sided)
S11(2:end) = 2 * S11(2:end);
S22(2:end) = 2 * S22(2:end);

% Eixo de frequências correspondente a NFFT/2 pontos
f_welch = (0:(length(S11) - 1)) * (Fs / NFFT);

% --- 4. Plotagem do Espectro Suavizado (Welch) ---
figure(2);
plot(f_welch, 10*log10(S11 + eps), 'm-', 'LineWidth', 1.2, 'DisplayName', 'Pink Noise');
hold on;
plot(f_welch, 10*log10(S22 + eps), 'w-', 'LineWidth', 1.2, 'DisplayName', 'White Noise');
hold off;
title(sprintf('Spectral Power Density (Welch, NFFT = %d, Overlap = %.0f%%)', NFFT, overlap*100));
xlabel('Frequency (Hz)');
ylabel('PSD (dBFS/Hz)');
legend('show');
xlim([0 6000]);
grid on;