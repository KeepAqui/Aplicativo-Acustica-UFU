# App Sonda Intensidade (front end PyQt6)

Interface moderna (tema escuro/claro) para aquisição, calibração, análise e comparação de medições da sonda de
intensidade sonora (2 microfones, método p-p / espectro cruzado).

```
pip install -r requirements.txt
python app.py
```

## Abas
- **Aquisição** – sessão salva no histórico; grava sonda normal / trocada (swap) e referência para campo livre e
  reverberante (nomes idênticos aos da `05_analise_9.py`); tomadas livres para os modos A/C/D; monitor ao vivo.
  Sem placa NI use «Simular».
- **Calibração** – grava o calibrador (`X114_c1/c2.txt`, em `calibracao/`) e calcula a sensibilidade em Pa/V
  (equivale a `01_adquire_calibrador.py` + `02_calibra_mic.py`); «Aplicar» grava `sens1/sens2`.
- **Base de dados** – escolha qualquer pasta externa (ou a pasta `dados/` do projeto); valida/mapeia os 10 arquivos
  e permite apontar manualmente um arquivo; importa tomadas avulsas.
- **Resultados** – Modo **B (face to face) = análise 9** (9 figuras + totais 50–2000 Hz, gráficos embutidos), A
  (absorção in situ), C (medição simples), D (calibração cruzada, Hc usado no Modo C). O antigo «Modo E / pasta
  MATLAB» está incluído no Modo B: a pasta é mapeada por nomes livres (livre/reverb, c1/c2, sufixo `s`, pressao).
- **Histórico** – pasta `aquisicoes/` (fora do git). Cada aquisição/análise fica salva; selecione 2+ para comparar
  (1/3 de oitava, intensidade, ΔpI, coerência, espectro, totais) ou use uma como base de dados.

## Gráficos
Arrastar com o botão esquerdo desloca, a roda dá zoom (Ctrl = só X, Shift = só Y). **Clique no botão do scroll
(ou duplo clique) restaura a vista original**; vale para os gráficos de resultados e para o monitor ao vivo.

## Estrutura
`nucleo/` cálculo e I/O sem GUI (`analise9.py` = `05_analise_9.py` em funções puras) · `ui/` abas e gráficos ·
`tema.py` · `app.py`.

Validação: com `Aquisicao Sonda Intensidade Python/dados` o Modo B dá referência 85,15 / 90,18 dB (CL/CR) e
intensidade 85,63 / 87,61 dB.
