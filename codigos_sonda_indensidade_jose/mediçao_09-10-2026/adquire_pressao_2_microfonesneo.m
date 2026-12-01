clear; close all; clc

time = [];
sinal = [];
global time sinal

%daq.getDevices   % colocar no prompt de comando para buscar o nome da placa de aquisição

fs=2^14;     % frequência de aquisição: 16384 Hz
n=20*fs;     % determina o df, o multiplicador de fs é o tempo em segundos

% aquisicao dos sinais
s = daq.createSession ('ni');
s.addAnalogInputChannel('Dev1',0, 'Voltage');
s.addAnalogInputChannel('Dev1',2, 'Voltage');
% s.addAnalogInputChannel('Dev3',2, 'Voltage');
% s.addAnalogInputChannel('Dev3',3, 'Voltage');
s.Rate=fs;
fs=s.Rate;
T=n/fs;
dt=T/n;
df=fs/n;
s.DurationInSeconds=T;
s.NumberOfScans=n;

% s.IsNotifyWhenDataAvailableExceedsAuto=false;
% s.IsNotifyWhenScansQueuedBelowAuto=false;
% s.ExternalTriggerTimeout=100;
% s.NotifyWhenScansQueuedBelow=n;
s.NotifyWhenDataAvailableExceeds=n;

na=1; % número de médias

for j=1:na

canal1=zeros(n,1);
canal2=zeros(n,1);
media=j
lh = s.addlistener('DataAvailable', @plotData);
s.prepare
s.startBackground();
s.wait()
delete(lh)

if isempty(sinal)
    error('Nenhum dado foi adquirido.');
end

posicao=1;
tamanho=length(sinal(posicao:end,1));
canal1(1:tamanho)=sinal(posicao:end,1);
canal2(1:tamanho)=sinal(posicao:end,2);

canal1 = canal1-mean(canal1);
canal2 = canal2-mean(canal2);

t=time;
tempo=0:dt:(n-1)*dt;

figure(1)
subplot(3,1,1)
plot(tempo,canal1)
xlabel(' Tempo  [s]')
ylabel(' Amplitude [V]') 
title('Sinal do Canal 1')
grid 
subplot(3,1,2)
plot(tempo,canal2)
xlabel(' Tempo  [sec]')
ylabel(' Amplitude [V]')
title('Sinal do Canal 2')
grid 
subplot (3,1,3)
plot(tempo,canal1)
hold on
plot(tempo,canal2)
xlabel(' Tempo  [sec]')
ylabel(' Amplitude [V]')
title ('Sinais Canal 1 e Canal 2')
grid

end

final_t1=[tempo' canal1];
save Ruido_Rosa_CampoAberto_aq1_48mm_ch1semsps.txt final_t1 -ASCII
%template oXX.txt final_t1 -ASCII

final_t2=[tempo'  canal2];
save Ruido_Rosa_CampoAberto_aq1_48mm_ch2semsps.txt final_t2 -ASCII

%1002 mm

%Ruido_Rosa_CampoReverberante_aq1_spacB_c1s
%Ruido_Rosa_CampoReverberante_aq1_spacB_c2s
