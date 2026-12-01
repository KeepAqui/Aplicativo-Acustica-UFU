clear all
close all
clc

global time sinal

%daq.getDevices 

fs=2^14; %frequencia de aquisicao
n=10*fs;  %determina o df

%aquisicao dos sinais
s = daq.createSession ('ni');
s.addAnalogInputChannel('Dev1', 1, 'Voltage');
% s.addAnalogInputChannel('Dev2',1, 'IEPE');
% s.addAnalogInputChannel('Dev5',2, 'Voltage');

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

na=1; %nro de medias

for j=1:na,

canal1=zeros(n,1);
% canal2=canal1;
media=j
lh = s.addlistener('DataAvailable', @plotData);
s.prepare
s.startBackground();
s.wait()
delete(lh)

%usar sensibilidade=1 para a medição com o calibrador, ou fc caso tenha usado o programa de calibração
sensibilidade=[1]; 
% count=0;
% for i=1:n
%     if count==0
%         if sinal(i,1)<-0.1
%             posicao=i;
%             count=count+1;
%         end
%     end
% end

posicao=1;
tamanho=length(sinal(posicao:end,1));
canal1(1:tamanho)=sinal(posicao:end,1).*sensibilidade(1);
% canal2(1:tamanho)=sinal(posicao:end,2)./sensibilidade(2);
% canal3(1:tamanho)=sinal(posicao:end,3)./sensibilidade(3);
% canal1=canal1-mean(canal1);
% canal2=canal2-mean(canal2);
clear posicao

t=time;
n=length(canal1);
tempo=0:dt:(n-1)*dt;
frequencia=0:df:(n-1)*df;   %vetor das frequencias

% Cálculo das Transformadas de Fourier
if j==1
    gff =zeros(n,1);         %inicializa vetores
%    gaa =gff;                %inicializa vetores
%    gfa =gaa;                %inicializa vetores
%    h= gfa;                  %inicializa vetores
%    h2= gfa;                 %inicializa vetores
%    gaf= gfa;                %inicializa vetores
end

P=fft(canal1)*(2/n); % Cálculo das Transformadas de Fourier
% A=fft(canal2)*(2/n);
gff=gff+conj(P).*P; % soma dos espectros da força
% gaa=gaa+conj(A).*A; % soma dos espectros da aceleração
% gfa=gfa+conj(F).*A; % soma dos espectros cruzados
% gaf=gaf+conj(A).*F; % soma dos espectros cruzados

y = fft(canal1)./numel(canal1);

figure (1);
% subplot (3,1,1);
plot(tempo,canal1);
xlabel(' Tempo  [s]');
ylabel(' Amplitude [V]'); 
title ('Sinal do Canal1');

%axis([0 200 0 ])
grid ;
% subplot (3,1,2);
% plot(tempo,canal2);
% xlabel(' Tempo  [ sec ]');
% ylabel(' Amplitude [ms2]'); 
% title ('Sinal do Canal2');
% grid ;
% subplot (3,1,3);
% plot(tempo,canal3);
% xlabel(' Tempo  [ sec ]');
% ylabel(' Amplitude [ms2]'); 
% title ('Sinal do Canal2');
% grid ;

end

%Calculo dos estimadores
gff=gff/na; % estimador Gaa
% gaa=gaa/na; % estimador Gff
% gfa=gfa/na; % estimador Gfa
% gaf=gaf/na; % estimador Gaf
% 
% h=gfa./gff; % soma das FRF - estimador H1
% h2=gaa./gfa; % soma das FRF - estimador H2
% coe=abs(gfa).^2./(gaa.*gff); %coerência
%
% %Contruçao da matriz C
% C(:,1)=gff(1:n/2,1);%Densidade espectral de potencia ou autoespectro de x.
C(:,1)=P(1:n/2,1);
% C(:,2)=gaa(1:n/2,1);%Densidade espectral de potência ou autoespectro de y
% C(:,3)=gfa(1:n/2,1);%Densidade espectral cruzada entre x e y.
% C(:,4)=h(1:n/2,1);%Funçao transferência entre x e y H1
% C(:,5)=coe(1:n/2,1);%Coerencia
% C(:,6)=h2(1:n/2,1);%Funçao transferência entre x e y H2
freq=frequencia(1:n/2);
% %Cálculo da magnitude e fase da densidade espectral cruzada. 
% mag=sqrt((real(C(:,3)).^2)+(imag(C(:,3)).^2));%magnitude
% fase = atan2 (imag(C(:,3)), real(C(:,3)) ) * ( 180 / pi ) ;%fase
% %Cálculo da magnitude e fase da função trasferência. 
% mag_ft=sqrt((real(C(:,4)).^2)+(imag(C(:,4)).^2));%magnitude
% fase_ft = atan2 (imag(C(:,4)), real(C(:,4)) ) * ( 180 / pi ) ;%fase
% %Cálculo da magnitude e fase da função trasferência 2. 
% mag_ft2=sqrt((real(C(:,6)).^2)+(imag(C(:,6)).^2));%magnitude
% fase_ft2 = atan2 (imag(C(:,6)), real(C(:,6)) ) * ( 180 / pi ) ;%fase

%construção dos graficos


figure (2);
% % subplot (2,1,1);

% plot(freq,20*log10(abs(C(:,1))));

plot(freq,abs(y(1:numel(y)/2)))

xlabel(' Frequencia  [ Hz ]');
ylabel('Amplitude dB'); 
% title ('Densidade Espectral de potência ');
%axis([0 200 0 ])
grid ;
% subplot (2,1,2);
% hold on
% plot(freq,10*log10((C(:,2))),'g');
% xlabel(' Frequencia  [ Hz ]');
% ylabel(' Gyy [V2]');
% grid ;

% figure (3);
% subplot(3,1,1)
% plot(freq,mag)
% xlabel(' Frequencia  [ Hz ]');
% ylabel(' Magnitude de Gxy [V2] '); 
% title ('Densidade Espectral Cruzada ');
% grid ;
% subplot(3,1,2)
% plot(freq,fase)
% xlabel(' Frequencia  [ Hz ]');
% ylabel(' Fase de Gxy [Graus] '); 
% grid ;
% subplot(3,1,3)
% plot(freq,C(:,5))
% xlabel(' Frequencia  [ Hz ]');
% ylabel(' Coerencia '); 
% grid ;
% 
% figure (4);
% subplot(2,1,1)
% %plot(freq,10*log10(mag_ft))
% plot(freq,(mag_ft))
% xlabel(' Frequencia  [ Hz ]');
% %ylabel(' Magnitude da H1 [dB]'); 
% ylabel(' Magnitude da FT'); 
% title ('Funçao Transferencia ');
% grid ;
% subplot(2,1,2)
% plot(freq,fase_ft)
% xlabel(' Frequencia  [ Hz ]');
% ylabel(' fase da FT [Graus]'); 
% grid;
% 
% figure (5);
% subplot(2,1,1)
% plot(freq,20*log10(mag_ft2))
% %plot(freq,(mag_ft2))
% xlabel(' Frequencia  [ Hz ]');
% %ylabel(' Magnitude da H2 [dB]'); 
% ylabel(' Magnitude da FT'); 
% title ('Funçao Transferencia ');
% grid ;
% subplot(2,1,2)
% plot(freq,fase_ft2)
% xlabel(' Frequencia  [ Hz ]');
% ylabel(' fase da FT [Graus]'); 
% grid;

%usar "save X114.txt final_t -ASCII" para a calibração
%usar "sinal_tempo.txt final_t -ASCII" para a calibração

final_t=[tempo' canal1];
final_t(:, 2) = final_t(:, 2)-mean(final_t(:, 2));
% save X114.txt final_t -ASCII
save Ruido_Rosa_CampoLivre_aq3[]
o_c1.txt final_t -ASCII

% final_f=[freq' C(:,1)];
% save f_espec.txt final_f -ASCII