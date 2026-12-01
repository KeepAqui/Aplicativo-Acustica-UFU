% COMPARATIVE_ANALYSIS_FIELDS_EXPLICIT  03/09
clear all; close all; clc;

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Acquisition and Experiment Parameters
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
sensibilidade1 = 19.9549; 
sensibilidade2 = 21.6398;
d      = 0.01;      % mic spacing [m]
fs     = 2^14;      % acquisition sample rate [Hz]
rho    = 1.225;     % air density [kg/m³]
c      = 343;       % speed of sound [m/s]
I0     = 1e-12;     % reference intensity [W/m²]
P0     = 20e-6;     % reference pressure [Pa]
NFFT_C = 2^10;      % FFT window size

% Welch Windowing and Normalization
w_C = hanning(NFFT_C);
w_norm = sum(w_C.^2);
noverlap = floor(NFFT_C / 2);
step = NFFT_C - noverlap;

% Factor 2 recovers the energy of the discarded negative half of the FFT.
fator_escala = 2 / (fs * w_norm);

% Frequency vector
df = fs/NFFT_C;
f = (0:NFFT_C/2 - 1)' * df;
f_use = f;
f_use(1) = eps; % Prevent division by zero for intensity
f_corte = 15;   % Hz (High-pass filter for mechanical noise)

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% 1. SOUND PRESSURE - REFERENCE MICROPHONE (Channel 1 Only)
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Loading
Ref_L = load('Ruido_Rosa_CampoLivre_aq2Pressao_c1.txt');
Ref_R = load('Ruido_Rosa_CampoReverberante_aq2Pressao_c1.txt');

% Volts to Pa conversion
p_ref_L = Ref_L(:,2) * sensibilidade1;
p_ref_R = Ref_R(:,2) * sensibilidade1;

% Welch - Free Field (Outdoor)
[G_ref_L_raw, ~, ~, n_seg_ref_L] = welch_cruzado(p_ref_L, p_ref_L, NFFT_C, w_C, step);
G_ref_L = (G_ref_L_raw / n_seg_ref_L) * fator_escala;

% Welch - Reverberant Field (Indoor)
[G_ref_R_raw, ~, ~, n_seg_ref_R] = welch_cruzado(p_ref_R, p_ref_R, NFFT_C, w_C, step);
G_ref_R = (G_ref_R_raw / n_seg_ref_R) * fator_escala;

figure(1)
plot(f, 10*log10(G_ref_L / (P0^2)), 'b', 'LineWidth', 1.2); hold on;
plot(f, 10*log10(G_ref_R / (P0^2)), 'r', 'LineWidth', 1.2);
xlabel('Frequency [Hz]','FontSize', 13); ylabel('Sound Pressure Level [dB]','FontSize', 13);
title(sprintf('Sound Pressure (Reference Mic) - Outdoor vs Indoor (NFFT = %d)', NFFT_C));
legend('Free Field (Outdoor)', 'Reverberant Field (Indoor)', 'FontSize', 13);
xlim([0 8100]); grid on;

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% 2. SOUND PRESSURE - PROBE (With Explicit Swapping)
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% ==================== FREE FIELD (OUTDOOR) ====================
CL_c1  = load('Ruido_Rosa_CampoLivre_aq1_spacB_c1.txt');
CL_c2  = load('Ruido_Rosa_CampoLivre_aq1_spacB_c2.txt');
CL_c1s = load('Ruido_Rosa_CampoLivre_aq1_spacB_c1s.txt');
CL_c2s = load('Ruido_Rosa_CampoLivre_aq1_spacB_c2s.txt');

p1_CL = CL_c1(:,2) * sensibilidade1;
p2_CL = CL_c2(:,2) * sensibilidade2;
p1s_CL = CL_c1s(:,2) * sensibilidade1;
p2s_CL = CL_c2s(:,2) * sensibilidade2;

% Welch Measure 1 (Normal)
[G11_CL, G22_CL, G12_CL, n1_CL] = welch_cruzado(p1_CL, p2_CL, NFFT_C, w_C, step);
G11_CL = (G11_CL / n1_CL) * fator_escala;
G22_CL = (G22_CL / n1_CL) * fator_escala;
G12_CL = (G12_CL / n1_CL) * fator_escala;

% Welch Measure 2 (Swap)
[G11s_CL, G22s_CL, G12s_CL, n2_CL] = welch_cruzado(p1s_CL, p2s_CL, NFFT_C, w_C, step);
G11s_CL = (G11s_CL / n2_CL) * fator_escala;
G22s_CL = (G22s_CL / n2_CL) * fator_escala;
G12s_CL = (G12s_CL / n2_CL) * fator_escala;

% Swapping Correction (Density average)
G11_corr_CL = (G11_CL + G11s_CL) / 2;
G22_corr_CL = (G22_CL + G22s_CL) / 2;
% Aplicação do método exato de Chung (Média Geométrica com Conjugado)
G12_corr_CL = sqrt(G12_CL .* conj(G12s_CL));

% Probe average pressure in Free Field
G_sonda_CL = (G11_corr_CL + G22_corr_CL) / 2;

% ==================== REVERBERANT FIELD (INDOOR) ====================
CR_c1  = load('Ruido_Rosa_CampoReverberante_aq1_spacB_c1.txt');
CR_c2  = load('Ruido_Rosa_CampoReverberante_aq1_spacB_c2.txt');
CR_c1s = load('Ruido_Rosa_CampoReverberante_aq1_spacB_c1s.txt');
CR_c2s = load('Ruido_Rosa_CampoReverberante_aq1_spacB_c2s.txt');

p1_CR = CR_c1(:,2) * sensibilidade1;
p2_CR = CR_c2(:,2) * sensibilidade2;
p1s_CR = CR_c1s(:,2) * sensibilidade1;
p2s_CR = CR_c2s(:,2) * sensibilidade2;

% Welch Measure 1 (Normal)
[G11_CR, G22_CR, G12_CR, n1_CR] = welch_cruzado(p1_CR, p2_CR, NFFT_C, w_C, step);
G11_CR = (G11_CR / n1_CR) * fator_escala;
G22_CR = (G22_CR / n1_CR) * fator_escala;
G12_CR = (G12_CR / n1_CR) * fator_escala;

% Welch Measure 2 (Swap)
[G11s_CR, G22s_CR, G12s_CR, n2_CR] = welch_cruzado(p1s_CR, p2s_CR, NFFT_C, w_C, step);
G11s_CR = (G11s_CR / n2_CR) * fator_escala;
G22s_CR = (G22s_CR / n2_CR) * fator_escala;
G12s_CR = (G12s_CR / n2_CR) * fator_escala;

% Swapping Correction (Density average)
G11_corr_CR = (G11_CR + G11s_CR) / 2;
G22_corr_CR = (G22_CR + G22s_CR) / 2;
% Aplicação do método exato de Chung (Média Geométrica com Conjugado)
G12_corr_CR = sqrt(G12_CR .* conj(G12s_CR));

% Probe average pressure in Reverberant Field
G_sonda_CR = (G11_corr_CR + G22_corr_CR) / 2;

figure(2)
plot(f, 10*log10(G_sonda_CL / (P0^2)), 'b', 'LineWidth', 1.2); hold on;
plot(f, 10*log10(G_sonda_CR / (P0^2)), 'r', 'LineWidth', 1.2);
xlabel('Frequency [Hz]'); ylabel('Sound Pressure Level [dB]', 'FontSize', 12);
title(sprintf('Sound Pressure (P-P Proobe) - Outdoor vs Indoor (NFFT = %d)', NFFT_C));
legend('Free Field (Outdoor)', 'Reverberant Field (Indoor)', 'FontSize', 12);
xlim([0 8100]); grid on;

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% 3. SOUND INTENSITY PER BIN (Fahy's Method)
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Free Field
I_CL = (1 ./ (rho * d * 2 * pi .* f_use)) .* imag(G12_corr_CL);
I_CL(f < f_corte) = I0; % Truncation
I_bin_CL = I_CL * df; 

% Reverberant Field
I_CR = (1 ./ (rho * d * 2 * pi .* f_use)) .* imag(G12_corr_CR);
I_CR(f < f_corte) = I0; % Truncation
I_bin_CR = I_CR * df; 

figure(3)
plot(f, 10*log10(abs(I_bin_CL ./ I0)), 'b', 'LineWidth', 1.2); hold on;
plot(f, 10*log10(abs(I_bin_CR ./ I0)), 'r', 'LineWidth', 1.2);
xlabel('Frequency [Hz]', 'FontSize', 13); 
ylabel('Intensity Level [dB]', 'FontSize', 13);
title(sprintf('Sound Intensity per Bin (Fahy) - Outdoor vs Indoor (NFFT = %d)', NFFT_C));
legend('Free Field (Outdoor)', 'Reverberant Field (Indoor)', 'FontSize', 12);
xlim([0 8000]); 
grid on;

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% 4. COHERENCE AND PHASE CALCULATION
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% ==================== FREE FIELD (OUTDOOR) ====================
coe_1_CL = abs(G12_CL).^2 ./ (G11_CL .* G22_CL);
coe_s_CL = abs(G12s_CL).^2 ./ (G11s_CL .* G22s_CL);
coe_corr_CL = (coe_1_CL + coe_s_CL) / 2;
fase_g12_corr_CL = angle(G12_corr_CL) * 180 / pi;

% ==================== REVERBERANT FIELD (INDOOR) ====================
coe_1_CR = abs(G12_CR).^2 ./ (G11_CR .* G22_CR);
coe_s_CR = abs(G12s_CR).^2 ./ (G11s_CR .* G22s_CR);
coe_corr_CR = (coe_1_CR + coe_s_CR) / 2;
fase_g12_corr_CR = angle(G12_corr_CR) * 180 / pi;

figure(4)
subplot(2,1,1)
plot(f, coe_corr_CL, 'g', 'LineWidth', 1.2); hold on;
plot(f, coe_corr_CR, 'm', 'LineWidth', 1.2);
xlabel('Frequency [Hz]'); ylabel('Coherence');
title(sprintf('Probe Coherence - Outdoor vs Indoor (NFFT = %d)', NFFT_C));
legend('Free Field (Outdoor)', 'Reverberant Field (Indoor)', 'Location', 'southwest');
xlim([0 8100]); ylim([0 1.05]); grid on;

subplot(2,1,2)
plot(f, fase_g12_corr_CL, 'g', 'LineWidth', 1.2); hold on;
plot(f, fase_g12_corr_CR, 'm', 'LineWidth', 1.2);
xlabel('Frequency [Hz]','FontSize', 13); ylabel('Phase [Degrees]','FontSize', 13);
title(sprintf('Cross-Spectral Density Phase - Outdoor vs Indoor (NFFT = %d)', NFFT_C),'FontSize', 13);
legend('Free Field (Outdoor)', 'Reverberant Field (Indoor)', 'FontSize', 12);
xlim([0 8100]); grid on;

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% HELPER FUNCTIONS
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
function [G11,G22,G12,n_seg] = welch_cruzado(p1,p2,NFFT,w,step)
    % pre-allocation
    G11 = zeros(NFFT/2,1); G22 = zeros(NFFT/2,1); G12 = zeros(NFFT/2,1);
    n_seg = 0; % segment counter
    for k = 1:step:(length(p1)-NFFT+1)
        % Current segment indices
        idx = k:(k+NFFT-1);
        % Current signal windowing (removes DC per window)
        x1 = (p1(idx)-mean(p1(idx))) .* w; 
        x2 = (p2(idx)-mean(p2(idx))) .* w; 
        % FFT
        X1 = fft(x1,NFFT); X1 = X1(1:NFFT/2);
        X2 = fft(x2,NFFT); X2 = X2(1:NFFT/2);
        % Power and cross spectra
        G11 = G11 + X1.*conj(X1);
        G22 = G22 + X2.*conj(X2);
        G12 = G12 + X1.*conj(X2);
        n_seg = n_seg + 1;
    end
end

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% 5. TIME-DOMAIN BANDPASS FILTERING (1/3 OCTAVE EXAMPLE)
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
fc_ex = 1000; % Example center frequency
np_filt = 3;  % Filter order

disp(sprintf('Applying time-domain 1/3 octave filter for fc = %d Hz...', fc_ex));

% Filter Reference Mics
p_ref_L_filt = filtro_ter(p_ref_L, np_filt, fc_ex, fs);
p_ref_R_filt = filtro_ter(p_ref_R, np_filt, fc_ex, fs);

% Filter Free Field Probe Mics
p1_CL_filt = filtro_ter(p1_CL, np_filt, fc_ex, fs);
p2_CL_filt = filtro_ter(p2_CL, np_filt, fc_ex, fs);
p1s_CL_filt = filtro_ter(p1s_CL, np_filt, fc_ex, fs);
p2s_CL_filt = filtro_ter(p2s_CL, np_filt, fc_ex, fs);

% Filter Reverberant Field Probe Mics
p1_CR_filt = filtro_ter(p1_CR, np_filt, fc_ex, fs);
p2_CR_filt = filtro_ter(p2_CR, np_filt, fc_ex, fs);
p1s_CR_filt = filtro_ter(p1s_CR, np_filt, fc_ex, fs);
p2s_CR_filt = filtro_ter(p2s_CR, np_filt, fc_ex, fs);

% --- Welch on Filtered Reference Mics ---
[G_ref_L_f, ~, ~, n_L_f] = welch_cruzado(p_ref_L_filt, p_ref_L_filt, NFFT_C, w_C, step);
[G_ref_R_f, ~, ~, n_R_f] = welch_cruzado(p_ref_R_filt, p_ref_R_filt, NFFT_C, w_C, step);
G_ref_L_f = (G_ref_L_f / n_L_f) * fator_escala;
G_ref_R_f = (G_ref_R_f / n_R_f) * fator_escala;

% --- Welch & Swap on Filtered Free Field Probe ---
[G11_CL_f, G22_CL_f, G12_CL_f, n1] = welch_cruzado(p1_CL_filt, p2_CL_filt, NFFT_C, w_C, step);
[G11s_CL_f, G22s_CL_f, G12s_CL_f, n2] = welch_cruzado(p1s_CL_filt, p2s_CL_filt, NFFT_C, w_C, step);
G11_corr_CL_f = (((G11_CL_f/n1) + (G11s_CL_f/n2))/2) * fator_escala;
G22_corr_CL_f = (((G22_CL_f/n1) + (G22s_CL_f/n2))/2) * fator_escala;
G12_corr_CL_f = (((G12_CL_f/n1) + (G12s_CL_f/n2))/2) * fator_escala;
G_sonda_CL_f = (G11_corr_CL_f + G22_corr_CL_f) / 2;

% --- Welch & Swap on Filtered Reverberant Field Probe ---
[G11_CR_f, G22_CR_f, G12_CR_f, n1] = welch_cruzado(p1_CR_filt, p2_CR_filt, NFFT_C, w_C, step);
[G11s_CR_f, G22s_CR_f, G12s_CR_f, n2] = welch_cruzado(p1s_CR_filt, p2s_CR_filt, NFFT_C, w_C, step);
G11_corr_CR_f = (((G11_CR_f/n1) + (G11s_CR_f/n2))/2) * fator_escala;
G22_corr_CR_f = (((G22_CR_f/n1) + (G22s_CR_f/n2))/2) * fator_escala;
G12_corr_CR_f = (((G12_CR_f/n1) + (G12s_CR_f/n2))/2) * fator_escala;
G_sonda_CR_f = (G11_corr_CR_f + G22_corr_CR_f) / 2;

% --- Fahy Intensity on Filtered Signals ---
I_CL_f = (1 ./ (rho * d * 2 * pi .* f_use)) .* imag(G12_corr_CL_f); I_CL_f(f < f_corte) = I0;
I_CR_f = (1 ./ (rho * d * 2 * pi .* f_use)) .* imag(G12_corr_CR_f); I_CR_f(f < f_corte) = I0;

% --- Coherence & Phase on Filtered Signals ---
coe_CL_f = (abs(G12_CL_f).^2 ./ (G11_CL_f .* G22_CL_f) + abs(G12s_CL_f).^2 ./ (G11s_CL_f .* G22s_CL_f)) / 2;
coe_CR_f = (abs(G12_CR_f).^2 ./ (G11_CR_f .* G22_CR_f) + abs(G12s_CR_f).^2 ./ (G11s_CR_f .* G22s_CR_f)) / 2;
fase_CL_f = angle(G12_corr_CL_f) * 180 / pi;
fase_CR_f = angle(G12_corr_CR_f) * 180 / pi;

% ==================== PLOTTING FILTERED RESULTS ====================
figure(5)
plot(f, 10*log10(G_ref_L_f / (P0^2)), 'b', 'LineWidth', 1.2); hold on;
plot(f, 10*log10(G_ref_R_f / (P0^2)), 'r', 'LineWidth', 1.2);
xlabel('Frequency [Hz]'); ylabel('Sound Pressure Level [dB]','FontSize', 13);
title(sprintf('FILTERED: Sound Pressure (Ref Mic) - Outdoor vs Indoor (fc = %d Hz)', fc_ex),'FontSize', 13);
legend('Free Field (Outdoor)', 'Reverberant Field (Indoor)', 'FontSize', 12); xlim([0 8000]); grid on;

figure(6)
plot(f, 10*log10(G_sonda_CL_f / (P0^2)), 'b', 'LineWidth', 1.2); hold on;
plot(f, 10*log10(G_sonda_CR_f / (P0^2)), 'r', 'LineWidth', 1.2);
xlabel('Frequency [Hz]','FontSize', 13); ylabel('Sound Pressure Level [dB]','FontSize', 13);
title(sprintf('FILTERED: Sound Pressure (Corrected Probe) - Outdoor vs Indoor (fc = %d Hz)', fc_ex),'FontSize', 13);
legend('Free Field (Average)', 'Reverberant Field (Average)', 'FontSize', 12); xlim([0 8000]); grid on;

figure(7)
plot(f, 10*log10(abs(I_CL_f * df ./ I0)), 'b', 'LineWidth', 1.2); hold on;
plot(f, 10*log10(abs(I_CR_f * df ./ I0)), 'r', 'LineWidth', 1.2);
xlabel('Frequency [Hz]', 'FontSize', 13); ylabel('Intensity Level [dB]', 'FontSize', 13);
title(sprintf('FILTERED: Sound Intensity per Bin (Fahy) - Outdoor vs Indoor (fc = %d Hz)', fc_ex),'FontSize', 13);
legend('Free Field (Outdoor)', 'Reverberant Field (Indoor)', 'FontSize', 12); xlim([0 8000]); grid on;

figure(8)
subplot(2,1,1)
plot(f, coe_CL_f, 'g', 'LineWidth', 1.2); hold on; plot(f, coe_CR_f, 'm', 'LineWidth', 1.2);
xlabel('Frequency [Hz]','FontSize', 12); ylabel('Coherence','FontSize', 12);
title(sprintf('FILTERED: Probe Coherence - Outdoor vs Indoor (fc = %d Hz)', fc_ex,'FontSize', 12));
legend('Free Field (Outdoor)', 'Reverberant Field (Indoor)', 'Location', 'southwest', 'FontSize', 11); xlim([0 8000]); ylim([0 1.05]); grid on;
subplot(2,1,2)
plot(f, fase_CL_f, 'g', 'LineWidth', 1.2); hold on; plot(f, fase_CR_f, 'm', 'LineWidth', 1.2);
xlabel('Frequency [Hz]'); ylabel('Phase [Degrees]','FontSize', 12);
title(sprintf('FILTERED: Cross-Spectral Phase - Outdoor vs Indoor (fc = %d Hz)', fc_ex,'FontSize', 12));
legend('Free Field (Outdoor)', 'Reverberant Field (Indoor)', 'FontSize', 12); xlim([0 8000]); grid on;

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% HELPER FUNCTIONS
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
function [pf]=filtro_ter(sc,np,f_c,fs)
    ftype = 'bandpass';
    [B, A] = butter(np, f_c*[.77 1.23].*2./fs, ftype);
    pf = filter(B,A,sc);
end


% ============================================================
% MÉDIAS E DIFERENÇAS ENTRE CAMPO LIVRE E CAMPO REVERBERANTE
% ============================================================

% ----------------------------
% 1. MICROFONE DE REFERÊNCIA
% ----------------------------
L_ref_L = 10*log10(G_ref_L / P0^2);
L_ref_R = 10*log10(G_ref_R / P0^2);

media_ref_CL = mean(L_ref_L);
media_ref_CR = mean(L_ref_R);

Delta_ref = media_ref_CL - media_ref_CR;


% ----------------------------
% 2. SONDA
% ----------------------------
L_sonda_CL = 10*log10(G_sonda_CL / P0^2);
L_sonda_CR = 10*log10(G_sonda_CR / P0^2);

media_sonda_CL = mean(L_sonda_CL);
media_sonda_CR = mean(L_sonda_CR);

Delta_sonda = media_sonda_CL - media_sonda_CR;


% ----------------------------
% 3. INTENSIDADE
% ----------------------------
L_inten_CL = 10*log10(abs(I_bin_CL ./ I0));
L_inten_CR = 10*log10(abs(I_bin_CR ./ I0));

media_inten_CL = mean(L_inten_CL);
media_inten_CR = mean(L_inten_CR);

Delta_intensidade = media_inten_CL - media_inten_CR;


% ============================================================
% RESULTADOS
% ============================================================

fprintf('\n============================================\n');
fprintf(' MÉDIAS E DIFERENÇAS CL - CR\n');
fprintf('============================================\n');

fprintf('\n--- MICROFONE DE REFERÊNCIA ---\n');
fprintf('Média Campo Livre (CL)       : %.2f dB\n', media_ref_CL);
fprintf('Média Campo Reverberante (CR): %.2f dB\n', media_ref_CR);
fprintf('Diferença CL - CR             : %.2f dB\n', Delta_ref);

fprintf('\n--- SONDA ---\n');
fprintf('Média Campo Livre (CL)       : %.2f dB\n', media_sonda_CL);
fprintf('Média Campo Reverberante (CR): %.2f dB\n', media_sonda_CR);
fprintf('Diferença CL - CR             : %.2f dB\n', Delta_sonda);

fprintf('\n--- INTENSIDADE ---\n');
fprintf('Média Campo Livre (CL)       : %.2f dB\n', media_inten_CL);
fprintf('Média Campo Reverberante (CR): %.2f dB\n', media_inten_CR);
fprintf('Diferença CL - CR             : %.2f dB\n', Delta_intensidade);

fprintf('\n============================================\n');