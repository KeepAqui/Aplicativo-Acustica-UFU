# Aquisição e análise - Sonda de Intensidade

Execute **nesta ordem**, dentro desta pasta. Canais: c1 = ai0, c2 = ai2 (placa `Dev1`; mude com `--dispositivo`).
Todas as gravações são salvas em `dados/` em volts. Um arquivo existente **nunca** é sobrescrito sem `--sobrescrever`.

| Passo | Comando | O que faz |
|---|---|---|
| 1 | `python 01_adquire_calibrador.py --canal c1` (e `--canal c2`) | Grava o calibrador 114 dB em cada microfone |
| 2 | `python 02_calibra_mic.py --canal c1` (e `--canal c2`) | Calcula a sensibilidade (Pa/V). **Anote e coloque em `sensibilidade1` / `sensibilidade2` no topo de `05_analise_9.py`** |
| 3a | `python 03_adquire_sonda_2_microfones.py --condicao livre` | Sonda, posição normal |
| 3b | `python 03_adquire_sonda_2_microfones.py --condicao livre --swap` | Sonda com os microfones **trocados de posição** |
| 3c | idem 3a e 3b com `--condicao reverberante` | |
| 4 | `python 04_adquire_pressao_referencia.py --condicao livre` (e `reverberante`) | Microfone de referência |
| 5 | `python 05_analise_9.py` | Análise e gráficos (campo livre × reverberante) |

Instalação das bibliotecas: `pip install -r requirements.txt`

## Notas
- `dados/` já contém dados reais (campo livre e reverberante, sonda e referência) e `X114_c1/c2.txt`: o passo 5 funciona sem gravar nada.
- `05_analise_9.py` usa `sensibilidade1 = 19.9549` e `sensibilidade2 = 21.6398` (valores originais do `.m`). O passo 2 com `X114_c1/c2.txt` atuais dá 19.998 e 21.504 Pa/V (calibração de 28/10). Decida qual par usar para cada conjunto de dados.
- Para analisar uma nova medição, use `--aq` nos passos 3 e 4 e ajuste os nomes dos arquivos em `05_analise_9.py`, ou grave com os nomes padrão (`--aq 1` na sonda e `--aq 2` na referência) após mover os dados antigos.
- O espaçamento entre microfones é `d = 0.01` m em `05_analise_9.py`: ajuste se usar outro espaçador.
