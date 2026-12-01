clc;
clear all;
close all; % Fecha janelas antigas para não confundir

A = 1;
f = 440;           % Hz
c = 343;           % velocidade do som (m/s)
lambda = c/f;
k = 2*pi/lambda;
omega = 2*pi*f;

% Equação da onda com decaimento exponencial
%onda = @(x,t) exp(-0.3*x).*sin(k*x - omega*t) + exp(-0.8*x)*0.5*A*sin(k*x - omega*t) + exp(-0.2*x).*sin(k*x - 2*omega*t);
onda = @(x,t) exp(-0.3*x).*sin(k*x - omega*t) + exp(-0.8*x)*0.5*A*sin(k*x - omega*t) + exp(-0.2*x).*sin(k*x - 0.82*omega*t) + exp(-0.3*x).*sin(k*x - 2*omega*t) + exp(-0.8*x)*0.5*A*sin(k*x - 2*omega*t) + exp(-0.2*x).*sin(k*x - 2*0.82*omega*t);


x = linspace(0,2*lambda,300);
t = linspace(0,2/f,300);
[X,T] = meshgrid(x,t);
P = onda(X,T);

% CORREÇÃO 1: Criar uma figura exclusiva para o plot 3D
figure(1);
surf(X,T,P)
xlabel('Posição (m)')
ylabel('Tempo (s)')
zlabel('Pressão')
title('Propagação da Onda no Tempo e Espaço')
shading interp

%%%%%%%%%% Discretizando a onda %%%%%%%%
dur = 4;
% CORREÇÃO 2: Usar uma frequência de amostragem padrão de áudio
fs = 44100; 
N = fs*dur;
audio = zeros(N,1);
v = 10;   % m/s

for n = 1:N
    t = (n-1)/fs;
    x = v*t;              % posição do microfone
    audio(n) = onda(x,t);
end

% CORREÇÃO 3: Normalizar o áudio entre -1 e 1 para poder ouvir o decaimento
audio_norm = audio / max(abs(audio));
sound(audio_norm, fs);

%%%%%%%%%% Passando para o Domínio da Frequência %%%%%%%%
N_audio = length(audio);
Y = fft(audio);
% Criando o eixo de frequências (apenas a metade positiva)
f_axis = (0:(N_audio/2)) * (fs / N_audio);
% Calculando a magnitude normalizada
P2 = abs(Y/N_audio);
P1 = P2(1:length(f_axis));
P1(2:end-1) = 2*P1(2:end-1); % Ajuste de amplitude
Pref = 1;

% Plotando o espectro
figure(2); % Mudamos para a Figura 2
plot(f_axis, 20*log10(P1/Pref), 'LineWidth', 1.5)
xlabel('Frequência (Hz)')
ylabel('|P(f)| (dB)')
title('Espectro do Sinal Captado (Doppler)')
xlim([0 1000])
grid on

%%%%%%%%%% Espectro janelado (Hanning) %%%%%%%%
w = hanning(length(audio));
audio_janelado = audio .* w;
Y_jan = fft(audio_janelado);
Pn2 = abs(Y_jan/N_audio);
Pn1 = Pn2(1:length(f_axis));
Pn1(2:end-1) = 2*Pn1(2:end-1); 

figure(3);
plot(f_axis, 20*log10(Pn1/Pref), 'LineWidth', 1.5)
xlabel('Frequência (Hz)')
ylabel('|P(f)| (dB)')
title('Espectro do Sinal (Janela Hanning)')
xlim([0 1000])
grid on

%%%%%%%%%% Método de Welch %%%%%%%%
figure(4);
% Tamanho da janela e sobreposição (overlap)
window_length = 2^15;
overlap = 0;%window_length *10;
[Pxx_welch, f_welch] = pwelch(audio, hanning(window_length), overlap, window_length, fs);

plot(f_welch, 10*log10(Pxx_welch), 'LineWidth', 1.5)
xlabel('Frequência (Hz)')
ylabel('Densidade de Potência (dB/Hz)')
title('Espectro de Frequência - Método de Welch')
xlim([0 1000])
grid on

%%%%%%%%%% Filtro de 1/3 de Oitava %%%%%%%%
% Nota: A função poctave requer o Audio Toolbox
figure(5);
try
    [P_oct, f_oct] = poctave(audio, fs, 'BandsPerOctave', 3);
    
    % Para 1/3 de oitava, o ideal é visualizar com gráfico de barras
    bar(f_oct, 10*log10(P_oct));
    set(gca, 'XScale', 'log'); % Escala logarítmica no eixo X é padrão para oitavas
    xlabel('Frequência Central (Hz)')
    ylabel('Potência (dB)')
    title('Análise em Bandas de 1/3 de Oitava')
    grid on
    % Ajustando os limites de visualização para focar no somatório perto de 440Hz
    xlim([100 2000])
catch
    disp('Aviso: O gráfico de 1/3 de oitava não pôde ser gerado porque você não possui o Audio Toolbox instalado.')
end