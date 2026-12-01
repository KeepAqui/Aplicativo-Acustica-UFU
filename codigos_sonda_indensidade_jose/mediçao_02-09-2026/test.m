    A = 1;
f = 440;          % Hz
c = 343;           % velocidade do som (m/s)

lambda = c/f;
k = 2*pi/lambda;
omega = 2*pi*f;

% onda = @(x,t) 0.5*A*sin(k*x - omega*t)  -0.2*A*cos(2*k*x - omega*t);
% onda = @(x,t) exp(-0.3*x).*sin(k*x - omega*t) + exp(-0.8*x)*0.5*A*sin(k*x - omega*t);

onda = @(x,t) exp(-0.3*x).*sin(k*x - omega*t) + exp(-0.8*x)*0.5*A*sin(k*x - omega*t) + exp(-0.2*x).*sin(k*x - 0.82*omega*t);

x = linspace(0,2*lambda,300);
t = linspace(0,2/f,300);

[X,T] = meshgrid(x,t);

P = onda(X,T);


surf(X,T,P)
xlabel('Posição (m)')
ylabel('Tempo (s)')
zlabel('Pressão')
shading interp


%%%%%%%%%% discretizando a onda %%%%%%%%


dur = 4;
fs = 4100; 

N = fs*dur;
audio = zeros(N,1);

v = 10;   % m/s

for n = 1:N
    t = (n-1)/fs;
    x = v*t;              % posição do microfone
    audio(n) = onda(x,t);
end

sound(audio,fs)

%%%%%%%%%% Passando para o Domínio da Frequência %%%%%%%%
N_audio = length(audio);
Y = fft(audio);

% Criando o eixo de frequências (apenas a metade positiva)
f_axis = (0:(N_audio/2)) * (fs / N_audio);

% Calculando a magnitude normalizada
P2 = abs(Y/N_audio);
P1 = P2(1:length(f_axis));
P1(2:end-1) = 2*P1(2:end-1); % Ajuste de amplitude para espectro unilateral

Pref = 1;

% Plotando o espectro
figure (1);
plot(f_axis, 20*log10(P1/Pref), 'LineWidth', 1.5)
xlabel('Frequência (Hz)')
ylabel('|P(f)|')
title('Espectro de Frequência do Sinal Captado (Efeito Doppler)')
xlim([0 1000]) % Limitando o zoom para ver melhor perto de 440 Hz
grid on




%%%%%%%%%% Plotando e criando o espectro janelado %%%%%%%%


w = hanning(length(audio));
audio_janelado = audio .* w;


%%%%%%%%%% Passando para o Domínio da Frequência %%%%%%%%
N_audio_janelado = length(audio_janelado);
Y = fft(audio_janelado);

% Criando o eixo de frequências (apenas a metade positiva)
f_axis = (0:(N_audio_janelado/2)) * (fs / N_audio_janelado);

% Calculando a magnitude normalizada
Pn2 = abs(Y/N_audio_janelado);
Pn1 = Pn2(1:length(f_axis));
Pn1(2:end-1) = 2*Pn1(2:end-1); % Ajuste de amplitude para espectro unilateral


figure (2);
plot(f_axis, 20*log10(Pn1/Pref), 'LineWidth', 1.5)
xlabel('Frequência (Hz)')
ylabel('|P(f)|')
title('Espectro de Frequência do Sinal Captado (Efeito Doppler) janelado en hanning')
xlim([0 1000]) % Limitando o zoom para ver melhor perto de 440 Hz
grid on