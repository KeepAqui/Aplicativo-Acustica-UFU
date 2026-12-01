"""Tradução de potencia_sonora_decibelimetro_iso3744.m."""
import matplotlib.pyplot as plt
import numpy as np

# Cálculo
l = 0.4  # metros
d = 1

a = 0.5 * l + d
b = 0.5 * l + d
c = l + d

do = np.sqrt((l / 2) ** 2 + (l / 2) ** 2 + l ** 2)

S = 4 * (a * b + b * c + c * a)

# [L_p  frequência central]
Lp = np.array([[41.7, 63],
               [58.7, 125],
               [63.3, 250],
               [66.5, 500],
               [72.4, 1000],
               [76, 2000],
               [76.7, 4000],
               [67, 8000]])

# Nível de potência sonora
Lw = Lp.copy()
Lw[:, 0] = Lp[:, 0] + 10 * np.log10(S)

# Frequência e nível
f = Lw[:, 1]
nivel = Lw[:, 0]

# Gráfico em degraus
plt.figure()

plt.step(f, nivel, where='post', linewidth=1.5)  # stairs

plt.gca().set_xscale('log')

plt.xticks(f, ['63', '125', '250', '500', '1k', '2k', '4k', '8k'])
plt.minorticks_off()

plt.xlabel('Frequência central da banda de oitava (Hz)')
plt.ylim(0, 110)
plt.ylabel('Nível de potência sonora, $L_w$ (dB)')
plt.title('Espectro de potência sonora')

plt.grid(True)

print('S = %.4f m2' % S)
print('Lw =', nivel)

plt.show()
