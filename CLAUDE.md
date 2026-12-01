# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Projeto

Iniciação científica (UFU) de acústica: sonda de intensidade sonora de baixo custo (2 microfones, método p-p / espectro cruzado, estilo Fahy/Chung) com placa NI (`nidaqmx`). O repositório não tem build, lint nem suite de testes; tudo é script Python executado direto. Idioma do código/comentários/commits: português. Repositório GitHub privado `KeepAqui/Aplicativo-Acustica---UFU`.

## Pastas (as quatro linhas de trabalho são independentes)

- `codigos_sonda_indensidade_jose/` (grafia original com "indensidade"): código **MATLAB** original (fonte de verdade) e dados `.txt` das medições `mediçao_02-09-2026` e `mediçao_09-10-2026`. Não editar; é a referência para as traduções. As duas pastas são quase idênticas; só alguns `.m` diferem (`adquire_*`, `calibra_mic`, `test`, `analise_5_swapp_revise`, `analise_espectral_wav`).
- `Codigos em Python/`: tradução fiel de cada `.m` da pasta 09-10 (mesmo nome, `.py`), usando `comum.py`. Mantém bugs do original de propósito. Ainda não corrigiu a pasta de dados (ver abaixo).
- `Aquisicao Sonda Intensidade Python/`: fluxo operacional isolado e funcional (scripts numerados `01`…`05`, `LEIA-ME.md` com a ordem), com os 12 arquivos de dados reais em `dados/`. É a pasta a usar numa aquisição real.
- `Primeiros Front End/`: apps PyQt6 (`AppICAquisição*.py`, ~2000 linhas cada, um único arquivo com `AcousticProcessor` + `DAQWorker` + `MainWindow`). A versão "AppICAquisição2 - Mais proximo do resultado desejado" é a mais avançada (tema, Modo E "pasta MATLAB", bloco `PATCH` com `DAQWorkerCompleto`/`MainWindowCompleta` antes do `__main__`). `AppICAquisiçãoClaude.py` está vazio.

## Pipeline experimental (ordem obrigatória)

1. Gravar o calibrador 114 dB por microfone → `X114_c1/c2.txt` (volts).
2. `calibra_mic` → sensibilidade em Pa/V; colocar em `sensibilidade1/2` no script de análise (a aquisição salva **volts**, a conversão para Pa é só na análise).
3. Sonda em cada condição (campo livre / reverberante) em duas gravações: normal (`*_c1/_c2`) e com microfones **trocados de posição** (`*_c1s/_c2s`, swap), usadas para corrigir o descasamento de fase entre canais (G12_corr).
4. Microfone de referência (`*Pressao_c1`), depois análise (`analise_9` compara campo livre × reverberante).

Convenções: c1 = `Dev1/ai0`, c2 = `Dev1/ai2`, fs = 2^14 = 16384 Hz; arquivos `.txt` de duas colunas (tempo, volts); `analise_9` espera nomes fixos `Ruido_Rosa_{CampoLivre|CampoReverberante}_aq1_spacB_{c1,c2,c1s,c2s}.txt` e `..._aq2Pressao_c1.txt`; espaçamento `d` fixo no script (0.01 m em `analise_9`).

## Arquitetura do código de análise

`comum.py` (uma cópia em `Codigos em Python/`, outra em `Aquisicao Sonda Intensidade Python/`) concentra `carregar_txt` (≈ `load` do MATLAB), `welch_cruzado` (soma, não média, de G11/G22/G12 com `G12 = X1·conj(X2)`; o chamador divide por `n_seg`), `filtro_terc` (≈ `filtro_ter.m`, Butterworth 0,77–1,23·fc) e `rms`. **`PASTA_DADOS` difere entre as duas cópias**: em `Codigos em Python/` aponta para `codigos_sonda_indensidade_jose/mediçao_09-10-2026`; na pasta de aquisição aponta para `./dados`.

Pontos que não são óbvios ao ler um arquivo só:
- `hanning(N)` do MATLAB (simétrica, sem zeros nas pontas) ≠ `scipy.signal.windows.hann`; cada script define seu `hanning()` local — mantenha.
- `analise_3/4/5/6/7/8/9` são iterações sucessivas da mesma análise (NFFT, integração por FFT vs. filtro temporal, G12_corr por média simples vs. média geométrica de Chung). Diferenças entre versões são intencionais.
- Os scripts de aquisição (`adquire_*`, `01/03/04`) só rodam com placa NI; sem hardware, valide com `py_compile` ou um `nidaqmx` simulado.
- Vários `.txt` citados nos scripts de `Codigos em Python/` (ex.: `Ruido_Rosa_CampoLivre_aq1_spacB_*`, `canal*_motor_elec_*`, `XX114_sem_bocal_*`) não existem em `mediçao_09-10-2026` — os `spacB` só estão em `mediçao_02-09-2026` (`analise_8`/`analise_9` têm fallback para ela); alguns não existem em lugar nenhum.

## Comandos

```
pip install -r "Aquisicao Sonda Intensidade Python/requirements.txt"   # numpy, scipy, matplotlib, pandas, openpyxl, soundfile, sounddevice, nidaqmx
# O app PyQt6 também precisa de PyQt6 e pyqtgraph (não estão no requirements.txt)

cd "Aquisicao Sonda Intensidade Python"
python 02_calibra_mic.py --canal c1
MPLBACKEND=Agg python 05_analise_9.py        # validação sem janelas; esperado: ref. 85,15 dB (CL) / 90,18 dB (CR), intensidade 85,63 / 87,61 dB
python -m py_compile *.py                    # checagem dos scripts de aquisição (sem placa)
python "../Primeiros Front End/AppICAquisição3.py"   # app PyQt6
```

Scripts de aquisição aceitam `--canal`, `--condicao`, `--swap`, `--aq`, `--duracao`, `--dispositivo` e **recusam sobrescrever** `dados/` sem `--sobrescrever` (preserva dados reais).

## Git

Há um hook PostToolUse (`.claude/settings.json` → `.claude/auto-commit.ps1`) que, após cada Edit/Write/NotebookEdit, faz `git add -A`, commit "Atualizacao automatica <data>" e `git push origin main`. O repositório tem ~950 MB (quase tudo `.txt` de medição, ~917 MB); evite adicionar mais dados grandes sem combinar (limite de 100 MB por arquivo no GitHub). A pasta está no OneDrive: se aparecer `.git/index.lock` vazio sem processo git rodando, é resíduo.
