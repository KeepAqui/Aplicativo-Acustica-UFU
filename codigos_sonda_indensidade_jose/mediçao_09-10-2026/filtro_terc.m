function [pf]=filtro_ter(sc,np,f_c,fs)
ftype = 'bandpass';
[B A]=butter(np,f_c*[.77 1.23].*2./fs,ftype);
pf=filter(B,A,sc);

return