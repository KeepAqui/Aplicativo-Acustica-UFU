# Análise de coesão — comparação de espaçadores (6, 10 e 48 mm)

Data da análise: 2026-12-01 · App: `App Sonda Intensidade/` · Método: p-p / espectro cruzado (análise 9), NFFT 4096, 50 % de overlap, banda global 50–2000 Hz, ρ = 1,225 kg/m³, fs = 16384 Hz.

Dados de origem: `codigos_sonda_indensidade_jose/mediçao_09-10-2026/{6mm,10mm,48mm}` (campo "aberto" = livre e reverberante, `aq1`/`aq2`, normal + swap, sem microfone de referência). Base de comparação: `Aquisicao Sonda Intensidade Python/dados` ("Arquivos Padrão").

## 1. Histórico: problema encontrado e corrigido

- A entrada antiga "Espaçador 6 mm" tinha exatamente os valores do 10 mm (CL 84,48 / CR 62,46 dB) e apontava para uma pasta `...\Dados` inexistente → registrada com arquivos errados.
- Causas: `CampoAberto` não era reconhecido como campo livre (mapeamento manual propenso a erro); `d` único global (0,01 m) para todos os espaçadores; dedupe do histórico só por pasta (sobrescrevia); mapeamento manual não salvo.
- Correções feitas no app: reconhecimento de `aberto`/`open`; `d` detectado do nome da pasta (`NNmm`); histórico guarda arquivos + `d` e não sobrescreve entradas com arquivos/`d` diferentes; coluna `d [mm]`; legenda e tabela da comparação com `d`; aviso de totais idênticos; Δ da tabela calculado por condição; pan/zoom nos gráficos.
- As entradas antigas (6, 10, 48 mm) foram geradas com o código antigo e devem ser excluídas e refeitas.

## 2. Totais corretos por espaçador (50–2000 Hz, `d` = nominal)

| Espaçador | d (m) | Sonda CL (dB) | Intens. CL (dB) | Sonda CR (dB) | Intens. CR (dB) |
|---|---|---|---|---|---|
| 6 mm  | 0,006 | 84,42 | 85,18 | 77,07 | 53,83 |
| 10 mm | 0,010 | 84,46 | 84,48 | 77,15 | 62,46 |
| 48 mm | 0,048 | 84,50 | 83,61 | 77,13 | 62,52 |
| Padrão (`dados/`) | 0,010 | 85,05 (ref. 85,15) | 85,63 | 90,03 (ref. 90,18) | 87,61 |

Os valores do padrão batem com os esperados da `05_analise_9.py` (ref. 85,15 / 90,18 dB; intensidade 85,63 / 87,61 dB).

## 3. Resultados por banda de 1/3 de oitava (100–2000 Hz)

Bandas: 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000 Hz.

### Campo livre — ΔpI = Lp − LI (dB)
| d | 100 | 125 | 160 | 200 | 250 | 315 | 400 | 500 | 630 | 800 | 1000 | 1250 | 1600 | 2000 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6 mm  | -1,6 | -1,0 | -0,3 | -0,5 | -1,6 | -0,7 | -0,6 | -0,8 | -0,9 | -0,7 | -0,7 | -0,6 | -0,7 | -0,8 |
| 10 mm | -1,3 | -0,2 | 0,5 | 0,2 | -0,9 | 0,0 | 0,1 | 0,0 | -0,2 | 0,0 | 0,1 | 0,1 | 0,0 | -0,1 |
| 48 mm | -0,5 | 0,7 | 1,3 | 1,0 | -0,1 | 0,7 | 0,8 | 0,7 | 0,6 | 0,9 | 1,1 | 1,5 | 1,9 | 12,8 |

### Campo reverberante — ΔpI (dB)
| d | 100 | 125 | 160 | 200 | 250 | 315 | 400 | 500 | 630 | 800 | 1000 | 1250 | 1600 | 2000 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6 mm  | 6,7 | 8,0 | 8,4 | 7,8 | 7,3 | 8,8 | 7,6 | 15,1 | 17,7 | 14,4 | 15,1 | 27,2 | 25,5 | 18,1 |
| 10 mm | 7,7 | 9,1 | 23,3 | 7,8 | 7,3 | 10,4 | 9,0 | 13,3 | 12,6 | 15,7 | 16,1 | 22,5 | 19,1 | 14,1 |
| 48 mm | 12,0 | 14,2 | 13,2 | 8,1 | 7,9 | 11,2 | 10,9 | 16,5 | 18,9 | 15,5 | 15,2 | 21,0 | 21,1 | 14,4 |

Coerência (1/3 de oitava): 1,0 na maioria das bandas; 0,7–0,9 acima de 800 Hz em CR (6 e 48 mm).

## 4. Conclusões

**Coeso**
- Pressão da sonda consistente entre espaçadores (CL: 84,42–84,50 dB, Δ 0,1 dB; CR: 77,07–77,15 dB) → fonte/ambiente repetíveis.
- Dados padrão reproduzem a análise 9.
- Três espaçadores agora distintos.

**Atenção**
1. **Campo livre, intensidade × pressão:** esperado ΔpI ≈ 0. Só o 10 mm fecha (≈ 0). 6 mm: LI > Lp em ≈ 0,7 dB, quase constante em frequência (fisicamente impossível em onda plana → viés). 48 mm: LI < Lp em ≈ 0,8 dB. O desvio constante sugere `d` efetivo ≠ nominal (distância real entre cápsulas) ou correção de fase do swap — **hipótese não verificada**, porque 6 e 48 mm erram em sentidos opostos.
2. **48 mm acima de 1,6 kHz:** limite do espaçamento ≈ c/(6d) ≈ 1,2 kHz. Banda de 1600 Hz tem erro esperado (ΔpI 1,9 dB); banda de 2000 Hz colapsa (LI 54,8 dB, ΔpI 12,8 dB) e a intensidade por bin muda de sinal entre 1,5 e 2,3 kHz. O total global quase não é afetado (bandas graves dominam), mas o ΔpI nessa região não é leitura física.
3. **Campo reverberante, intensidade:** 53,8 / 62,5 / 62,5 dB, ΔpI de 7 a 27 dB, sem tendência com `d` → reflete o piso de erro de fase (intensidade líquida real ≈ 0), variável entre aquisições. Não usar esses totais para comparar espaçadores. O app não calcula o índice de pressão-intensidade residual (δpI0).
4. **Sensibilidade:** as três entradas usam `sens1` = 19,9649 Pa/V; o padrão é 19,9549 (provável digitação). Efeito de 0,004 dB (desprezível). `config.json` guarda 19,9649.
5. **Sem referência** nas pastas 6/10/48 mm → colunas "Ref" vazias; nível absoluto não validado.

## 5. Recomendações / próximos passos
- Validar `d` efetivo pelo campo livre (10 mm fecha). Considerar uma gravação extra do 6 mm e conferir a correção de fase (swap).
- Comparar campo reverberante só via δpI0 (a implementar na aba de comparação), não pelos totais de intensidade.
- Limitar a leitura do 48 mm a ≤ 1,2 kHz.
- Conferir `sens1` (19,9649 vs 19,9549).
- Refazer as entradas antigas do histórico com o app corrigido.

## 6. Reprodução
```python
from pathlib import Path
from nucleo import analise9
from nucleo.dados import mapear_pasta, detectar_espacador
B = Path("../codigos_sonda_indensidade_jose/mediçao_09-10-2026")
for s in ("6mm", "10mm", "48mm"):
    m = mapear_pasta(B / s); d = detectar_espacador(B / s, m)
    r = analise9.analisar(m, 19.9549, 21.6398, d, 4096, 16384, fmin=50, fmax=2000)
    print(s, d, {c: r[c]["totais"] for c in ("CL", "CR")})
```
(executar dentro de `App Sonda Intensidade/`; usa `sens1` = 19,9549 — a diferença para 19,9649 é 0,004 dB.)
