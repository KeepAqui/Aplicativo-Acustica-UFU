% 1. Defina a taxa de amostragem e a duração
fs = 44100;         
duracao = 60;       % Alterado para 10 segundos
N = fs * duracao;   % Número total de amostras

% 2. Gere o ruído rosa mono
y = pinknoise(N);

% 3. Salve o áudio em um arquivo .wav
audiowrite('pink_matlab.wav', y, fs);