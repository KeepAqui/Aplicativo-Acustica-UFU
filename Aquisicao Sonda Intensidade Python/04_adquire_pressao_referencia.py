"""PASSO 4 - Gravar o microfone de referência (1 microfone de pressão), uma vez por condição:

    python 04_adquire_pressao_referencia.py --condicao livre
    python 04_adquire_pressao_referencia.py --condicao reverberante

Salva dados/Ruido_Rosa_CampoLivre_aq2Pressao_c1.txt (ou CampoReverberante), em volts. A análise usa o
microfone c1 (sensibilidade1) para este arquivo. Baseado em adquire_pressao_sonora.m.
"""
import argparse

from aquisicao import adquirir, caminho_saida, mostrar, salvar

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--condicao", choices=["livre", "reverberante"], required=True)
ap.add_argument("--aq", type=int, default=2, help="número da aquisição (padrão 2, como espera o 05_analise_9)")
ap.add_argument("--canal", choices=["c1", "c2"], default="c1", help="canal do microfone de referência (padrão c1=ai0)")
ap.add_argument("--duracao", type=float, default=10.0)
ap.add_argument("--dispositivo", default="Dev1")
ap.add_argument("--sobrescrever", action="store_true")
a = ap.parse_args()

campo = "CampoLivre" if a.condicao == "livre" else "CampoReverberante"
saida = caminho_saida(f"Ruido_Rosa_{campo}_aq{a.aq}Pressao_c1.txt", a.sobrescrever)

tempo, (sinal,) = adquirir([a.canal], a.duracao, a.dispositivo)
salvar(saida, tempo, sinal)
mostrar(tempo, [sinal], [f"Microfone de referência - {a.condicao}"])
print("Próximo: python 05_analise_9.py")
