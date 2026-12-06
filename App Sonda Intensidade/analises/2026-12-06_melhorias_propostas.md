# Melhorias propostas — App Sonda Intensidade

Data: 2026-12-06. Origem: revisão do código de `nucleo/` e `ui/`. Nenhuma alteração foi feita no código.
Os itens marcados com ✔ foram confirmados com testes numéricos curtos.

---

## A. Matemática / processamento de sinal

### A1 ✔ Épsilon fixo distorce a coerência do Modo A (alta)
- **Onde:** `nucleo/modos_extras.py:47-50` (`d11 + 1e-12`, `d11*d22 + 1e-12`).
- **Problema:** as PSDs estão em Pa²/Hz (1e-4 a 1e-9). O produto `d11·d22` fica em 1e-8 a 1e-18, então o `1e-12` domina o denominador.
- **Evidência:** com ~70 dB SPL e coerência real ≈ 1, γ² mediana calculada = 0,19.
- **Por que corrigir:** o gráfico de γ² do Modo A fica errado, e `np.minimum(gd, gs)` herda o erro. O Hd/Hs também pode ficar enviesado em frequências de baixo nível.
- **Correção:** usar `1e-30` (como já faz o Modo D) ou, melhor, mascarar bins com PSD ≈ 0 em vez de somar épsilon.

### A2 ✔ Média de fase por banda sem tratar o salto de ±180° (alta)
- **Onde:** `nucleo/analise9.py:96` (`np.mean(R["fase"][m])`).
- **Problema:** `mean([179, -179]) = 0`, quando o correto é ≈ 180°.
- **Por que corrigir:** a Fig. 8b e o CSV exportado trazem fase errada nas bandas onde a fase cruza ±180°.
- **Correção:** média circular, `np.degrees(np.angle(np.sum(G12_corr[m])))`.

### A3 ✔ Ambiguidade de sinal na raiz de Chung (alta)
- **Onde:** `nucleo/analise9.py:69` (`np.sqrt(G12 * np.conj(G12s))`).
- **Problema:** a raiz principal limita a fase a (−90°, 90°]. Se a fase verdadeira passar de ±90° (comum em campo reverberante), o sinal sai invertido (120° → −60°).
- **Por que corrigir:** `I_bin` é somado com sinal; bins invertidos cancelam bins corretos e a intensidade da banda sai errada.
- **Correção:** escolher o ramo da raiz (±) mais próximo da fase de `G12` medida, ou usar o sinal de `Im(G12) − Im(G12s)`. Não mexer em `analise9` sem comparar com a referência atual (85,15/90,18 dB e 85,63/87,61 dB).

### A4 ✔ `Hc` do Modo D não representa o descasamento entre canais (alta, depende de decisão)
- **Onde:** `nucleo/modos_extras.py:94` (`sqrt(H1d * conj(H1s))`).
- **Problema:** com `conj`, o descasamento de canal se cancela na fase e sobra a fase acústica verdadeira. Com descasamento de ganho 1,1 e atraso de 3 amostras (−132° a 2 kHz), o Modo D mostrou ganho 0,83 dB (certo) e fase 0,0° (errado).
- **Por que corrigir:** o gráfico e o texto "erro de fase" ficam sempre ≈ 0 e enganam. O Modo C só usa `|Hc|`, então não é afetado.
- **Correção provável:** `sqrt(H1d * H1s)` (sem `conj`) para a troca de posição com descasamento fixo no canal. **Confirmar com o usuário** qual modelo de troca é usado (posição ou transdutores) antes de alterar.

### A5 Sem correção da diferença finita em alta frequência (média)
- **Onde:** `nucleo/analise9.py:70`.
- **Problema:** o estimador p-p subestima por `sin(kd)/(kd)`. Para d = 10 mm: 2,2 % a 2 kHz, 5,5 % a 3,15 kHz, 13,4 % a 5 kHz.
- **Por que corrigir:** as bandas de 2,5 a 5 kHz são plotadas sem aviso de que estão enviesadas.
- **Correção:** dividir I por `sin(kd)/(kd)` ou sinalizar (e opcionalmente ocultar) bandas acima de ~c/(6d). Tornar isso uma opção, preservando o comportamento atual como padrão.

### A6 ✔ Poucos bins nas bandas graves (média)
- **Problema:** com NFFT = 4096 (Δf = 4 Hz), as bandas de 50 e 63 Hz têm 3 bins e a de 80 Hz tem 5. A variância é alta.
- **Por que corrigir:** o usuário não vê que esses valores são pouco confiáveis.
- **Correção:** avisar na UI quando uma banda tiver menos de ~5 bins e sugerir NFFT ≥ 8192; marcar essas bandas no gráfico/CSV.

### A7 Total global ≠ soma das bandas (média)
- **Onde:** `nucleo/analise9.py:102-112`.
- **Problema:** o total integra 50–2000 Hz por bins, enquanto as bandas de 50 a 2000 Hz cobrem 44,5–2245 Hz.
- **Correção:** documentar a diferença na UI/LEIA-ME ou oferecer o total como soma das bandas.

### A8 Intensidade em módulo (média/baixa)
- **Onde:** `analise9.py:94` e `:111`.
- **Problema:** `abs` esconde o sentido do fluxo líquido.
- **Correção:** exportar também o sinal da intensidade (tabela/CSV).

### A9 Detalhes menores
- Validar `len(p2) < NFFT` e avisar quando os canais forem truncados para `min(len)` (`comum.py:70-72`).
- Rótulos "Sound Pressure Level [dB]" nas Figs. 1 e 2 mostram `10·log10(PSD/p0²)`, ou seja dB re p0²/Hz, não SPL. Ajustar o rótulo.
- `ax.axhline(14 - 7, ...)` em `ui/graficos.py:135`: usar `7` e documentar a origem do limite.
- `ylim(-60, 10)` fixo na Fig. 8b pode cortar a fase (`ui/graficos.py:124`).
- Mostrar `n_seg` na UI (coerência é enviesada com poucos segmentos).

### A10 Modos A e C (baixa)
- Modo A: a banda de 4 kHz fica truncada em `f <= 4000` (meia banda). A média de α por banda é aritmética, não ponderada pela energia.
- Modo C: com NFFT pequeno as bandas graves têm 0 bins e o nível vira um valor falso (`log10(1e-12)`) em vez de NaN. O total integra desde 0 Hz (inclui DC).

---

## B. Aquisição e calibração

### B1 Faixa de entrada da placa não definida (média)
- **Onde:** `nucleo/aquisicao.py:60` (`add_ai_voltage_chan` sem `min_val`/`max_val`).
- **Problema:** o padrão é ±10 V, mas o sinal típico é de dezenas de mV; só uma fração dos 16 bits é usada.
- **Correção:** faixa configurável (ex.: ±1 V) e aviso de clipping.

### B2 `fs` real da placa ignorado na análise (média)
- **Problema:** a aquisição lê `fs_real` e grava o tempo com ele, mas a análise usa sempre `cfg["fs"] = 16384` e ignora a coluna de tempo.
- **Por que corrigir:** se a placa arredondar a taxa, o eixo de frequência e a intensidade (∝ 1/f) saem errados sem aviso.
- **Correção:** calcular `fs` pela coluna de tempo ao carregar (como já faz `ui/aba_calibracao.py:172`) e avisar se divergir de `cfg["fs"]`.

### B3 Verificação circular na calibração (média)
- **Onde:** `nucleo/calibracao.py:22` (`nivel_recalc`).
- **Problema:** o nível recalculado é sempre igual ao nível informado (114 dB) por construção; não informa nada.
- **Correção:** estimar a sensibilidade pela amplitude do tom de 1 kHz (FFT) em vez do rms de banda larga; trocar o "nível recalculado" por checagens úteis (clipping, rms muito baixo, frequência do pico ≈ 1 kHz).

### B4 Documentar o atraso entre canais (baixa)
- Em placas multiplexadas há atraso entre `ai0`/`ai2`. O swap compensa só se a fonte for estacionária entre as gravações. Registrar isso no LEIA-ME.

---

## C. Eficiência

### C1 FFT duplicada na referência (baixa, trivial)
- `nucleo/analise9.py:60` chama `_welch_norm(p, p, ...)`, que calcula duas FFTs idênticas e descarta G22/G12.
- Criar um Welch de canal único (só G11).

### C2 `rfft` em vez de `fft` (baixa, trivial)
- `nucleo/comum.py:77-78` usa `np.fft.fft(...)[:NFFT//2]` em sinal real. `np.fft.rfft` dá o mesmo resultado com cerca de metade do custo.
- Manter `NFFT//2` bins (descartar o bin de Nyquist) para preservar os resultados atuais.

### C3 Memória no Welch (média)
- `s1 - s1.mean(...)` materializa todos os segmentos (~2× os dados). Processar em blocos de segmentos para gravações longas.

### C4 Leitura e cache (baixa)
- `np.loadtxt` é lento e lê a coluna de tempo sem necessidade; considerar `usecols`/leitor mais rápido.
- Cache limitado por contagem (24), não por bytes; limitar por tamanho total.

### C5 Reprocessamento desnecessário (baixa)
- Mudar só `d`, `fmin` ou `fmax` reprocessa todo o Welch. Guardar G11/G22/G12 por condição e refazer só a parte barata.

---

## D. Lógica / UI

- **D1** Delimitadores inconsistentes ao gravar (`ui/aba_aquisicao.py:275`: `"  "` na sonda, `"\t"` na referência). Padronizar em `"\t"`.
- **D2** Falha no meio da gravação de dois canais deixa um arquivo órfão. Gravar em arquivo temporário e renomear.
- **D3** `definir_base` remapeia a pasta e emite `base_mudou` a cada gravação. Emitir só se o mapeamento mudou.
- **D4** `historico.excluir` faz `sleep` até 5 vezes na thread da UI. Mover para thread ou usar retentativa assíncrona.
- **D5** `aquisicoes/` e `config.json` ficam dentro do OneDrive (conflitos/sincronização parcial). Permitir configurar a pasta de dados.
- **D6** Trocar o tema recria as abas e o rótulo da sessão ativa volta a "Nenhuma sessão". Restaurar o rótulo a partir de `ctx.sessao`.
- **D7** `classificar_arquivo` (`nucleo/dados.py`): `"ref" in n` casa nomes como "preferencia". Usar regex com limites de palavra e mostrar o mapeamento para confirmação.

---

## Ordem sugerida

1. A1, A2 (correções pequenas e seguras).
2. A3 (com validação contra os valores de referência).
3. B1, B2.
4. A5, A6, A9 (avisos e opções, sem mudar o padrão).
5. C1–C5.
6. D1–D7.
7. A4 somente após confirmar o modelo de troca físico.

---

## Prompt para executar as melhorias

```
Leia "App Sonda Intensidade/analises/2026-12-06_melhorias_propostas.md" e execute as melhorias nele descritas
no App Sonda Intensidade, na ordem sugerida ao final do arquivo.

Regras:
- Não altere o comportamento padrão da análise sem avisar: preserve os resultados de referência
  (com "Aquisicao Sonda Intensidade Python/dados", Modo B deve continuar dando referência 85,15 / 90,18 dB (CL/CR)
  e intensidade 85,63 / 87,61 dB). Rode a validação (sem janelas, MPLBACKEND=Agg) depois de cada grupo de mudanças
  em nucleo/analise9.py e nucleo/comum.py. Se um valor mudar de propósito (ex.: A2, A3), explique o motivo e o novo valor.
- Itens A5, A6 e A9 devem ser opções/avisos, mantendo o comportamento atual como padrão.
- NÃO implemente o item A4 (Modo D) sem antes me perguntar qual modelo de troca é usado (posição dos microfones
  ou troca física dos transdutores).
- Não mexa em "codigos_sonda_indensidade_jose/" nem em "Codigos em Python/" ou "Aquisicao Sonda Intensidade Python/"
  (só no App Sonda Intensidade). Sem placa NI, valide a aquisição com py_compile ou nidaqmx simulado.
- Comentários e mensagens em português, seguindo o estilo existente. Mudanças mínimas e focadas, sem refatorações
  além do pedido.
- Para os itens A1–A3, escreva um teste numérico curto (script em pasta temporária) que mostre o erro antes e a correção
  depois.
- Ao final, entregue um resumo por item: o que foi feito, o que foi pulado e por quê, e os resultados de validação.
```
