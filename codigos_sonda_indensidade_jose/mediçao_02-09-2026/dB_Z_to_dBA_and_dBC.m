%% ============================================================
%  SPL SPECTRA: Z, A and C weighting
%  Two microphones / channels
% =============================================================

clear;
close all;
clc;

%% -------------------- Constants ----------------------------

sensibilidade1 = 19.8458;   % Channel 1 sensitivity [Pa/V]
sensibilidade2 = 21.5195;   % Channel 2 sensitivity [Pa/V]

fs  = 2^14;                 % Sampling frequency [Hz]
P0  = 20e-6;                % Reference pressure [Pa]

NFFT = 2^11;

%% -------------------- Load data -----------------------------

files = {
    'XX114_sem_bocal_c1.txt'
    'XX114_sem_bocal_c2.txt'
};

A = load(files{1});
B = load(files{2});

% Time-domain pressure signals [Pa]
p1 = A(:,2) * sensibilidade1;
p2 = B(:,2) * sensibilidade2;


%% -------------------- Welch parameters ----------------------



window   = hann(NFFT);
noverlap = floor(NFFT/2);
step     = NFFT - noverlap;


%% -------------------- Welch PSD -----------------------------

% Your custom function
[G11, G22, G12, n_seg] = ...
    welch_cruzado(p1, p2, NFFT, window, step);

% PSD normalization
w_norm = sum(window.^2);

factor = 2 / (fs * w_norm);

G11 = (G11 / n_seg) * factor;
G22 = (G22 / n_seg) * factor;
G12 = (G12 / n_seg) * factor;


%% -------------------- Frequency vector ----------------------

df = fs/NFFT;

% Assuming G11/G22 contain the positive-frequency bins
f = (0:NFFT/2-1)' * df;


%% ============================================================
% FREQUENCY WEIGHTING CURVES
% =============================================================

f2 = f.^2;


%% -------------------- A-weighting ----------------------------

Aweight = 2.0 + 20*log10( ...
    (12200^2 .* f2.^2) ./ ...
    ((f2 + 20.6^2) .* ...
    sqrt((f2 + 107.7^2) .* (f2 + 737.9^2)) .* ...
    (f2 + 12200^2)) );


%% -------------------- C-weighting ----------------------------

Cweight = 20*log10( ...
    (12200^2 .* f2) ./ ...
    ((f2 + 20.6^2) .* (f2 + 12200^2)) );

% C-weighting normalization
Cweight = Cweight + 0.06;


%% ============================================================
% CONVERT PSD TO SPECTRAL SPL
% =============================================================

% Convert PSD [Pa^2/Hz] to pressure in each FFT bin [Pa]
%
% sqrt(G * df) = RMS pressure contained in that frequency bin

Lp1_Z = 10*log10((G11 * df) / P0^2);
Lp2_Z = 10*log10((G22 * df) / P0^2);


%% -------------------- Apply weighting -----------------------

Lp1_A = Lp1_Z + Aweight;
Lp1_C = Lp1_Z + Cweight;

Lp2_A = Lp2_Z + Aweight;
Lp2_C = Lp2_Z + Cweight;


%% ============================================================
% PLOT
% =============================================================

figure('Color','w');

% =============================================================
% CHANNEL 1
% =============================================================

subplot(2,1,1)

plot(f, Lp1_Z, 'b', 'LineWidth', 1.2);
hold on;

plot(f, Lp1_A, 'g', 'LineWidth', 1.2);

%plot(f, Lp1_C, 'r', 'LineWidth', 1.2);

grid on;

xlabel('Frequency [Hz]');
ylabel('SPL [dB]');

title('Microphone / Channel 1');

legend('Z / Linear', 'A-weighted', 'C-weighted', ...
       'Location','best');

xlim([20 fs/2]);


% =============================================================
% CHANNEL 2
% =============================================================

subplot(2,1,2)

plot(f, Lp2_Z, 'b', 'LineWidth', 1.2);
hold on;

plot(f, Lp2_A, 'g', 'LineWidth', 1.2);

plot(f, Lp2_C, 'r', 'LineWidth', 1.2);

grid on;

xlabel('Frequency [Hz]');
ylabel('SPL [dB]');

title('Microphone / Channel 2');

legend('Z / Linear', 'A-weighted', 'C-weighted', ...
       'Location','best');

xlim([20 fs/2]);