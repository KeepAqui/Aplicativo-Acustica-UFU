"""PASSO 1 - Gravar o calibrador (114 dB) em um microfone por vez.

Coloque o calibrador no microfone e rode:
    python 01_adquire_calibrador.py --canal c1
    python 01_adquire_calibrador.py --canal c2      (depois de mover o calibrador para o outro microfone)

Salva dados/X114_c1.txt (ou X114_c2.txt), em volts. Baseado em adquire_pressao_sonora.m.
"""
import argparse

from aquisicao import adquirir, caminho_saida, mostrar, salvar

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--canal", choices=["c1", "c2"], required=True, help="microfone com o calibrador (c1=ai0, c2=ai2)")
ap.add_argument("--duracao", type=float, default=10.0, help="segundos (padrão 10)")
ap.add_argument("--dispositivo", default="Dev1", help="nome da placa NI (padrão Dev1)")
ap.add_argument("--sobrescrever", action="store_true", help="permite regravar um arquivo existente")
a = ap.parse_args()

saida = caminho_saida(f"X114_{a.canal}.txt", a.sobrescrever)
tempo, (sinal,) = adquirir([a.canal], a.duracao, a.dispositivo)
salvar(saida, tempo, sinal)
mostrar(tempo, [sinal], [f"Calibrador 114 dB - {a.canal}"])
print("Próximo passo: python 02_calibra_mic.py --canal", a.canal)
