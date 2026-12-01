"""PASSO 3 - Medir com a sonda (2 microfones, ruído rosa). Por condição, são DUAS gravações:

  a) posição normal:                  python 03_adquire_sonda_2_microfones.py --condicao livre
  b) microfones trocados (swap):      python 03_adquire_sonda_2_microfones.py --condicao livre --swap
     (troque fisicamente os dois microfones de posição antes de gravar; serve para corrigir o
      descasamento de fase entre canais)

Repita para --condicao reverberante. Arquivos gerados em dados/ (em volts):
  Ruido_Rosa_CampoLivre_aq1_spacB_c1.txt / _c2.txt        (normal)
  Ruido_Rosa_CampoLivre_aq1_spacB_c1s.txt / _c2s.txt      (swap)
Baseado em adquire_pressao_2_microfonesneo.m (canais c1=ai0 e c2=ai2, fs=16384 Hz).
"""
import argparse

from aquisicao import adquirir, caminho_saida, mostrar, salvar

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--condicao", choices=["livre", "reverberante"], required=True)
ap.add_argument("--swap", action="store_true", help="gravação com os microfones trocados (sufixo s)")
ap.add_argument("--aq", type=int, default=1, help="número da aquisição (padrão 1)")
ap.add_argument("--duracao", type=float, default=20.0, help="segundos (padrão 20)")
ap.add_argument("--dispositivo", default="Dev1")
ap.add_argument("--sobrescrever", action="store_true")
a = ap.parse_args()

campo = "CampoLivre" if a.condicao == "livre" else "CampoReverberante"
suf = "s" if a.swap else ""
base = f"Ruido_Rosa_{campo}_aq{a.aq}_spacB"
saidas = [caminho_saida(f"{base}_c1{suf}.txt", a.sobrescrever),
          caminho_saida(f"{base}_c2{suf}.txt", a.sobrescrever)]

tempo, (c1, c2) = adquirir(["c1", "c2"], a.duracao, a.dispositivo)
salvar(saidas[0], tempo, c1, "  ")
salvar(saidas[1], tempo, c2, "  ")
mostrar(tempo, [c1, c2], ["Canal 1", "Canal 2"])
if not a.swap:
    print("Próximo: troque os microfones de posição e rode de novo com --swap")
else:
    print("Próximo: outra condição, ou 04_adquire_pressao_referencia.py")
