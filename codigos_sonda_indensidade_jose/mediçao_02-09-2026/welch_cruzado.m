function [G11,G22,G12,n_seg] = welch_cruzado(p1,p2,NFFT,w,step)
    %pre-alocação
    G11 = zeros(NFFT/2,1); G22 = zeros(NFFT/2,1); G12 = zeros(NFFT/2,1);
    n_seg = 0; % contador de segmentos
    for k = 1:step:(length(p1)-NFFT+1)
        %Índices do segmento atual
        idx = k:(k+NFFT-1);
        %Janela atual dos sinais
        x1 = (p1(idx)-mean(p1(idx))) .* w; % remove DC por janela
        x2 = (p2(idx)-mean(p2(idx))) .* w; % remove DC por janela
        %FFT
        X1 = fft(x1,NFFT); X1 = X1(1:NFFT/2);
        X2 = fft(x2,NFFT); X2 = X2(1:NFFT/2);
        %Espectros de potência e cruzado
        G11 = G11 + X1.*conj(X1);
        G22 = G22 + X2.*conj(X2);
        G12 = G12 + X1.*conj(X2);
        n_seg = n_seg + 1;
    end
end