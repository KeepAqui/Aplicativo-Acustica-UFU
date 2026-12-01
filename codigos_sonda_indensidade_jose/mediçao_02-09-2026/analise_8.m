%ANALISE_8 comparaçao com filtro de 1/3 de oitava 04 / 09

clear all
close all
clc

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%           Parâmetros de aquisição, experimento e arquivo
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% sensibilidade dos microfones e canais: do sistema de medição completo, linear em V/Pa, não dB 
sensibilidade1 = 19.9549; 
sensibilidade2 = 21.6398; 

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
p1 = A(:,2) * sensibilidade1; 
p2 = B(:,2) * sensibilidade2;
p1s = As(:,2) * sensibilidade1;
p2s = Bs(:,2) * sensibilidade2;

% Parametros principais do experimento
d     = 0.01;      % mic spacing [m] 
fs    = 2^14;      % acquisition sample rate [Hz] 
rho   = 1.225;     % air density [kg/m³]
c     = 343;       % speed of sound [m/s]
I0    = 1e-12;     % reference intensity [W/m²]
P0    = 20e-6;     % reference pressure [Pa]
NFFT_C =  2^12  ;  % FFT window size — MUST be power of 2

tempo=A(:,1);      % vetor de tempo

n=length(p1);        % determina o df
df=fs/n;             % resolução em frequência  
f=0:df:((n/2)-1)*df; % vetor das frequências

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%                  Plot no tempo
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

figure(1)
subplot(6,1,1)
plot(tempo,p1)
xlabel(' Tempo  [s]')
ylabel(' Amplitude [Pa]') 
title('Sinal do Canal 1')
grid 
subplot(6,1,2)
plot(tempo,p2)
xlabel(' Tempo  [s]')
ylabel(' Amplitude [Pa]')
title('Sinal do Canal 2')
grid 
subplot (6,1,3)
plot(tempo,p1)
hold on
plot(tempo,p2)
xlabel(' Tempo  [s]')
ylabel(' Amplitude [Pa]')
title ('Sinais Canal 1 e Canal 2')
grid
subplot(6,1,4)
plot(tempo,p1s)
xlabel(' Tempo  [s]')
ylabel(' Amplitude [Pa]')
title('Sinal do Canal 1 SWAP')
grid 
subplot(6,1,5)
plot(tempo,p2s)
xlabel(' Tempo  [s]')
ylabel(' Amplitude [Pa]')
title('Sinal do Canal 2 SWAP')
grid
subplot (6,1,6)
plot(tempo,p1s)
hold on
plot(tempo,p2s)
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
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

w_C = hanning(NFFT_C);            % Janela de Hanning
w_norm = sum(w_C.^2);             % Normalização da janela
noverlap = floor(NFFT_C / 2);     % Sobreposição (50%)
step = NFFT_C - noverlap;

[G11, G22, G12, n_seg1] = welch_cruzado(p1, p2, NFFT_C, w_C, step);

fator_escala = 2 / (fs * w_norm);

G11 = (G11 / n_seg1) * fator_escala;
G22 = (G22 / n_seg1) * fator_escala;
G12 = (G12 / n_seg1) * fator_escala;

%Vetor de frequências sobrescrito por Welch
df = fs/NFFT_C;
f = (0:NFFT_C/2 - 1)' * df;

[G11s, G22s, G12s, n_seg2] = welch_cruzado(p1s, p2s, NFFT_C, w_C, step);

G11s = (G11s / n_seg2) * fator_escala;
G22s = (G22s / n_seg2) * fator_escala;
G12s = (G12s / n_seg2) * fator_escala;

%%%%%%%%%%%% Correção do espectro: swapping
G11_corr = (G11 + G11s) / 2;
G22_corr = (G22 + G22s) / 2;
G12_corr = (G12 + G12s) / 2;  

mag_g12_corr = abs(G12_corr);
fase_g12_corr = angle(G12_corr) * 180 / pi;

coe_1 = abs(G12).^2 ./ (G11 .* G22);    
coe_s = abs(G12s).^2 ./ (G11s .* G22s); 
coe_corr = (coe_1 + coe_s) / 2;         

H1 = G12_corr ./ G11_corr;                 
H2 = G22_corr ./ conj(G12_corr);           

mag_H1 = abs(H1);
mag_H2 = abs(H2);

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%Intensidade pelo método de Fahy 
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

f_use = f;
f_use(1) = eps; 
I = (1 ./ (rho * d * 2 * pi .* f_use)) .* imag(G12_corr);
f_corte = 15; % Hz
I(f < f_corte) = I0; 
I_bin = I * df; 

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%       Limites de validade ISO 9614-1
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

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
    f_min_ISO = NaN;
    f_max_ISO = NaN;
end
    
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%    1. Filtragem por Integração de FFT (Método Original)
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
f_centre = [20, 25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, ...
            500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, ...
            6300, 8000];

f_min = f_centre / (2^(1/6));   
f_max = f_centre * (2^(1/6));   
n_bands = length(f_centre);

G11_oct = zeros(n_bands, 1);
G22_oct = zeros(n_bands, 1);
G12_oct = zeros(n_bands, 1);
I_oct = zeros(n_bands, 1);
coe_oct = zeros(n_bands, 1);

for band = 1:n_bands
    idx_band = find(f >= f_min(band) & f <= f_max(band));
    
    if ~isempty(idx_band)
        G11_oct(band) = sum(G11_corr(idx_band)) * df;
        G22_oct(band) = sum(G22_corr(idx_band)) * df;
        G12_oct(band) = sum(G12_corr(idx_band)) * df;
        
        coe_oct(band) = abs(G12_oct(band))^2 / (G11_oct(band) * G22_oct(band));
        
        if f_centre(band) >= 10 
            I_espectral_banda = (1 ./ (rho * d * 2 * pi .* f(idx_band))) .* imag(G12_corr(idx_band));
            I_espectral_banda(f(idx_band) < f_corte) = 0; 
            I_oct(band) = sum(I_espectral_banda) * df;
        else
            I_oct(band) = I0; 
        end
    else
        G11_oct(band) = 0; G22_oct(band) = 0; G12_oct(band) = 0; coe_oct(band) = 0; I_oct(band) = 0;
    end
end

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%    2. Filtragem Temporal Alternativa (filtro_ter)
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
disp('Calculando método de filtragem temporal (Butterworth)...');

np_filt = 3; % Ordem do filtro temporal
G11_oct_alt = NaN(n_bands, 1);
G22_oct_alt = NaN(n_bands, 1);
coe_oct_alt = NaN(n_bands, 1);
I_oct_alt = NaN(n_bands, 1);

for band = 1:n_bands
    fc = f_centre(band);
    
    % Proteção de Nyquist: o filtro exige que limite superior < fs/2
    if fc * 1.23 < fs/2
        % Filtra os sinais no tempo
        p1_f = filtro_ter(p1, np_filt, fc, fs);
        p2_f = filtro_ter(p2, np_filt, fc, fs);
        p1s_f = filtro_ter(p1s, np_filt, fc, fs);
        p2s_f = filtro_ter(p2s, np_filt, fc, fs);
        
        % Extrai espectro via Welch das séries já filtradas para recuperar G12 e Coerência Fahy
        [G11_f, G22_f, G12_f, n1_f] = welch_cruzado(p1_f, p2_f, NFFT_C, w_C, step);
        [G11s_f, G22s_f, G12s_f, n2_f] = welch_cruzado(p1s_f, p2s_f, NFFT_C, w_C, step);
        
        % Escala
        G11_f = (G11_f / n1_f) * fator_escala; G22_f = (G22_f / n1_f) * fator_escala; G12_f = (G12_f / n1_f) * fator_escala;
        G11s_f = (G11s_f / n2_f) * fator_escala; G22s_f = (G22s_f / n2_f) * fator_escala; G12s_f = (G12s_f / n2_f) * fator_escala;
        
        % Swap
        G11_corr_f = (G11_f + G11s_f) / 2;
        G22_corr_f = (G22_f + G22s_f) / 2;
        G12_corr_f = (G12_f + G12s_f) / 2;
        
        % Integra em todo o espectro (o sinal já está fatiado na banda pelo butterworth)
        G11_oct_alt(band) = sum(G11_corr_f) * df;
        G22_oct_alt(band) = sum(G22_corr_f) * df;
        G12_oct_alt_val = sum(G12_corr_f) * df;
        
        coe_oct_alt(band) = abs(G12_oct_alt_val)^2 / (G11_oct_alt(band) * G22_oct_alt(band));
        
        % Intensidade
        I_espectral_f = (1 ./ (rho * d * 2 * pi .* f_use)) .* imag(G12_corr_f);
        I_espectral_f(f_use < f_corte) = 0; 
        I_oct_alt(band) = sum(I_espectral_f) * df;
    end
end

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%       Gráficos comparativos - Figura 9
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

figure (9)
subplot(3,1,1)
semilogx(f_centre, 10*log10(G11_oct / (P0^2)), 'o-', 'LineWidth', 2, 'Color', [0 0.6 0])
hold on
semilogx(f_centre, 10*log10(G11_oct_alt / (P0^2)), 'd--', 'LineWidth', 1.5, 'Color', [0 0.4 0.9])
ylim_current = ylim;
xline(f_min_ISO, '--r', 'LineWidth', 1.5, 'Label', sprintf('f_{min} = %.0f Hz', f_min_ISO))
xline(f_max_ISO, '--r', 'LineWidth', 1.5, 'Label', sprintf('f_{max} = %.0f Hz', f_max_ISO))
x_fill = [f_min_ISO, f_max_ISO, f_max_ISO, f_min_ISO];
y_fill = [ylim_current(1), ylim_current(1), ylim_current(2), ylim_current(2)];
patch(x_fill, y_fill, [0.8 0.8 0.8], 'FaceAlpha', 0.3, 'EdgeColor', 'none')
hold off
xlabel('Frequência central [Hz]')
ylabel('Nível de pressão [dB]')
title('Espectro 1/3 de oitava - Canal 1')
legend('FFT Bin Integration (Original)', 'Time-domain Filter (New)', 'Location', 'best')
grid on
xlim([20, 8192])

subplot(3,1,2)
semilogx(f_centre, 10*log10(G22_oct / (P0^2)), 's-', 'LineWidth', 2, 'Color', [0 0.6 0])
hold on
semilogx(f_centre, 10*log10(G22_oct_alt / (P0^2)), 'd--', 'LineWidth', 1.5, 'Color', [0 0.4 0.9])
ylim_current = ylim;
xline(f_min_ISO, '--r', 'LineWidth', 1.5)
xline(f_max_ISO, '--r', 'LineWidth', 1.5)
patch(x_fill, y_fill, [0.8 0.8 0.8], 'FaceAlpha', 0.3, 'EdgeColor', 'none')
hold off
xlabel('Frequência central [Hz]')
ylabel('Nível de pressão [dB]')
title('Espectro 1/3 de oitava - Canal 2')
legend('FFT Bin Integration (Original)', 'Time-domain Filter (New)', 'Location', 'best')
grid on
xlim([20, 8192])

subplot(3,1,3)
semilogx(f_centre, coe_oct, '^-', 'LineWidth', 2, 'Color', [0 0.6 0])
hold on
semilogx(f_centre, coe_oct_alt, 'd--', 'LineWidth', 1.5, 'Color', [0 0.4 0.9])
ylim_current = ylim;
y_fill = [ylim_current(1), ylim_current(1), ylim_current(2), ylim_current(2)];
patch(x_fill, y_fill, [0.7 0.9 0.7], 'FaceAlpha', 0.3, 'EdgeColor', 'none')
xline(f_min_ISO, '--r', 'LineWidth', 1.5)
xline(f_max_ISO, '--r', 'LineWidth', 1.5)
yline(0.95, '-k', 'LineWidth', 1, 'Label', '\gamma^2 = 0.95')
hold off
xlabel('Frequência central [Hz]')
ylabel('Coerência')
title('Coerência por banda de 1/3 de oitava')
grid on
xlim([20, 8192])
ylim([0, 1.05])
legend('FFT Integration', 'Time-domain Filter', 'Valid ISO Zone', 'Location', 'best')

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%       Gráficos comparativos - Figura 10
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

figure(10)
semilogx(f_centre, 10*log10(abs(I_oct) / I0), 'd-', 'LineWidth', 2, 'Color', [0 0.6 0])
hold on
semilogx(f_centre, 10*log10(abs(I_oct_alt) / I0), 's--', 'LineWidth', 1.5, 'Color', [0 0.4 0.9])
xlabel('Frequency [Hz]')
ylabel('Intensity [dB]')
title('Sound Intensity Comparison: Frequency bins vs Time-domain Filtering')
legend('FFT Bin Integration (Original)', 'Time-domain Butterworth Filter (New)', 'Location', 'best')
grid on
xlim([20, 8192])

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% FUNÇÕES AUXILIARES
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

function [pf] = filtro_ter(sc, np, f_c, fs)
    ftype = 'bandpass';
    [B A] = butter(np, f_c * [.77 1.23] .* 2 ./ fs, ftype);
    pf = filter(B, A, sc);
end

function [G11,G22,G12,n_seg] = welch_cruzado(p1,p2,NFFT,w,step)
    G11 = zeros(NFFT/2,1); G22 = zeros(NFFT/2,1); G12 = zeros(NFFT/2,1);
    n_seg = 0; 
    for k = 1:step:(length(p1)-NFFT+1)
        idx = k:(k+NFFT-1);
        x1 = (p1(idx)-mean(p1(idx))) .* w; 
        x2 = (p2(idx)-mean(p2(idx))) .* w; 
        X1 = fft(x1,NFFT); X1 = X1(1:NFFT/2);
        X2 = fft(x2,NFFT); X2 = X2(1:NFFT/2);
        G11 = G11 + X1.*conj(X1);
        G22 = G22 + X2.*conj(X2);
        G12 = G12 + X1.*conj(X2);
        n_seg = n_seg + 1;
    end
end