# ANALISE_5 29/03
# Tradução fiel de analise_v5-Jose.m
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import windows

from comum import carregar_txt, welch_cruzado, rms


def hanning(N):
    """hanning(N) do MATLAB: janela simétrica SEM os zeros das pontas (= hann(N+2) sem 1o e ultimo)."""
    return windows.hann(N + 2, sym=True)[1:-1]


def num2str(x):
    """Aproximação do num2str do MATLAB para escalar não inteiro (%.Ng, N = floor(log10|x|)+5, mín. 5)."""
    if x == int(x):
        return str(int(x))
    N = max(int(np.floor(np.log10(abs(x)))) + 5, 5)
    return ('%.' + str(min(N, 16)) + 'g') % x


# clear all / close all / clc
plt.close('all')

# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
#           Parâmetros de aquisição, experimento e arquivo
# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
# sensibilidade dos microfones e canais: do sistema de medição completo, linear em V/Pa, não dB
sensibilidade1 = 20.92838  # / 1000; # Converte sensibilidade do canal 1 mV/Pa para V/Pa
sensibilidade2 = 21.57817  # / 1000;  # idem canal 2

# sensibilidade1 = 20.961698 / 1000;      # mV/Pa → V/Pa
# sensibilidade2 = 21.827353 / 1000;      # / 1000;  # idem canal 2

# Carregando os arquivos de pressão sonora x tempo
arquivos = [
    'canal1_motor_elec_aq5_2senos.txt',
    'canal2_motor_elec_aq5_2senos.txt',
    'canal1_motor_elec_aq5_2senos.txt',
    'canal2_motor_elec_aq5_2senos.txt',
]

A = carregar_txt(arquivos[0])
B = carregar_txt(arquivos[1])
As = carregar_txt(arquivos[2])
Bs = carregar_txt(arquivos[3])

# %%%%%%%% conversão em mVolt pra Pa através da sensibiliade:

p1 = A[:, 1] * sensibilidade1  # multiplica Volts por V/Pa para obter Pascals
p2 = B[:, 1] * sensibilidade2
p1s = As[:, 1] * sensibilidade1
p2s = Bs[:, 1] * sensibilidade2
# p1 = A(:,2) / sensibilidade1; # Divide Volts por V/Pa para obter Pascals
# p2 = B(:,2) / sensibilidade2;
# p1s = As(:,2) / sensibilidade1;
# p2s = Bs(:,2) / sensibilidade2;


# Parametros principais do experimento
d = 0.01  # mic spacing [m]  <- (comparar com 9614 e medir em cada experimento)
fs = 2**14  # acquisition sample rate [Hz] (verificar no script de aquisição se igual)
rho = 1.225  # air density [kg/m³]
c = 343  # speed of sound [m/s]
I0 = 1e-12  # reference intensity [W/m²]
P0 = 20e-6  # reference pressure [Pa]
NFFT_C = 2**12  # 2^15 increase fluctuations but increase accuracy FFT window size — MUST be power of 2

tempo = A[:, 0]  # vetor de tempo


# obs: experimentar fs = 44.1kHz e observar o efeito no janelamento e no
# range

n = len(p1)  # determina o df
df = fs / n  # resolução em frequência
f = np.arange(0, (n // 2)) * df  # vetor das frequências (0:df:((n/2)-1)*df)

# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
#                  Plot no tempo
# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

plt.figure(1)
plt.subplot(6, 1, 1)
plt.plot(tempo, p1)
# axis([0 20 -.05 0.05])
plt.xlabel(' Tempo  [s]')
plt.ylabel(' Amplitude [Pa]')
plt.title('Sinal do Canal 1')
plt.grid(True)
plt.subplot(6, 1, 2)
plt.plot(tempo, p2)
# axis([0 20 -0.05 0.05])
plt.xlabel(' Tempo  [s]')
plt.ylabel(' Amplitude [Pa]')
plt.title('Sinal do Canal 2')
plt.grid(True)
plt.subplot(6, 1, 3)
plt.plot(tempo, p1)
plt.plot(tempo, p2)
# axis([0 20 -0.05 0.05])
plt.xlabel(' Tempo  [s]')
plt.ylabel(' Amplitude [Pa]')
plt.title('Sinais Canal 1 e Canal 2')
plt.grid(True)
plt.subplot(6, 1, 4)
plt.plot(tempo, p1s)
# axis([0 20 -0.05 0.05])
plt.xlabel(' Tempo  [s]')
plt.ylabel(' Amplitude [Pa]')
plt.title('Sinal do Canal 1 SWAP')
plt.grid(True)
plt.subplot(6, 1, 5)
plt.plot(tempo, p2s)
# axis([0 20 -0.05 0.05])
plt.xlabel(' Tempo  [s]')
plt.ylabel(' Amplitude [Pa]')
plt.title('Sinal do Canal 2 SWAP')
plt.grid(True)
plt.subplot(6, 1, 6)
plt.plot(tempo, p1s)
plt.plot(tempo, p2s)
# axis([0 20 -0.05 0.05])
plt.xlabel(' Tempo  [s]')
plt.ylabel(' Amplitude [Pa]')
plt.title('Sinais Canal 1 e Canal 2 Trocados de lugar')

# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
#                  Estimativa intensidade RMS
# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

rms_p1 = rms(p1)
rms_p2 = rms(p2)
Pmed = np.mean([rms_p1, rms_p2])
Imed = (Pmed**2) / (rho * 343)
print('Intensidade média no tempo linear Imed =  ' + num2str(Imed) + ' W/m^2 sem swapping')

# Cálculo da intensidade média em dB
Imed_dB = 10 * np.log10(Imed / I0)
print('Intensidade média em db Imed = ' + num2str(Imed_dB) + ' dB sem swapping')


# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
# Cálculo da média espectral pelo método de Welch
# Janela et Welch   Medida 1
# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

w_C = hanning(NFFT_C)  # Janela de Hanning
w_norm = np.sum(w_C**2)  # Normalização da janela
noverlap = int(np.floor(NFFT_C / 2))  # Sobreposição (50%)
step = NFFT_C - noverlap

G11, G22, G12, n_seg1 = welch_cruzado(p1, p2, NFFT_C, w_C, step)

# Média espectral convertida para Densidade Espectral de Potência (Pa²/Hz)
# O fator 2 recupera a energia da metade negativa da FFT descartada.
# w_norm (sum(w^2)) junto com fs garante a unidade Pa²/Hz.
fator_escala = 2 / (fs * w_norm)

G11 = (G11 / n_seg1) * fator_escala
G22 = (G22 / n_seg1) * fator_escala
G12 = (G12 / n_seg1) * fator_escala

# Vetor de frequências sobrescrito por Welch
df = fs / NFFT_C
f = np.arange(0, NFFT_C // 2) * df


# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
# Cálculo da média espectral pelo método de Welch
# Janela du Welch  Medida 2 ( swapping)
# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

G11s, G22s, G12s, n_seg2 = welch_cruzado(p1s, p2s, NFFT_C, w_C, step)


# Média espectral convertida para Densidade Espectral de Potência (Pa²/Hz)
G11s = (G11s / n_seg2) * fator_escala
G22s = (G22s / n_seg2) * fator_escala
G12s = (G12s / n_seg2) * fator_escala

# Vetor de frequências
# o mesmo do sem swapping


# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%5
# %%%%%%%%%%% Correção do espectro: swapping


G11_corr = (G11 + G11s) / 2
G22_corr = (G22 + G22s) / 2
G12_corr = (G12 + G12s) / 2  # média das densidades, não subtração... comparar com chung

mag_g12_corr = np.abs(G12_corr)
fase_g12_corr = np.angle(G12_corr) * 180 / np.pi

# A coerência deve refletir a qualidade física do campo sonoro, não o
# artifício matemático do swapping. Calculamos a média das coerências
# reais:
coe_1 = np.abs(G12)**2 / (G11 * G22)  # Coerência da Medida 1
coe_s = np.abs(G12s)**2 / (G11s * G22s)  # Coerência da Medida 2 (swap)

coe_corr = (coe_1 + coe_s) / 2  # Coerência média representativa


# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
# --- CÁLCULOS ADICIONAIS NECESSÁRIOS Para espectro cruzado  ---
H1 = G12_corr / G11_corr  # Função transferência H1
H2 = G22_corr / np.conj(G12_corr)  # Função transferência H2 (usualmente G22/G21, onde G21 = conj(G12))

# Magnitudes e fases das Funções de Transferência
mag_H1 = np.abs(H1)
mag_H2 = np.abs(H2)
# -------------------------------------------------------


np.seterr(divide='ignore', invalid='ignore')  # MATLAB nao emite aviso em log10(0)/0/0

# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
# Construção dos graficos
# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

plt.figure(2)
plt.subplot(2, 1, 1)
plt.plot(f, np.sqrt(G11_corr))
plt.xlabel('Frequência [Hz]')
plt.ylabel('Amplitude [Pa]')
plt.title('Espectro de Frequências do Canal 1 (Linear)')
plt.grid(True)

plt.subplot(2, 1, 2)

plt.plot(f, np.sqrt(G22_corr))
plt.xlabel('Frequência [Hz]')
plt.ylabel('Amplitude [Pa]')
plt.title('Espectro de Frequências do Canal 2 (Linear)')
plt.grid(True)



# --- Figura 3: Espectros em dB (Equivalente à Fig 3 original) ---
plt.figure(3)
plt.subplot(2, 1, 1)
plt.plot(f, 20 * np.log10(np.sqrt(G11) / P0))
plt.xlabel('Frequência [Hz]')
plt.ylabel('Amplitude [dB]')
plt.title('Espectro de Frequências do Canal 1 (dB)')
plt.grid(True)

plt.subplot(2, 1, 2)
plt.plot(f, 20 * np.log10(np.sqrt(G22) / P0))
plt.xlabel('Frequência [Hz]')
plt.ylabel('Amplitude [dB]')
plt.title('Espectro de Frequências do Canal 2 (dB)')
plt.grid(True)

# --- Figura 4: Densidade Espectral de Potência ---
plt.figure(4)
plt.subplot(2, 1, 1)
plt.plot(f, 10 * np.log10(G11_corr / (P0**2)))  # PSD é potência, logo 10*log10
plt.xlabel('Frequência [Hz]')
plt.ylabel('G11 [dB]')
plt.title('Densidade Espectral de Potência')
plt.grid(True)

plt.subplot(2, 1, 2)
plt.plot(f, 10 * np.log10(G22_corr / (P0**2)))
plt.xlabel('Frequência [Hz]')
plt.ylabel('G22 [dB]')
plt.grid(True)

# --- Figura 5: Espectro Cruzado e Coerência ---
plt.figure(5)
plt.subplot(3, 1, 1)


plt.plot(f, 10 * np.log10(mag_g12_corr / (P0**2)))

plt.xlabel('Frequência [Hz]')
plt.ylabel('Magnitude de G12 [dB]')
plt.title('Densidade Espectral Cruzada Pura')
plt.grid(True)

plt.subplot(3, 1, 2)
plt.plot(f, fase_g12_corr)
plt.xlabel('Frequência [Hz]')
plt.ylabel('Fase de G12 [Graus]')
plt.grid(True)

plt.subplot(3, 1, 3)
plt.plot(f, coe_corr, 'g')  # Correção
plt.xlabel('Frequência [Hz]')
plt.ylabel('Coerência')
plt.grid(True)

# --- Figura 6: Função Transferência H1 e H2 ---
plt.figure(6)
plt.subplot(2, 1, 1)
plt.plot(f, 20 * np.log10(mag_H1), 'r')  # H1 é adimensional (Pa/Pa), não divide por P0
plt.xlabel('Frequência [Hz]')
plt.ylabel('Magnitude da H1 [dB]')
plt.title('Função Transferência H1 e H2')
plt.grid(True)

plt.subplot(2, 1, 2)
plt.plot(f, 20 * np.log10(mag_H2), 'r')  # H2 também é adimensional
plt.xlabel('Frequência [Hz]')
plt.ylabel('Magnitude da H2 [dB]')
plt.grid(True)

# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
# Intensidade pelo método de Fahy
# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

f_use = f.copy()
# Substitui o bin zero (DC) por um valor minúsculo para evitar erro de divisão
f_use[0] = np.finfo(float).eps

# Cálculo original usando a densidade espectral cruzada
I = (1 / (rho * d * 2 * np.pi * f_use)) * np.imag(G12_corr)

# --- TRUNCAMENTO (Corte em 30 Hz) ---
# Força a intensidade abaixo de 30 Hz a ser muito pequena (I0) para que
# o ruído mecânico do motor e a divisão por f_use não explodam o cálculo.
f_corte = 15  # Hz
I[f < f_corte] = I0
# ------------------------------------

I_bin = I * df  # Converte Densidade (W/m²/Hz) para Intensidade no bin (W/m²)

# Plot da intensidade
plt.figure(8)
plt.plot(f, 10 * np.log10(np.abs(I_bin / I0)))
plt.xlabel('Frequency [Hz]')
plt.ylabel('Intensity [dB]')
plt.title('Intensity per bin of frequency, using Welch and Fahy method')
plt.xlim([0, 2000])  # Limita o eixo X para facilitar a visualização dos picos. Mudar ao analizar altas frequencias
plt.grid(True)


# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
#       Limites de validade ISO 9614-1
# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%


# não existe um valor absoluto naiso 9614-1 mas através das
# recomendações da  IEC 1043 + ISO 9614-1 + ISO 9614-2 e também os espaçadores disponíveis, dá pra criar um critério:
# esses valores não são absolutos
if d >= 0.049:
    f_min_ISO = 20
    f_max_ISO = 1250
elif d >= 0.010:
    f_min_ISO = 250
    f_max_ISO = 5000
elif d >= 0.006:
    f_min_ISO = 250
    f_max_ISO = 10000
else:
    # Spacer too small
    spacer = "Outside validated range"
    print('spacer = ' + spacer)
    f_min_ISO = np.nan
    f_max_ISO = np.nan





# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
#    Filtragem por bandas de 1/3 de oitava
# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

# === 1. Definição das frequências centrais 1/3 de oitava (norma CEI 61260) ===

# Geração das frequências centrais de 20 Hz a 20 kHz
f_centre = np.array([20, 25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400,
                     500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000,
                     6300, 8000])

# === 2. Cálculo das frequências de corte para cada banda ===
f_min = f_centre / (2**(1 / 6))  # limite inferior
f_max = f_centre * (2**(1 / 6))  # limite superior

n_bands = len(f_centre)

# === 3. Inicialização dos espectros filtrados ===
G11_oct = np.zeros(n_bands)
G22_oct = np.zeros(n_bands)
G12_oct = np.zeros(n_bands, dtype=complex)  # em MATLAB vira complexo ao receber valores complexos
I_oct = np.zeros(n_bands)
coe_oct = np.zeros(n_bands)

# === 4. Soma da energia em cada banda ===
for band in range(n_bands):
    # Índices das linhas FFT nesta banda
    idx_band = np.flatnonzero((f >= f_min[band]) & (f <= f_max[band]))

    if idx_band.size > 0:
        # Integração da Densidade Espectral de Potência (Pa²/Hz -> Pa²)
        # Multiplicar por df é obrigatório para converter densidade em energia total
        G11_oct[band] = np.sum(G11_corr[idx_band]) * df
        G22_oct[band] = np.sum(G22_corr[idx_band]) * df
        G12_oct[band] = np.sum(G12_corr[idx_band]) * df

        # Coerência na banda (média ponderada)
        coe_oct[band] = np.abs(G12_oct[band])**2 / (G11_oct[band] * G22_oct[band])

        # Intensidade por banda (método de Fahy)
        f_centre_band = f_centre[band]
        if f_centre_band >= 10:  # IGNORA AS BANDAS iniciais
            # 1. Calcula o espectro de intensidade apenas nos bins desta banda
            I_espectral_banda = (1 / (rho * d * 2 * np.pi * f[idx_band])) * np.imag(G12_corr[idx_band])

            # Aplica o truncamento também dentro da banda (caso algum bin vaze)
            I_espectral_banda[f[idx_band] < f_corte] = 0

            # 2. Integra a intensidade na banda multiplicando por df
            I_oct[band] = np.sum(I_espectral_banda) * df
        else:
            I_oct[band] = I0  # Define como referência para zerar em dB
    else:
        G11_oct[band] = 0
        G22_oct[band] = 0
        G12_oct[band] = 0
        coe_oct[band] = 0
        I_oct[band] = 0


# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
#       Filtro 1/3 em pós-processamento
# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

# === Verificação da resolução por banda ===
print('Resolução frequencial FFT: ' + num2str(df) + ' Hz')
n_raies_banda = np.zeros(n_bands)
for band in range(n_bands):
    n_raies_banda[band] = np.sum((f >= f_min[band]) & (f <= f_max[band]))
    if n_raies_banda[band] < 3:
        print('Warning: Banda %.1f Hz: apenas %d linha(s) de FFT (mínimo recomendado: 3)'
              % (f_centre[band], n_raies_banda[band]))


# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
#       Gráficos modificados com bandas de 1/3 de oitava e limites ISO 9614-1
# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

def _xline(ax, x, label=None):
    """xline(x, '--r', 'LineWidth', 1.5, 'Label', ...) do MATLAB."""
    ax.axvline(x, color='r', linestyle='--', linewidth=1.5)
    if label is not None:
        ymax = ax.get_ylim()[1]
        ax.text(x, ymax, label, color='r', rotation=90, va='top', ha='right')


plt.figure(9)
ax = plt.subplot(3, 1, 1)
ax.semilogx(f_centre, 10 * np.log10(G11_oct / (P0**2)), 'o-', linewidth=2, color=(0, 0.6, 0))
# Recuperação dos limites Y após o primeiro gráfico
ylim_current = ax.get_ylim()
# Adição das linhas de validade
_xline(ax, f_min_ISO, 'f_min = %.0f Hz' % f_min_ISO)
_xline(ax, f_max_ISO, 'f_max = %.0f Hz' % f_max_ISO)
# Área sombreada para a região válida (corrigida)
x_fill = [f_min_ISO, f_max_ISO, f_max_ISO, f_min_ISO]
y_fill = [ylim_current[0], ylim_current[0], ylim_current[1], ylim_current[1]]
ax.fill(x_fill, y_fill, color=(0.8, 0.8, 0.8), alpha=0.3, linewidth=0)
ax.set_ylim(ylim_current)
ax.set_xlabel('Frequência central [Hz]')
ax.set_ylabel('Nível de pressão [dB]')
ax.set_title('Espectro 1/3 de oitava - Canal 1 (zona sombreada = válida ISO 9614)')
ax.grid(True)
ax.set_xlim([20, 8192])

ax = plt.subplot(3, 1, 2)
ax.semilogx(f_centre, 10 * np.log10(G22_oct / (P0**2)), 's-', linewidth=2, color=(0, 0.6, 0))
ylim_current = ax.get_ylim()
_xline(ax, f_min_ISO, 'f_min = %.0f Hz' % f_min_ISO)
_xline(ax, f_max_ISO, 'f_max = %.0f Hz' % f_max_ISO)
x_fill = [f_min_ISO, f_max_ISO, f_max_ISO, f_min_ISO]
y_fill = [ylim_current[0], ylim_current[0], ylim_current[1], ylim_current[1]]
ax.fill(x_fill, y_fill, color=(0.8, 0.8, 0.8), alpha=0.3, linewidth=0)
ax.set_ylim(ylim_current)
ax.set_xlabel('Frequência central [Hz]')
ax.set_ylabel('Nível de pressão [dB]')
ax.set_title('Espectro 1/3 de oitava - Canal 2 (zona sombreada = válida ISO 9614)')
ax.grid(True)
ax.set_xlim([20, 8192])


ax = plt.subplot(3, 1, 3)

h_coe, = ax.semilogx(f_centre, coe_oct, '^-', linewidth=2, color=(0, 0.6, 0))
# Recuperação dos limites Y
ylim_current = ax.get_ylim()
# Zona de validade ISO
x_fill = [f_min_ISO, f_max_ISO, f_max_ISO, f_min_ISO]  # deve estar baseado no espaçador
y_fill = [ylim_current[0], ylim_current[0], ylim_current[1], ylim_current[1]]
h_patch, = ax.fill(x_fill, y_fill, color=(0.7, 0.9, 0.7), alpha=0.3, linewidth=0)
ax.set_ylim(ylim_current)
# Linhas
_xline(ax, f_min_ISO)
_xline(ax, f_max_ISO)
# Linha de coerência mínima aceitável (ISO 9614)
h_y = ax.axhline(0.95, color='k', linestyle='-', linewidth=1)
ax.text(ax.get_xlim()[1], 0.95, 'γ² = 0.95 (norma ISO)', ha='right', va='bottom')
ax.set_xlabel('Frequência central [Hz]')
ax.set_ylabel('Coerência')
ax.set_title('Coerência por banda de 1/3 de oitava (verde = zona válida ISO 9614)')
ax.grid(True)
ax.set_xlim([20, 8192])
ax.set_ylim([0, 1.05])
ax.legend([h_coe, h_patch, h_y], ['Coerência medida', 'Zona válida ISO', 'Coerência γ² maior que 0.95'],
          loc='lower right')


# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
#       Intensidade pelo método de Fahy: gráfico com tudo embutido
# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

plt.figure(10)
plt.semilogx(f_centre, 10 * np.log10(np.abs(I_oct) / I0), 'd-', linewidth=2, color=(0, 0.6, 0))
# Recuperação dos limites Y
ylim_current = plt.ylim()
# Linhas de validade
# line([f_min_ISO f_min_ISO], [ylim_current(1) ylim_current(2)], 'Color', 'r', 'LineStyle', '--', 'LineWidth', 1.5)
# line([f_max_ISO f_max_ISO], [ylim_current(1) ylim_current(2)], 'Color', 'r', 'LineStyle', '--', 'LineWidth', 1.5)
# Texto explicativo
# text(f_min_ISO * 1.2, max(10*log10(abs(I_oct)/I0)) - 5, ...
#      sprintf('Região válida\nISO 9614\n%.0f Hz → %.0f Hz', f_min_ISO, f_max_ISO), ...
#     'FontSize', 9, 'BackgroundColor', 'w')
# hold off
plt.xlabel('Frequency [Hz]')
plt.ylabel('Intensity [dB]')
plt.title('Sound Intensity per frequency using Fahy, Welch, 1/3 Octave Filtering')
plt.grid(True)
plt.xlim([20, 8192])

# %%%%%%%%%%%


# Para graves: diferença de pressão entre microfones pequenos é menor → mais sensível a ruído elétrico ou ambiental.
# Para agudos: microfones muito próximos podem gerar aliasing na detecção de diferença de pressão se o sistema não tiver largura de banda suficiente.
# Maior d → maior chance de interferências de fases múltiplas (reflexões do ambiente) afetarem a leitura.
# Menor d → reduz efeito de reverberação, mas mede uma diferença de pressão muito pequena, tornando a intensidade instável.
# Diferenças de fase entre microfones aumentam com d!!!!!!!

# desvio correções: (a janela e welch resolve quase tudo)
# Interpolação espectral (Zero-padding)
# investigar distorção harmonica total
# janela com sidelobes menores, como Blackman-Harris ou Kaiser
# ISO 9614 exige janelas com energia corretamente ponderada para estimativa
# espectral = ver se bate

plt.show()
