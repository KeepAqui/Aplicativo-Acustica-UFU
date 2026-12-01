s    % analise_9 COMPARATIVE_ANALYSIS_FIELDS fixes 15/09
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
    NFFT_C = 2^12;      % FFT window size
    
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
    legend('Free Field (Outdoor)', 'Reverberant Field (Indoor)', 'FontSize', 12);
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
    
    % Swapping Correction (Density average)set(findall(gcf, 'Type', 'text'), 'FontWeight', 'bold'); 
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
    I_CL(f < f_corte) = 0; % Truncation
    I_bin_CL = I_CL * df; 
    
    % Reverberant Field
    I_CR = (1 ./ (rho * d * 2 * pi .* f_use)) .* imag(G12_corr_CR);
    I_CR(f < f_corte) = 0; % Truncation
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
    legend('Free Field (Outdoor)', 'Reverberant Field (Indoor)', 'Location', 'southwest', 'FontSize', 12);
    xlim([0 8100]); ylim([0 1.05]); grid on;
    
    subplot(2,1,2)
    plot(f, fase_g12_corr_CL, 'g', 'LineWidth', 1.2); hold on;
    plot(f, fase_g12_corr_CR, 'm', 'LineWidth', 1.2);
    xlabel('Frequency [Hz]','FontSize', 13); ylabel('Phase [Degrees]','FontSize', 13);
    title(sprintf('Cross-Spectral Density Phase - Outdoor vs Indoor (NFFT = %d)', NFFT_C),'FontSize', 13);
    legend('Free Field (Outdoor)', 'Reverberant Field (Indoor)', 'Location', 'northwest', 'FontSize', 12);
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
    % 5. 1/3 OCTAVE BAND ANALYSIS (Frequency-Domain Integration)
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    disp('Calculating 1/3 Octave Bands via Frequency-Domain Integration...');
    
    % Standard nominal 1/3 Octave Center Frequencies (Hz)
    % Bounded 50 Hz to 5000 Hz to avoid DC noise and spatial aliasing
    fc_nominal = [50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, ...
                  630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000];
    num_bands = length(fc_nominal);
    
    % Pre-allocate arrays
    L_ref_1_3_CL = zeros(num_bands, 1);  L_ref_1_3_CR = zeros(num_bands, 1);
    L_sonda_1_3_CL = zeros(num_bands, 1);L_sonda_1_3_CR = zeros(num_bands, 1);
    L_I_1_3_CL = zeros(num_bands, 1);    L_I_1_3_CR = zeros(num_bands, 1);
    coe_1_3_CL = zeros(num_bands, 1);    coe_1_3_CR = zeros(num_bands, 1);
    fase_1_3_CL = zeros(num_bands, 1);   fase_1_3_CR = zeros(num_bands, 1);
    
    for i = 1:num_bands
        fc = fc_nominal(i);
        f_lower = fc * 2^(-1/6);
        f_upper = fc * 2^(1/6);
        idx_band = (f >= f_lower) & (f < f_upper);
        
        % Fig 5: Reference Pressure (Sum energy, convert to dB)
        L_ref_1_3_CL(i) = 10*log10(sum(G_ref_L(idx_band)*df) / P0^2);
        L_ref_1_3_CR(i) = 10*log10(sum(G_ref_R(idx_band)*df) / P0^2);
        
        % Fig 6: Probe Pressure (Sum energy, convert to dB)
        L_sonda_1_3_CL(i) = 10*log10(sum(G_sonda_CL(idx_band)*df) / P0^2);
        L_sonda_1_3_CR(i) = 10*log10(sum(G_sonda_CR(idx_band)*df) / P0^2);
        
        % Fig 7: Intensity (Sum linear intensity, convert absolute to dB)
        L_I_1_3_CL(i) = 10*log10(abs(sum(I_bin_CL(idx_band))) / I0);
        L_I_1_3_CR(i) = 10*log10(abs(sum(I_bin_CR(idx_band))) / I0);
        
        % Fig 8: Coherence & Phase (Mean within the band)
        coe_1_3_CL(i)  = mean(coe_corr_CL(idx_band));
        coe_1_3_CR(i)  = mean(coe_corr_CR(idx_band));
        fase_1_3_CL(i) = mean(fase_g12_corr_CL(idx_band));
        fase_1_3_CR(i) = mean(fase_g12_corr_CR(idx_band));
    end
    
    % ==================== PLOTTING 1/3 OCTAVE RESULTS ====================
    figure(5)
    semilogx(fc_nominal, L_ref_1_3_CL, 'b-o', 'LineWidth', 1.2, 'MarkerFaceColor', 'b'); hold on;
    semilogx(fc_nominal, L_ref_1_3_CR, 'r-o', 'LineWidth', 1.2, 'MarkerFaceColor', 'r');
    xlabel('1/3 Octave Center Frequency [Hz]', 'FontSize', 12); ylabel('Sound Pressure Level [dB]', 'FontSize', 12);
    title('1/3 Octave: Sound Pressure (Ref Mic) - Outdoor vs Indoor', 'FontSize', 13);
    legend('Free Field (Outdoor)', 'Reverberant Field (Indoor)', 'Location', 'southwest', 'Orientation', 'vertical','FontSize', 13);
    grid on; set(gca, 'XTick', fc_nominal, 'XTickLabel', fc_nominal); xtickangle(45); xlim([40 6000]);
    
    figure(6)
    semilogx(fc_nominal, L_sonda_1_3_CL, 'b-o', 'LineWidth', 1.2, 'MarkerFaceColor', 'b'); hold on;
    semilogx(fc_nominal, L_sonda_1_3_CR, 'r-o', 'LineWidth', 1.2, 'MarkerFaceColor', 'r');
    xlabel('1/3 Octave Center Frequency [Hz]', 'FontSize', 12); ylabel('Sound Pressure Level [dB]', 'FontSize', 12);
    title('1/3 Octave: Sound Pressure (Corrected Probe) - Outdoor vs Indoor', 'FontSize', 13);
    legend('Free Field (Average)', 'Reverberant Field (Average)', 'Location', 'southwest', 'Orientation', 'vertical', 'FontSize', 13);
    grid on; set(gca, 'XTick', fc_nominal, 'XTickLabel', fc_nominal); xtickangle(45); xlim([40 6000]);
    
    figure(7)
    semilogx(fc_nominal, L_I_1_3_CL, 'b-o', 'LineWidth', 1.2, 'MarkerFaceColor', 'b'); hold on;
    semilogx(fc_nominal, L_I_1_3_CR, 'r-o', 'LineWidth', 1.2, 'MarkerFaceColor', 'r');
    xlabel('1/3 Octave Center Frequency [Hz]', 'FontSize', 12); ylabel('Intensity Level [dB]', 'FontSize', 12);
    title('1/3 Octave: Sound Intensity (Fahy) - Outdoor vs Indoor', 'FontSize', 13);
    legend('Free Field (Outdoor)', 'Reverberant Field (Indoor)', 'Location', 'southeast', 'Orientation', 'vertical', 'FontSize', 13);
    grid on; set(gca, 'XTick', fc_nominal, 'XTickLabel', fc_nominal); xtickangle(45); xlim([40 6000]);
    
    figure(8)
    subplot(2,1,1)
    semilogx(fc_nominal, coe_1_3_CL, 'g-o', 'LineWidth', 1.2); hold on; 
    semilogx(fc_nominal, coe_1_3_CR, 'm-o', 'LineWidth', 1.2);
    xlabel('1/3 Octave Center Frequency [Hz]', 'FontSize', 12); ylabel('Coherence', 'FontSize', 12);
    title('1/3 Octave: Probe Coherence - Outdoor vs Indoor', 'FontSize', 12);
    legend('Free Field', 'Reverberant Field', 'Location', 'southwest', 'FontSize', 13);
    grid on; grid on; set(gca, 'XTick', fc_nominal, 'XTickLabel', fc_nominal); xtickangle(45); xlim([40 6000]); ylim([0 1.1]);
    
    subplot(2,1,2)
    semilogx(fc_nominal, fase_1_3_CL, 'g-o', 'LineWidth', 1.2); hold on; 
    semilogx(fc_nominal, fase_1_3_CR, 'm-o', 'LineWidth', 1.2);
    xlabel('1/3 Octave Center Frequency [Hz]', 'FontSize', 12); ylabel('Phase [Degrees]', 'FontSize', 12);
    title('1/3 Octave: Cross-Spectral Phase - Outdoor vs Indoor', 'FontSize', 12);
    legend('Free Field', 'Reverberant Field', 'Location', 'southwest', 'FontSize', 13);
    grid on; set(gca, 'XTick', fc_nominal, 'XTickLabel', fc_nominal); xtickangle(45); xlim([40 6000]); ylim([-60 10]);
    
    
    % ============================================================
    % MÉDIAS E DIFERENÇAS ENTRE CAMPO LIVRE E CAMPO REVERBERANTE
    % (INTEGRAÇÃO GLOBAL COM LIMITES DE FREQUÊNCIA 50 Hz - 5000 Hz)
    % ============================================================
    
    % Mask to avoid low-freq noise and high-freq spatial aliasing (10mm probe)
    f_min = 50;   % Hz
    f_max = 2000; % Hz
    valid_idx = (f >= f_min) & (f <= f_max);
    
    % ----------------------------
    % 1. MICROFONE DE REFERÊNCIA
    % ----------------------------
    % Sum only the valid frequency bins
    Total_P2_ref_L = sum(G_ref_L(valid_idx) * df);
    Total_P2_ref_R = sum(G_ref_R(valid_idx) * df);
    
    L_ref_total_L = 10*log10(Total_P2_ref_L / P0^2);
    L_ref_total_R = 10*log10(Total_P2_ref_R / P0^2);
    Delta_ref = L_ref_total_L - L_ref_total_R;
    
    % ----------------------------
    % 2. SONDA
    % ----------------------------
    % Sum only the valid frequency bins
    Total_P2_CL = sum(G_sonda_CL(valid_idx) * df);
    Total_P2_CR = sum(G_sonda_CR(valid_idx) * df);
    
    L_sonda_total_CL = 10*log10(Total_P2_CL / P0^2);
    L_sonda_total_CR = 10*log10(Total_P2_CR / P0^2);
    Delta_sonda = L_sonda_total_CL - L_sonda_total_CR;
    
    % ----------------------------
    % 3. INTENSIDADE
    % ----------------------------
    % Sum linear energy first, ONLY for valid bins, then log10
    Total_I_CL = sum(I_bin_CL(valid_idx));
    Total_I_CR = sum(I_bin_CR(valid_idx));
    
    L_inten_total_CL = 10*log10(abs(Total_I_CL) / I0);
    L_inten_total_CR = 10*log10(abs(Total_I_CR) / I0);
    Delta_intensidade = L_inten_total_CL - L_inten_total_CR;
    
    % ============================================================
    % RESULTADOS
    % ============================================================
    fprintf('\n============================================\n');
    fprintf(' INTEGRAÇÃO GLOBAL (Banda Válida: %d a %d Hz)\n', f_min, f_max);
    fprintf('============================================\n');
    
    fprintf('\n--- MICROFONE DE REFERÊNCIA ---\n');
    fprintf('Nível Global Campo Livre (CL)       : %.2f dB\n', L_ref_total_L);
    fprintf('Nível Global Campo Reverberante (CR): %.2f dB\n', L_ref_total_R);
    fprintf('Diferença CL - CR                   : %.2f dB\n', Delta_ref);
    
    fprintf('\n--- SONDA (Pressão Média) ---\n');
    fprintf('Nível Global Campo Livre (CL)       : %.2f dB\n', L_sonda_total_CL);
    fprintf('Nível Global Campo Reverberante (CR): %.2f dB\n', L_sonda_total_CR);
    fprintf('Diferença CL - CR                   : %.2f dB\n', Delta_sonda);
    
    fprintf('\n--- INTENSIDADE ATIVA NORMAL ---\n');
    fprintf('Nível Global Campo Livre (CL)       : %.2f dB\n', L_inten_total_CL);
    fprintf('Nível Global Campo Reverberante (CR): %.2f dB\n', L_inten_total_CR);
    fprintf('Diferença CL - CR                   : %.2f dB\n', Delta_intensidade);
    
    fprintf('\n============================================\n');

    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    % 6. FIELD PRESSURE-INTENSITY INDICATOR (Delta_pI or F2)
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    disp('Calculating Field Pressure-Intensity Indicator (Delta_pI)...');
    
    % The indicator is simply the difference between the mean pressure level
    % and the active intensity level in each band.
    Delta_pI_CL = L_sonda_1_3_CL - L_I_1_3_CL;
    Delta_pI_CR = L_sonda_1_3_CR - L_I_1_3_CR;
    
    figure(9)
    b_delta = bar(1:num_bands, [Delta_pI_CL, Delta_pI_CR], 'grouped');
    b_delta(1).FaceColor = 'b';
    b_delta(2).FaceColor = 'r';
    
    set(gca, 'XTick', 1:num_bands, 'XTickLabel', num2str(fc_nominal'));
    xtickangle(45);
    xlabel('1/3 Octave Center Frequency [Hz]', 'FontSize', 12);
    ylabel('\Delta_{pI} = L_p - L_I [dB]', 'FontSize', 12);
    title('Pressure-Intensity Field Indicator (\Delta_{pI}) - Reactivity of Field', 'FontSize', 13);
    legend('Free Field (Outdoor)', 'Reverberant Field (Indoor)', 'Location', 'northeast', 'FontSize', 12);
    grid on;
    
    % Add a hypothetical dynamic capability line (L_d) just for visual reference
    % Assuming a typical PRI (delta_pI0) of 14 dB, and an ISO 9614 bias factor of 7 dB
    yline(14 - 7, 'g--', 'ISO 9614 Engineering Limit (Hypothetical 7 dB)', 'LineWidth', 1.5);
    xlim([0.5 num_bands+0.5]);


    %%%%%%%%%% formatação figuras

    allFigs = findall(groot, 'Type', 'figure');
for i = length(allFigs):1
    figure(allFigs(i));
    ax = gca;
    ax.Title.FontWeight = 'bold';
    ax.XLabel.FontWeight = 'bold';
    ax.YLabel.FontWeight = 'bold';
    ax.FontWeight = 'bold'; % bolds the ticks
    
    hLeg = findobj(allFigs(i), 'Type', 'legend');
    if ~isempty(hLeg)
        set(hLeg, 'FontWeight', 'bold');
    end
end

    set(gca, 'XGrid', 'on', 'YGrid', 'on', 'GridColor', [0.15 0.15 0.15], 'GridAlpha', 0.5, 'GridLineStyle', '-');


    %%%%%%%%%%%% impressão figuras
% 
%     for n = 1:length(figures)
% 
%     fig = figures(n);
% 
%     set(fig, 'Units', 'inches');
%     pos = fig.Position;
%     pos(3) = 8;   % width
%     pos(4) = 5;   % height
%     fig.Position = pos;
% 
%     % SVG
%     exportgraphics(fig, sprintf('figure_%02d.svg', n), ...
%         'ContentType', 'vector');
% 
%     % PNG
%     exportgraphics(fig, sprintf('figure_%02d.png', n), ...
%         'Resolution', 600);
% 
% end
