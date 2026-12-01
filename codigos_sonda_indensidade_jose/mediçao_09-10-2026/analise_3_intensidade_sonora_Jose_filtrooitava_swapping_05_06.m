%ANALISE_1 29/03

clear all
close all
clc
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%           Parâmetros de aquisição e arquivo
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

%sensibilidade=[20.33 21.98];  % sensibilidade dos microfones e canais: do sistema de medição completo, linear em V/Pa, não dB
S_lin_1 = 20.33 / 1000; % Converte mV/Pa para V/Pa
S_lin_2 = 21.98 / 1000;

% Carregando os arquivos de pressão sonora x tempo

load sinal_tempo_canal_1.txt ;
load sinal_tempo_canal_2.txt ;

 
%% Segunda medida com microfones trocadas swapping
load sinal_tempo_canal_1_trocado.txt  ; % (94db)
load sinal_tempo_canal_2_trocado.txt  ;

A = sinal_tempo_canal_1;
B = sinal_tempo_canal_2;

As = sinal_tempo_canal_1_trocado;
Bs = sinal_tempo_canal_2_trocado;


Vrms = rms(A(:,2))
Prms = Vrms/S_lin_1
Lp = 20*log10(Prms/20e-6)


% p1=A(:,2).*sensibilidade(1); % sinal do microfone de canal 1L
% p2=B(:,2).*sensibilidade(2); % sinal do microfone de canal 2R
% 
% p1s=As(:,2).*sensibilidade(1); % sinal do microfone deo canal 2L
% p2s=Bs(:,2).*sensibilidade(2); % sinal do microfone de canal 1R

p1 = A(:,2) / S_lin_1; % Divide Volts por V/Pa para obter Pascals
p2 = B(:,2) / S_lin_2;
p1s = As(:,2) / S_lin_1;
p2s = Bs(:,2) / S_lin_2;


% EXPERIMENT PARAMETERS — change these for each measurement
d     = 0.01;    % mic spacing [m]  ← MEASURE ACCURATELY
fs    = 2^14;    % acquisition sample rate [Hz]
rho   = 1.225;   % air density [kg/m³]
c     = 343;     % speed of sound [m/s]
I0    = 1e-12;   % reference intensity [W/m²]
P0    = 20e-6;   % reference pressure [Pa]
NFFT_C = 2^13;   % FFT window size — MUST be power of 2

tempo=A(:,1);                % vetor de tempo

% deve ser a mesma utilizada na aquisição dos sinais
%obs: experimentar fs = 44.1kHz e observar o efeito no janelamento e no
%range

n=length(p1);        % determina o df
df=fs/n;             % resolução em frequência  
f=0:df:((n/2)-1)*df; % vetor das frequências
f=f';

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
%Janela et Welch   MEdida 1
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

w_C = hanning(NFFT_C);            % Janela de Hanning
w_norm = sum(w_C.^2);             % Normalização da janela
noverlap = floor(NFFT_C / 2);     % Sobreposição (50%)
step = NFFT_C - noverlap;

%Prealocação
G11 = zeros(NFFT_C/2,1);
G22 = zeros(NFFT_C/2,1);
G12 = zeros(NFFT_C/2,1);
n_seg = 0; % contador de segmentos

for k = 1:step:(length(p1)-NFFT_C+1)
    %Índices do segmento atual
    idx = k:(k+NFFT_C-1);

    %Janela atual dos sinais
    x1 = p1(idx) - mean(p1(idx)); % remove DC por janela
    x2 = p2(idx) - mean(p2(idx)); % idem

    %Aplica janela Hanning
    x1 = x1 .* w_C;
    x2 = x2 .* w_C;

    %FFT
    X1 = fft(x1, NFFT_C);
    X2 = fft(x2, NFFT_C);

    %Só usamos a metade positiva
    X1 = X1(1:NFFT_C/2);
    X2 = X2(1:NFFT_C/2);

    %Espectros de potência e cruzado
    G11 = G11 + (X1 .* conj(X1));
    G22 = G22 + (X2 .* conj(X2));
    G12 = G12 + (X1 .* conj(X2));

    n_seg = n_seg + 1;
end

% Média espectral convertida para Densidade Espectral de Potência (Pa²/Hz)
% O fator 2 recupera a energia da metade negativa da FFT descartada.
% w_norm (sum(w^2)) junto com fs garante a unidade Pa²/Hz.
fator_escala = 2 / (fs * w_norm);

G11 = (G11 / n_seg) * fator_escala;
G22 = (G22 / n_seg) * fator_escala;
G12 = (G12 / n_seg) * fator_escala;

%Vetor de frequências
df = fs/NFFT_C;
f = (0:NFFT_C/2 - 1)' * df;

%Cálculo de coerência e magnitude/fase
coe = abs(G12).^2 ./ (G11 .* G22);  % coerência: relação causal entre os sinais, quanto mais em fase, mais perto de 1
mag_g12 = abs(G12);
fase_g12 = angle(G12) * 180 / pi;




%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%Cálculo da média espectral pelo método de Welch
%Janela du Welch  Medida 2 (ou swapping)
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%


%Prealocação
G11s = zeros(NFFT_C/2,1);
G22s = zeros(NFFT_C/2,1);
G12s = zeros(NFFT_C/2,1);
n_seg = 0; % contador de segmentos

for k = 1:step:(length(p1s)-NFFT_C+1)
    %Índices do segmento atual
    idx = k:(k+NFFT_C-1);

    %Janela atual dos sinais
    x1 = p1s(idx) - mean(p1s(idx)); % remove DC por janela
    x2 = p2s(idx) - mean(p2s(idx)); % idem

    %Aplica janela Hanning
    x1 = x1 .* w_C;
    x2 = x2 .* w_C;

    %FFT
    X1 = fft(x1, NFFT_C);
    X2 = fft(x2, NFFT_C);

    %Só usamos a metade positiva
    X1 = X1(1:NFFT_C/2);
    X2 = X2(1:NFFT_C/2);

    %Espectros de potência e cruzado
    G11s = G11s + (X1 .* conj(X1));
    G22s = G22s + (X2 .* conj(X2));
    G12s = G12s + (X1 .* conj(X2));

    n_seg = n_seg + 1;
end

% Média espectral convertida para Densidade Espectral de Potência (Pa²/Hz)
G11s = (G11s / n_seg) * fator_escala;
G22s = (G22s / n_seg) * fator_escala;
G12s = (G12s / n_seg) * fator_escala;

%Vetor de frequências
% o mesmo do sem swapping

%Cálculo de coerência e magnitude/fase
coe = abs(G12s).^2 ./ (G11s .* G22s);  % coerência: relação causal entre os sinais, quanto mais em fase, mais perto de 1
mag_g12s = abs(G12s);
fase_g12s = angle(G12s) * 180 / pi;

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%5
%%%%%%%%%%%% Correção do espectro: swapping


G11_corr = (G11 + G11s) / 2;
G22_corr = (G22 + G22s) / 2;
G12_corr = (G12 + G12s) / 2;  % média das densidades não subtração... comparar com chung

mag_g12_corr = abs(G12_corr);
fase_g12_corr = angle(G12_corr) * 180 / pi;

% A coerência deve refletir a qualidade física do campo sonoro, não o 
% artifício matemático do swapping. Calculamos a média das coerências reais.
coe_1 = abs(G12).^2 ./ (G11 .* G22);    % Coerência da Medida 1
coe_s = abs(G12s).^2 ./ (G11s .* G22s); % Coerência da Medida 2 (swap)

coe_corr = (coe_1 + coe_s) / 2;         % Coerência média representativa


%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% --- CÁLCULOS ADICIONAIS NECESSÁRIOS Para espectro cruzado  ---
H1 = G12_corr ./ G11_corr;                 % Função transferência H1
H2 = G22_corr ./ conj(G12_corr);           % Função transferência H2 (usualmente G22/G21, onde G21 = conj(G12))

% Magnitudes e fases das Funções de Transferência
mag_H1 = abs(H1);
fase_H1 = angle(H1) * (180/pi);
mag_H2 = abs(H2);
fase_H2 = angle(H2) * (180/pi);
% -------------------------------------------------------



%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Construção dos graficos
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%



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
xlabel('Frequência [Hz]')
ylabel('Amplitude [dB]')
title ('Espectro de Frequências do Canal 1 (dB)')
grid on

subplot (2,1,2)
plot(f, 20*log10(sqrt(G22_corr) / P0))
xlabel('Frequência [Hz]')
ylabel('Amplitude [dB]')
title ('Espectro de Frequências do Canal 2 (dB)')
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

xlabel('Frequência [Hz]')
ylabel('Magnitude de G12 [dB]')
title ('Densidade Espectral Cruzada Pura')
grid on

subplot(3,1,2)
plot(f, fase_g12_corr)
xlabel('Frequência [Hz]')
ylabel('Fase de G12 [Graus]')
grid on

subplot(3,1,3)
plot(f, coe_corr, 'g') % Correção
xlabel('Frequência [Hz]')
ylabel('Coerência')
grid on

% --- Figura 6: Função Transferência H1 ---
figure (6)
subplot(2,1,1)
plot(f, 20*log10(mag_H1), 'r') % H1 é adimensional (Pa/Pa), não divide por P0
xlabel('Frequência [Hz]');
ylabel('Magnitude da H1 [dB]')
title ('Função Transferência H1')
grid on

subplot(2,1,2)
plot(f, fase_H1, 'r')
xlabel('Frequência [Hz]')
ylabel('Fase da FT H1 [Graus]')
grid on

% --- Figura 7: Função Transferência H2 ---
figure (7)
subplot(2,1,1)
plot(f, 20*log10(mag_H2), 'r') % H2 também é adimensional
xlabel('Frequência [Hz]')
ylabel('Magnitude da H2 [dB]')
title ('Função Transferência H2')
grid on

subplot(2,1,2)
plot(f, fase_H2, 'r')
xlabel('Frequência [Hz]')
ylabel('Fase da FT H2 [Graus]')
grid on


%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%Intensidade pelo método de Fahy 
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

f_use = f;
f_use(1) = f_use(1) + eps;


%% o erro parece estar no valor das linha abaixo:
I = (1 ./ (rho * d * 2 * pi .* f_use)) .* imag(G12_corr);
%I = (1 ./ (rho * d * 2 * pi .* f_use)) .* imag(G12);  usando a imag(G12),
%sem swapping o resultado dá 81 db no gráfico da figura 8 ( o esperado é
%94db
%usando imag(g12_corr) pra plotar o mesmo gráfico, dá 67db
%o cálculo de filtro (no gráfico 10) também está distorcendo a intensidade final

I_bin = I * df; % Converte Densidade (W/m²/Hz) para Intensidade no bin (W/m²)

%Plot da intensidade
figure (8)
%plot(f, 10*log10(abs(I ./ I0)));
plot(f, 10*log10(abs(I_bin ./ I0)));
xlabel('Frequência [Hz]')
ylabel('Intensidade [dB]')
title('Intensidade por bin de frequência de Fahy com janelamento')
grid on


%implementar f max <=  c/(2d) e  fmin >=  c/(10d)​  com base na norma ISO 9614‑1:1993


%Para graves: diferença de pressão entre microfones pequenos é menor → mais sensível a ruído elétrico ou ambiental.
%Para agudos: microfones muito próximos podem gerar aliasing na detecção de diferença de pressão se o sistema não tiver largura de banda suficiente.

%Maior d → maior chance de interferências de fases múltiplas (reflexões do ambiente) afetarem a leitura.
%Menor d → reduz efeito de reverberação, mas mede uma diferença de pressão muito pequena, tornando a intensidade instável.

%Diferenças de fase entre microfones aumentam com d

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%obs: fazer tabela de variáveis 
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%investigar o leve desvio leve de freq
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%frequencia de 1000Hz pode ser por campo
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%reverberante ou por -3db

%desvio correções:

%Interpolação espectral (Zero-padding)  
%janela com sidelobes menores, como Blackman-Harris ou Kaiser

%ISO 9614 exige janelas com energia corretamente ponderada para estimativa
%espectral.  

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%% 
%       Filtro 1/3 em pós-processamento
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

% === Verificação da resolução ===
disp(['Resolução frequencial FFT : ', num2str(df), ' Hz'])

% Para baixas frequências (< 100 Hz), são necessárias pelo menos 3 linhas FFT por banda
n_raies_31_5Hz = sum(f >= 28 & f <= 35.5);  % banda centrada em 31.5 Hz
disp(['Número de linhas na banda 31.5 Hz : ', num2str(n_raies_31_5Hz)])

if n_raies_31_5Hz < 3
    warning('Resolução FFT insuficiente para baixas frequências! Aumente NFFT')
end

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%    Limites de validade ISO 9614-1
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%


% Cálculo das frequências limites
f_min_ISO = c / (10 * d);   % frequência mínima válida
f_max_ISO = c / (2 * d);    % frequência máxima válida

disp('========================================')
disp('Limites de validade ISO 9614-1:1993')
disp(['Distância entre microfones (d) = ', num2str(d*1000), ' mm'])
disp(['Velocidade do som (c) = ', num2str(c), ' m/s'])
disp(['→ f_min válida = ', num2str(f_min_ISO), ' Hz'])
disp(['→ f_max válida = ', num2str(f_max_ISO), ' Hz'])
disp('========================================')


%%%%%%%%%%%%%%
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%    Filtragem por bandas de 1/3 de oitava
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

% === 1. Definição das frequências centrais 1/3 de oitava (norma CEI 61260) ===
f_ref = 1000;  % frequência de referência
bands_1_3 = 1/3;  % terço de oitava

% Geração das frequências centrais de 20 Hz a 20 kHz
f_centre = [20, 25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, ...
            500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, ...
            6300, 8000, 10000, 12500, 16000, 20000];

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
        coe_oct(band) = mean(coe_corr(idx_band));
        
        % Intensidade por banda (método de Fahy)
        f_centre_band = f_centre(band);
        if f_centre_band > 0
            % 1. Calcula o espectro de intensidade apenas nos bins desta banda
            I_espectral_banda = (1 ./ (rho * d * 2 * pi .* f(idx_band))) .* imag(G12_corr(idx_band));
            
            % 2. Integra a intensidade na banda multiplicando por df
            I_oct(band) = sum(I_espectral_banda) * df;
        end
    else
        G11_oct(band) = 0;
        G22_oct(band) = 0;
        G12_oct(band) = 0;
        coe_oct(band) = 0;
        I_oct(band) = 0;
    end
end

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%    Gráficos modificados com bandas de 1/3 de oitava e limites ISO 9614-1
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

figure(9)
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
xlim([20, 20000])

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
xlim([20, 20000])


subplot(3,1,3)

semilogx(f_centre, coe_oct, '^-', 'LineWidth', 2, 'Color', [0 0.6 0])
hold on
% Recuperação dos limites Y
ylim_current = ylim;
% Zona de validade ISO
x_fill = [f_min_ISO, f_max_ISO, f_max_ISO, f_min_ISO];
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
xlim([20, 20000])
ylim([0, 1.05])
legend('Coerência medida', 'Zona válida ISO', 'Coerência γ² maior que 0.95', 'Location', 'southeast')


%%%%%%%%%%

figure(10)
semilogx(f_centre, 10*log10(abs(I_oct) / I0), 'd-', 'LineWidth', 2, 'Color', [0 0.6 0])
hold on
% Recuperação dos limites Y
ylim_current = ylim;
% Linhas de validade
line([f_min_ISO f_min_ISO], [ylim_current(1) ylim_current(2)], 'Color', 'r', 'LineStyle', '--', 'LineWidth', 1.5)
line([f_max_ISO f_max_ISO], [ylim_current(1) ylim_current(2)], 'Color', 'r', 'LineStyle', '--', 'LineWidth', 1.5)
% Texto explicativo
text(f_min_ISO * 1.2, max(10*log10(abs(I_oct)/I0)) - 5, ...
     sprintf('Região válida\nISO 9614\n%.0f Hz → %.0f Hz', f_min_ISO, f_max_ISO), ...
     'FontSize', 9, 'BackgroundColor', 'w')
hold off
xlabel('Frequência central [Hz]')
ylabel('Intensidade [dB]')
title('Intensidade por bandas de 1/3 de oitava (Método de Fahy)')
grid on
xlim([20, 20000])