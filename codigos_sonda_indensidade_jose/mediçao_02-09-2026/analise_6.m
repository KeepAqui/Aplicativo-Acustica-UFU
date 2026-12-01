    %ANALISE_5 29/03
    
    clear all
    close all
    clc
    
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    %           Parâmetros de aquisição, experimento e arquivo
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    % sensibilidade dos microfones e canais: do sistema de medição completo, linear em V/Pa, não dB 
    sensibilidade1 = 19.9549;% dia21 tava 20.92838; %  dia 28 tava 19.845828 % 
    sensibilidade2 = 21.6398; % dia21 tava  21.57817% dia 28 tava 21.519514



    
    % Carregando os arquivos de pressão sonora x tempo
    arquivos = {
        'Ruido_Rosa_CampoLivre_aq2_spacB_c1.txt'
        'Ruido_Rosa_CampoLivre_aq2_spacB_c2.txt'
        'Ruido_Rosa_CampoLivre_aq2_spacB_c1s.txt'
        'Ruido_Rosa_CampoLivre_aq2_spacB_c2s.txt'
    };
    
    A  = load(arquivos{1});
    B  = load(arquivos{2});
    As = load(arquivos{3});
    Bs = load(arquivos{4});
    
    %%%%%%%% conversão em mVolt pra Pa através da sensibiliade:

    p1 = A(:,2) * sensibilidade1; % multiplica Volts por V/Pa para obter Pascals
    p2 = B(:,2) * sensibilidade2;
    p1s = As(:,2) * sensibilidade1;
    p2s = Bs(:,2) * sensibilidade2;
    
    
    % Parametros principais do experimento
    d     = 0.01;      % mic spacing [m]  ← (comparar com 9614 e medir em cada experimento)
    fs    = 2^14;    % acquisition sample rate [Hz] (verificar no script de aquisição se igual) 2^14
    rho   = 1.225;   % air density [kg/m³]
    c     = 343;     % speed of sound [m/s]
    I0    = 1e-12;   % reference intensity [W/m²]
    P0    = 20e-6;   % reference pressure [Pa]
    NFFT_C =  2^12  ;   % 2^15 increase fluctuations but increase accuracy FFT window size — MUST be power of 2
    
    tempo=A(:,1);                % vetor de tempo
    
    
    %obs: experimentar fs = 44.1kHz e observar o efeito no janelamento e no
    %range
    
    n=length(p1);        % determina o df
    df=fs/n;             % resolução em frequência  
    f=0:df:((n/2)-1)*df; % vetor das frequências
    
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    %                  Plot no tempo
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    
    figure(1)
    subplot(6,1,1)
    plot(tempo,p1)
    % axis([0 20 -.05 0.05])
    xlabel(' Tempo  [s]')
    ylabel(' Amplitude [Pa]') 
    title('Sinal do Canal 1')
    grid 
    subplot(6,1,2)
    plot(tempo,p2)
    % axis([0 20 -0.05 0.05])
    xlabel(' Tempo  [s]')
    ylabel(' Amplitude [Pa]')
    title('Sinal do Canal 2')
    grid 
    subplot (6,1,3)
    plot(tempo,p1)
    hold on
    plot(tempo,p2)
    % axis([0 20 -0.05 0.05])
    xlabel(' Tempo  [s]')
    ylabel(' Amplitude [Pa]')
    title ('Sinais Canal 1 e Canal 2')
    grid
    subplot(6,1,4)
    plot(tempo,p1s)
    % axis([0 20 -0.05 0.05])
    xlabel(' Tempo  [s]')
    ylabel(' Amplitude [Pa]')
    title('Sinal do Canal 1 SWAP')
    grid 
    subplot(6,1,5)
    plot(tempo,p2s)
    % axis([0 20 -0.05 0.05])
    xlabel(' Tempo  [s]')
    ylabel(' Amplitude [Pa]')
    title('Sinal do Canal 2 SWAP')
    grid
    subplot (6,1,6)
    plot(tempo,p1s)
    hold on
    plot(tempo,p2s)
    % axis([0 20 -0.05 0.05])
    xlabel(' Tempo  [s]')
    ylabel(' Amplitude [Pa]')
    title ('Sinais Canal 1 e Canal 2 Trocados de lugar')
    
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    %                  Estimativa intensidade RMS
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    
    rms_p1 = rms(p1);
    rms_p2 = rms(p2);
    Pmed = mean([rms_p1 rms_p2]);
    Imed = (Pmed^2) / (rho * 343);
    disp(['Intensidade média no tempo linear Imed =  ', num2str(Imed), ' W/m^2 sem swapping'])
    
    %Cálculo da intensidade média em dB
    Imed_dB = 10 * log10(Imed / I0);
    disp(['Intensidade média em db Imed = ', num2str(Imed_dB), ' dB sem swapping'])
    
    
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    %Cálculo da média espectral pelo método de Welch
    %Janela et Welch   Medida 1
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    
    w_C = hanning(NFFT_C);            % Janela de Hanning
    w_norm = sum(w_C.^2);             % Normalização da janela
    noverlap = floor(NFFT_C / 2);     % Sobreposição (50%)
    step = NFFT_C - noverlap;
    
    [G11, G22, G12, n_seg1] = welch_cruzado(p1, p2, NFFT_C, w_C, step);
    
    % Média espectral convertida para Densidade Espectral de Potência (Pa²/Hz)
    % O fator 2 recupera a energia da metade negativa da FFT descartada.
    % w_norm (sum(w^2)) junto com fs garante a unidade Pa²/Hz.
    fator_escala = 2 / (fs * w_norm);
    
    G11 = (G11 / n_seg1) * fator_escala;
    G22 = (G22 / n_seg1) * fator_escala;
    G12 = (G12 / n_seg1) * fator_escala;
    
    %Vetor de frequências sobrescrito por Welch
    df = fs/NFFT_C;
    f = (0:NFFT_C/2 - 1)' * df;

    
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    %Cálculo da média espectral pelo método de Welch
    %Janela du Welch  Medida 2 ( swapping)
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

    [G11s, G22s, G12s, n_seg2] = welch_cruzado(p1s, p2s, NFFT_C, w_C, step);
    

    % Média espectral convertida para Densidade Espectral de Potência (Pa²/Hz)
    G11s = (G11s / n_seg2) * fator_escala;
    G22s = (G22s / n_seg2) * fator_escala;
    G12s = (G12s / n_seg2) * fator_escala;
    
    %Vetor de frequências
    % o mesmo do sem swapping
   
    
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%5
    %%%%%%%%%%%% Correção do espectro: swapping
    
    
    G11_corr = (G11 + G11s) / 2;
    G22_corr = (G22 + G22s) / 2;
    G12_corr = (G12 + G12s) / 2;  % média das densidades, não subtração... comparar com chung
    
    mag_g12_corr = abs(G12_corr);
    fase_g12_corr = angle(G12_corr) * 180 / pi;
    
    % A coerência deve refletir a qualidade física do campo sonoro, não o 
    % artifício matemático do swapping. Calculamos a média das coerências
    % reais:
    coe_1 = abs(G12).^2 ./ (G11 .* G22);    % Coerência da Medida 1
    coe_s = abs(G12s).^2 ./ (G11s .* G22s); % Coerência da Medida 2 (swap)
    
    coe_corr = (coe_1 + coe_s) / 2;         % Coerência média representativa
     %coe_corr = abs(G12_corr).^2 ./ (G11_corr .* G22_corr);
    
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    % --- CÁLCULOS ADICIONAIS NECESSÁRIOS Para espectro cruzado  ---
    H1 = G12_corr ./ G11_corr;                 % Função transferência H1
    H2 = G22_corr ./ conj(G12_corr);           % Função transferência H2 (usualmente G22/G21, onde G21 = conj(G12))
    
    % Magnitudes e fases das Funções de Transferência
    mag_H1 = abs(H1);
    mag_H2 = abs(H2);
    % -------------------------------------------------------
    
    
    
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    % Construção dos graficos
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%% 
    
    figure(2)
    subplot (2,1,1)
    plot(f, sqrt(G11_corr))
    xlabel('Frequência [Hz]')
    ylabel('Amplitude [Pa]')
    title ('Espectro de Frequências do Canal 1 (Linear)');
    grid on
    
    subplot (2,1,2)
    
    plot(f, sqrt(G22_corr))
    xlabel('Frequência [Hz]')
    ylabel('Amplitude [Pa]')
    title ('Espectro de Frequências do Canal 2 (Linear)');
    grid on
    
    
    
    % --- Figura 3: Espectros em dB (Equivalente à Fig 3 original) ---
    figure(3)
    subplot (2,1,1)
    plot(f, 20*log10(sqrt(G11_corr) / P0))
    xlabel('Frequency [Hz]')
    if fs == 2048;
        xlim([0, 1100]);
    end
    ylabel('Amplitude [dB]')
    title ('Self-Spectrum Frequency G11 - Channel 1 (dB)')
    grid on
    
    subplot (2,1,2)
    plot(f, 20*log10(sqrt(G22_corr) / P0))
    xlabel('Frequency [Hz]')
    if fs == 2048;
        xlim([0, 1100]);
    end
    ylabel('Amplitude [dB]')
    title ('Self Sspectrum Frequency G22 -Channel 2 (dB)')
    grid on
    
    % --- Figura 4: Densidade Espectral de Potência ---
    figure(4)
    subplot (2,1,1)
    plot(f, 10*log10(G11_corr / (P0^2))) % PSD é potência, logo 10*log10
    xlabel('Frequência [Hz]')
    ylabel('G11 [dB]')
    title ('Densidade Espectral de Potência')
    grid on
    
    subplot (2,1,2)
    plot(f, 10*log10(G22_corr / (P0^2)))
    xlabel('Frequência [Hz]')
    ylabel('G22 [dB]')
    grid on
    
    % --- Figura 5: Espectro Cruzado e Coerência ---
    figure (5)
    subplot(3,1,1)
    
    
    plot(f, 10*log10(mag_g12_corr / (P0^2)))
    
    %xlabel('Frequency [Hz]','FontSize', 14)
    ylabel(' Magnitude [dB]','FontSize', 13)
    xlim([0, 8100])
    title ('Cross Spectrum Density (G12) ','FontSize', 14)
    grid on
    
    subplot(3,1,2)
    plot(f, fase_g12_corr)
    %xlabel('Frequency [Hz]','FontSize', 14)
    xlim([0, 8100])
    ylabel('Phase [Degrees]','FontSize', 13)
    grid on
    
    subplot(3,1,3)
    plot(f, coe_corr, 'g') % Correção
    xlabel('Frequency [Hz]','FontSize', 14)
    xlim([0, 8100])
    ylabel('Coherence','FontSize', 13)
    grid on
    
    % --- Figura 6: Função Transferência H1 e H2 ---
    figure (6)
    subplot(2,1,1)
    plot(f, 20*log10(mag_H1), 'r') % H1 é adimensional (Pa/Pa), não divide por P0
    xlabel('Frequency [Hz]');
    ylabel('Magnitude da H1 [dB]')
    title ('Função Transferência H1 e H2')
    grid on
    
    subplot(2,1,2)
    plot(f, 20*log10(mag_H2), 'r') % H2 também é adimensional
    xlabel('Frequência [Hz]')
    ylabel('Magnitude da H2 [dB]')
    grid on
    
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    %Intensidade pelo método de Fahy 
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    
    f_use = f;
    % Substitui o bin zero (DC) por um valor minúsculo para evitar erro de divisão
    f_use(1) = eps; 
    
    % Cálculo original usando a densidade espectral cruzada
    I = (1 ./ (rho * d * 2 * pi .* f_use)) .* imag(G12_corr);
    
    % --- TRUNCAMENTO (Corte em 30 Hz) ---
    % Força a intensidade abaixo de 30 Hz a ser muito pequena (I0) para que
    % o ruído mecânico do motor e a divisão por f_use não explodam o cálculo.
    f_corte = 15; % Hz
    I(f < f_corte) = I0; 
    % ------------------------------------
    
    I_bin = I * df; % Converte Densidade (W/m²/Hz) para Intensidade no bin (W/m²)
    
    % Plot da intensidade
    figure (8)
    plot(f, 10*log10(abs(I_bin ./ I0)));
    xlabel('Frequency [Hz]', 'FontSize', 14)
    ylabel('Intensity [dB]', 'FontSize', 14)
    title('Intensity per bin of frequency, using Welch and Fahy method', 'FontSize', 14)
    xlim([0 2000]); % Limita o eixo X para facilitar a visualização dos picos. Mudar ao analizar altas frequencias
    grid on
    
    
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    %       Limites de validade ISO 9614-1
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    
    
    %não existe um valor absoluto naiso 9614-1 mas através das
    %recomendações da  IEC 1043 + ISO 9614-1 + ISO 9614-2 e também os espaçadores disponíveis, dá pra criar um critério:
    %esses valores não são absolutos
    if d >= 0.049;
        f_min_ISO = 20;
        f_max_ISO = 1250;
    elseif d >= 0.010;
        f_min_ISO = 250;
        f_max_ISO = 5000;
    elseif d >= 0.006
        f_min_ISO = 250;
        f_max_ISO = 10000;
    else
    % Spacer too small
    spacer = "Outside validated range"
    f_min_ISO = NaN;
    f_max_ISO = NaN;
    end
        
    
    
    
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    %    Filtragem por bandas de 1/3 de oitava
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    
    % === 1. Definição das frequências centrais 1/3 de oitava (norma CEI 61260) ===
    
    % Geração das frequências centrais de 20 Hz a 20 kHz
    f_centre = [20, 25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, ...
                500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, ...
                6300, 8000];
    
    % === 2. Cálculo das frequências de corte para cada banda ===
    f_min = f_centre / (2^(1/6));   % limite inferior
    f_max = f_centre * (2^(1/6));   % limite superior
    
    n_bands = length(f_centre);
    
    % === 3. Inicialização dos espectros filtrados ===
    G11_oct = zeros(n_bands, 1);
    G22_oct = zeros(n_bands, 1);
    G12_oct = zeros(n_bands, 1);
    I_oct = zeros(n_bands, 1);
    coe_oct = zeros(n_bands, 1);
    
    % === 4. Soma da energia em cada banda ===
    for band = 1:n_bands
        % Índices das linhas FFT nesta banda
        idx_band = find(f >= f_min(band) & f <= f_max(band));
        
        if ~isempty(idx_band)
            % Integração da Densidade Espectral de Potência (Pa²/Hz -> Pa²)
            % Multiplicar por df é obrigatório para converter densidade em energia total
            G11_oct(band) = sum(G11_corr(idx_band)) * df;
            G22_oct(band) = sum(G22_corr(idx_band)) * df;
            G12_oct(band) = sum(G12_corr(idx_band)) * df;
            
            % Coerência na banda (média ponderada)
            coe_oct(band) = abs(G12_oct(band))^2 / (G11_oct(band) * G22_oct(band));
            
            % Intensidade por banda (método de Fahy)
            f_centre_band = f_centre(band);
            if f_centre_band >= 10 % IGNORA AS BANDAS iniciais
                % 1. Calcula o espectro de intensidade apenas nos bins desta banda
                I_espectral_banda = (1 ./ (rho * d * 2 * pi .* f(idx_band))) .* imag(G12_corr(idx_band));
                
                % Aplica o truncamento também dentro da banda (caso algum bin vaze)
                I_espectral_banda(f(idx_band) < f_corte) = 0; 
                
                % 2. Integra a intensidade na banda multiplicando por df
                I_oct(band) = sum(I_espectral_banda) * df;
            else
                I_oct(band) = I0; % Define como referência para zerar em dB
            end
        else
            G11_oct(band) = 0;
            G22_oct(band) = 0;
            G12_oct(band) = 0;
            coe_oct(band) = 0;
            I_oct(band) = 0;
        end
    end
    

    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%% 
    %       Filtro 1/3 em pós-processamento
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    
    % === Verificação da resolução por banda ===
    disp(['Resolução frequencial FFT: ', num2str(df), ' Hz'])
    n_raies_banda = zeros(n_bands,1);
    for band = 1:n_bands
        n_raies_banda(band) = sum(f >= f_min(band) & f <= f_max(band));
        if n_raies_banda(band) < 3
            warning('Banda %.1f Hz: apenas %d linha(s) de FFT (mínimo recomendado: 3)', ...
                     f_centre(band), n_raies_banda(band))
        end
    end
    

    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    %       Gráficos modificados com bandas de 1/3 de oitava e limites ISO 9614-1
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    
    figure (9)
    subplot(3,1,1)
    semilogx(f_centre, 10*log10(G11_oct / (P0^2)), 'o-', 'LineWidth', 2, 'Color', [0 0.6 0])
    hold on
    % Recuperação dos limites Y após o primeiro gráfico
    ylim_current = ylim;
    % Adição das linhas de validade
    xline(f_min_ISO, '--r', 'LineWidth', 1.5, 'Label', sprintf('f_min = %.0f Hz', f_min_ISO))
    xline(f_max_ISO, '--r', 'LineWidth', 1.5, 'Label', sprintf('f_max = %.0f Hz', f_max_ISO))
    % Área sombreada para a região válida (corrigida)
    x_fill = [f_min_ISO, f_max_ISO, f_max_ISO, f_min_ISO];
    y_fill = [ylim_current(1), ylim_current(1), ylim_current(2), ylim_current(2)];
    patch(x_fill, y_fill, [0.8 0.8 0.8], 'FaceAlpha', 0.3, 'EdgeColor', 'none')
    hold off
    xlabel('Frequência central [Hz]')
    ylabel('Nível de pressão [dB]')
    title('Espectro 1/3 de oitava - Canal 1 (zona sombreada = válida ISO 9614)')
    grid on
    xlim([20, 8192])
    
    subplot(3,1,2)
    semilogx(f_centre, 10*log10(G22_oct / (P0^2)), 's-', 'LineWidth', 2, 'Color', [0 0.6 0])
    hold on
    ylim_current = ylim;
    xline(f_min_ISO, '--r', 'LineWidth', 1.5, 'Label', sprintf('f_min = %.0f Hz', f_min_ISO))
    xline(f_max_ISO, '--r', 'LineWidth', 1.5, 'Label', sprintf('f_max = %.0f Hz', f_max_ISO))
    x_fill = [f_min_ISO, f_max_ISO, f_max_ISO, f_min_ISO];
    y_fill = [ylim_current(1), ylim_current(1), ylim_current(2), ylim_current(2)];
    patch(x_fill, y_fill, [0.8 0.8 0.8], 'FaceAlpha', 0.3, 'EdgeColor', 'none')
    hold off
    xlabel('Frequência central [Hz]')
    ylabel('Nível de pressão [dB]')
    title('Espectro 1/3 de oitava - Canal 2 (zona sombreada = válida ISO 9614)')
    grid on
    xlim([20, 8192])
    
    
    subplot(3,1,3)
    
    semilogx(f_centre, coe_oct, '^-', 'LineWidth', 2, 'Color', [0 0.6 0])
    hold on
    % Recuperação dos limites Y
    ylim_current = ylim;
    % Zona de validade ISO
    x_fill = [f_min_ISO, f_max_ISO, f_max_ISO, f_min_ISO];  %deve estar baseado no espaçador
    y_fill = [ylim_current(1), ylim_current(1), ylim_current(2), ylim_current(2)];
    patch(x_fill, y_fill, [0.7 0.9 0.7], 'FaceAlpha', 0.3, 'EdgeColor', 'none')
    % Linhas
    xline(f_min_ISO, '--r', 'LineWidth', 1.5)
    xline(f_max_ISO, '--r', 'LineWidth', 1.5)
    % Linha de coerência mínima aceitável (ISO 9614)
    yline(0.95, '-k', 'LineWidth', 1, 'Label', 'γ² = 0.95 (norma ISO)')
    hold off
    xlabel('Frequência central [Hz]')
    ylabel('Coerência')
    title('Coerência por banda de 1/3 de oitava (verde = zona válida ISO 9614)')
    grid on
    xlim([20, 8192])
    ylim([0, 1.05])
    legend('Coerência medida', 'Zona válida ISO', 'Coerência γ² maior que 0.95', 'Location', 'southeast')
    
    
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    %       Intensidade pelo método de Fahy: gráfico com tudo embutido
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    
    figure(10)
    semilogx(f_centre, 10*log10(abs(I_oct) / I0), 'd-', 'LineWidth', 2, 'Color', [0 0.6 0])
    hold on
    % Recuperação dos limites Y
    ylim_current = ylim;
    % Linhas de validade
    %line([f_min_ISO f_min_ISO], [ylim_current(1) ylim_current(2)], 'Color', 'r', 'LineStyle', '--', 'LineWidth', 1.5)
    %line([f_max_ISO f_max_ISO], [ylim_current(1) ylim_current(2)], 'Color', 'r', 'LineStyle', '--', 'LineWidth', 1.5)
    % Texto explicativo
    %text(f_min_ISO * 1.2, max(10*log10(abs(I_oct)/I0)) - 5, ...
    %     sprintf('Região válida\nISO 9614\n%.0f Hz → %.0f Hz', f_min_ISO, f_max_ISO), ...
    %    'FontSize', 9, 'BackgroundColor', 'w')
    %hold off
    xlabel('Frequency [Hz]')
    ylabel('Intensity [dB]')
    title('Sound Intensity per frequency using Fahy, Welch, 1/3 Octave Filtering')
    grid on
    xlim([20, 8192])

    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    % COMPARAÇÃO: Sonda vs Decibelímetro (Ajustado para Bandas de 1 Oitava)
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    
    l = 0.4; % metros
    d_caixa = 1; % distância de medição
    
    a = 0.5*l + d_caixa;
    b = 0.5*l + d_caixa;
    c = l + d_caixa;
    
    % Área da superfície de medição [m²] - Paralelepípedo sobre plano refletor (ISO 3744)
    %S = 4*(a*b + b*c + c*a);
    S = 4*(a*b + b*c + c*a);
    
% ------------------------------------------------------------
    % 1. Dados da Medição de Pressão de Referência
    % ------------------------------------------------------------
    % Carrega o arquivo e aplica a sensibilidade para converter em Pa
    dados_pressao = load('Ruido_Rosa_CampoLivre_aq1Pressao_c1.txt');
    p_ref = dados_pressao(:,2) * sensibilidade1;
    
    % Calcula a Densidade Espectral de Potência usando o mesmo Welch
    [G_ref_raw, ~, ~, n_seg_ref] = welch_cruzado(p_ref, p_ref, NFFT_C, w_C, step);
    G_ref = (G_ref_raw / n_seg_ref) * fator_escala;
    
    % Frequências centrais de 1 oitava desejadas para comparação
    f_centre_1oct = [63; 125; 250; 500; 1000; 2000; 4000; 8000];
    f_min_1oct = f_centre_1oct / sqrt(2);
    f_max_1oct = f_centre_1oct * sqrt(2);
    n_bands_1oct = length(f_centre_1oct);
    
    Lp_ref = zeros(n_bands_1oct, 1);
    
    % Filtro por bandas de 1 oitava em pós-processamento
    for band = 1:n_bands_1oct
        idx_band = find(f >= f_min_1oct(band) & f <= f_max_1oct(band));
        
        if ~isempty(idx_band)
            % Integra a PSD de pressão na banda multiplicando pelo df (resulta em Pa^2)
            p_rms2_band = sum(G_ref(idx_band)) * df;
            
            % Calcula o Lp na banda em dB (referência P0 = 20e-6 Pa)
            Lp_ref(band) = 10 * log10(p_rms2_band / (P0^2));
        else
            Lp_ref(band) = 0;
        end
    end
    
    % Cálculo do Nível de Potência (pressão de referência)
    Lw_dB = Lp_ref + 10*log10(S);
    
    % ------------------------------------------------------------
    % 2. Integração da Sonda para Bandas de 1 Oitava
    % ------------------------------------------------------------
    % As frequências centrais e de corte (f_centre_1oct, f_min_1oct, f_max_1oct) 
    % já foram definidas na etapa anterior.
    
    I_1oct = zeros(n_bands_1oct, 1);
    
    for band = 1:n_bands_1oct
        idx_band = find(f >= f_min_1oct(band) & f <= f_max_1oct(band));
        
        if ~isempty(idx_band)
            % Densidade de intensidade (Fahy)
            I_espectral = (1 ./ (rho * d * 2 * pi .* f(idx_band))) .* imag(G12_corr(idx_band));
            
            % Truncamento para ignorar ruído de baixa frequência abaixo do corte estipulado
            I_espectral(f(idx_band) < f_corte) = 0; 
            
            % Integração somando a energia dos bins (multiplicando pelo df)
            I_1oct(band) = sum(I_espectral) * df;
        else
            I_1oct(band) = I0;
        end
    end
    
    % Cálculo do Nível de Potência da Sonda em 1 Oitava
    W_1oct = abs(I_1oct) * S;
    Lw_sonda_1oct = 10*log10(W_1oct / 1e-12);
    
    % ------------------------------------------------------------
    % 3. Plotagem Corrigida (Figura 11)
    % ------------------------------------------------------------
    figure(11);
    clf;
    hold on;
    
    % Desenhar as bandas reais (linhas horizontais de f_min a f_max)
    for i = 1:n_bands_1oct
        % Plot Pressão de Referência (Vermelho)
        plot([f_min_1oct(i), f_max_1oct(i)], [Lw_dB(i), Lw_dB(i)], 'r', 'LineWidth', 2.5);
        plot(f_centre_1oct(i), Lw_dB(i), 'ro', 'MarkerSize', 6, 'MarkerFaceColor', 'r');
        
        % Plot Sonda (Azul)
        plot([f_min_1oct(i), f_max_1oct(i)], [Lw_sonda_1oct(i), Lw_sonda_1oct(i)], 'b', 'LineWidth', 2.5);
        plot(f_centre_1oct(i), Lw_sonda_1oct(i), 'bs', 'MarkerSize', 6, 'MarkerFaceColor', 'b');
    end
    
    grid on;
    set(gca, 'XScale', 'log'); % Escala logarítmica
    
    xlabel('Frequency [Hz]', 'FontSize', 14);
    ylabel('Sound Power Level L_w [dB]', 'FontSize', 14);
    title('Sound Power comparison in Octave Band: Sound Intensity Probe vs Reference Sound Pressure', 'FontSize', 12);
    
    h1 = plot(NaN, NaN, 'b-', 'LineWidth', 2);
    h2 = plot(NaN, NaN, 'r-', 'LineWidth', 2);
    legend([h1, h2], 'Probe (PCB microphones, Fahy method)', 'Sound Pressure (Reference mic / ISO 3744)', 'Location', 'best', 'FontSize', 14);
    
    xlim([40 12000]); 
    ylim([0 110]);
    
    xticks(f_centre_1oct);
    xticklabels({'63','125','250','500','1k','2k','4k','8k'});
    hold off;
 
    %Para graves: diferença de pressão entre microfones pequenos é menor → mais sensível a ruído elétrico ou ambiental.
    %Para agudos: microfones muito próximos podem gerar aliasing na detecção de diferença de pressão se o sistema não tiver largura de banda suficiente.
    %Maior d → maior chance de interferências de fases múltiplas (reflexões do ambiente) afetarem a leitura.
    %Menor d → reduz efeito de reverberação, mas mede uma diferença de pressão muito pequena, tornando a intensidade instável.
    %Diferenças de fase entre microfones aumentam com d!!!!!!!

    %desvio correções: (a janela e welch resolve quase tudo)
    %Interpolação espectral (Zero-padding)  
    %investigar distorção harmonica total
    %janela com sidelobes menores, como Blackman-Harris ou Kaiser
    %ISO 9614 exige janelas com energia corretamente ponderada para estimativa
    %espectral = ver se bate  
    