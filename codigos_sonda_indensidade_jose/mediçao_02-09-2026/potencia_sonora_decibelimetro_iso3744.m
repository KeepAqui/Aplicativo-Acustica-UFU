% Cálculo
l = 0.4; % metros
d = 1;

a = 0.5*l + d;
b = 0.5*l + d;
c = l + d;

do = sqrt((l/2)^2 + (l/2)^2 + l^2);

S = 4*(a*b + b*c + c*a);

% [L_p  frequência central]
Lp = [41.7  63;
      58.7  125;
      63.3  250;
      66.5  500;
      72.4  1000;
      76    2000;
      76.7  4000;
      67    8000];

% Nível de potência sonora
Lw = Lp;
Lw(:,1) = Lp(:,1) + 10*log10(S);

% Frequência e nível
f = Lw(:,2);
nivel = Lw(:,1);

% Gráfico em degraus
figure;

stairs(f, nivel, 'LineWidth', 1.5);

set(gca, 'XScale', 'log');

xticks(f);
xticklabels({'63','125','250','500','1k','2k','4k','8k'});

xlabel('Frequência central da banda de oitava (Hz)');
ylim([0, 110]);
ylabel('Nível de potência sonora, L_w (dB)');
title('Espectro de potência sonora');

grid on;