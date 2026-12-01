"""Funções de gráfico (`fn(ax, ctx)`) para os modos e para a comparação do histórico.

Modo B reproduz as 9 figuras da 05_analise_9.py (mesmos eixos, limites e títulos).
"""
import numpy as np
from matplotlib.ticker import FixedFormatter, FixedLocator

import tema
from nucleo.analise9 import CONDICOES, FC_NOMINAL, P0, I0

P = tema.P
ROT = {"CL": "Free Field (Outdoor)", "CR": "Reverberant Field (Indoor)"}


def _cores(par):
    return {"CL": P["CL2"] if par == 2 else P["CL"], "CR": P["CR2"] if par == 2 else P["CR"]}


def _db(x, ref):
    with np.errstate(divide="ignore", invalid="ignore"):
        return 10 * np.log10(x / ref)


def _nfft(R):
    return R["params"]["nfft"]


def _terco(ax):
    ax.set_xlim(40, 6000)
    ax.xaxis.set_major_locator(FixedLocator(FC_NOMINAL))
    ax.xaxis.set_major_formatter(FixedFormatter(["%g" % v for v in FC_NOMINAL]))
    ax.xaxis.set_minor_locator(FixedLocator([]))
    for t in ax.get_xticklabels():
        t.set_rotation(45)
        t.set_fontsize(8)


def _curvas(ax, R, chave, x="f", par=1, dB=None, marker=None, label_fmt=None):
    cor = _cores(par)
    n = 0
    for cond in CONDICOES:
        if cond in R and chave in R[cond]:
            y = R[cond][chave]
            if dB:
                y = dB(y)
            ax.plot(R[cond][x] if x != "fc" else R["fc"], y, color=cor[cond], marker=marker, ms=4,
                    label=(label_fmt or "{}").format(ROT[cond]))
            n += 1
    if n:
        ax.legend()
    else:
        ax.text(0.5, 0.5, "Sem dados para este gráfico", ha="center", va="center", transform=ax.transAxes,
                color=P["MUTED"])
    return n


# ----------------------------------------------------------------- Modo B (analise_9)
def f1_ref(ax, R):
    _curvas(ax, R, "G_ref", dB=lambda g: _db(g, P0 ** 2))
    ax.set(xlabel="Frequency [Hz]", ylabel="Sound Pressure Level [dB]", xlim=(0, 8100),
           title=f"Sound Pressure (Reference Mic) - Outdoor vs Indoor (NFFT = {_nfft(R)})")


def f2_sonda(ax, R):
    _curvas(ax, R, "G_sonda", dB=lambda g: _db(g, P0 ** 2))
    ax.set(xlabel="Frequency [Hz]", ylabel="Sound Pressure Level [dB]", xlim=(0, 8100),
           title=f"Sound Pressure (P-P Probe) - Outdoor vs Indoor (NFFT = {_nfft(R)})")


def f3_intensidade(ax, R):
    _curvas(ax, R, "I_bin", dB=lambda i: _db(np.abs(i), I0))
    ax.set(xlabel="Frequency [Hz]", ylabel="Intensity Level [dB]", xlim=(0, 8000),
           title=f"Sound Intensity per Bin (Fahy) - Outdoor vs Indoor (NFFT = {_nfft(R)})")


def f4a_coerencia(ax, R):
    _curvas(ax, R, "coe", par=2)
    ax.set(xlabel="Frequency [Hz]", ylabel="Coherence", xlim=(0, 8100), ylim=(0, 1.05),
           title=f"Probe Coherence - Outdoor vs Indoor (NFFT = {_nfft(R)})")
    if ax.get_legend():
        ax.legend(loc="lower left")


def f4b_fase(ax, R):
    _curvas(ax, R, "fase", par=2)
    ax.set(xlabel="Frequency [Hz]", ylabel="Phase [Degrees]", xlim=(0, 8100),
           title=f"Cross-Spectral Density Phase - Outdoor vs Indoor (NFFT = {_nfft(R)})")
    if ax.get_legend():
        ax.legend(loc="upper left")


def _terco_plot(ax, R, chave, titulo, ylabel, par=1, loc="lower left"):
    n = _curvas(ax, R, chave, x="fc", par=par, marker="o")
    ax.set_xscale("log")
    ax.set(xlabel="1/3 Octave Center Frequency [Hz]", ylabel=ylabel, title=titulo)
    _terco(ax)
    if n:
        ax.legend(loc=loc)


def f5_ref_terco(ax, R):
    _terco_plot(ax, R, "L_ref_1_3", "1/3 Octave: Sound Pressure (Ref Mic) - Outdoor vs Indoor",
                "Sound Pressure Level [dB]")


def f6_sonda_terco(ax, R):
    _terco_plot(ax, R, "L_sonda_1_3", "1/3 Octave: Sound Pressure (Corrected Probe) - Outdoor vs Indoor",
                "Sound Pressure Level [dB]")


def f7_int_terco(ax, R):
    _terco_plot(ax, R, "L_I_1_3", "1/3 Octave: Sound Intensity (Fahy) - Outdoor vs Indoor",
                "Intensity Level [dB]", loc="lower right")


def f8a_coe_terco(ax, R):
    _terco_plot(ax, R, "coe_1_3", "1/3 Octave: Probe Coherence - Outdoor vs Indoor", "Coherence", par=2)
    ax.set_ylim(0, 1.1)


def f8b_fase_terco(ax, R):
    _terco_plot(ax, R, "fase_1_3", "1/3 Octave: Cross-Spectral Phase - Outdoor vs Indoor",
                "Phase [Degrees]", par=2)
    ax.set_ylim(-60, 10)


def f9_dpi(ax, R):
    cor = _cores(1)
    conds = [c for c in CONDICOES if c in R and "dpI" in R[c]]
    x = np.arange(1, len(FC_NOMINAL) + 1)
    larg = 0.8 / max(len(conds), 1)
    for i, c in enumerate(conds):
        desl = (i - (len(conds) - 1) / 2) * larg
        ax.bar(x + desl, R[c]["dpI"], larg, color=cor[c], label=ROT[c])
    ax.axhline(14 - 7, ls="--", color=P["OK"], lw=1.5, label="ISO 9614 Engineering Limit (Hypothetical 7 dB)")
    ax.set_xticks(x)
    ax.set_xticklabels(["%g" % v for v in FC_NOMINAL], rotation=45, fontsize=8)
    ax.set(xlim=(0.5, len(FC_NOMINAL) + 0.5), xlabel="1/3 Octave Center Frequency [Hz]",
           ylabel=r"$\Delta_{pI}$ = $L_p$ - $L_I$ [dB]",
           title=r"Pressure-Intensity Field Indicator ($\Delta_{pI}$) - Reactivity of Field")
    ax.legend(loc="upper right")


# (título da sub-aba, nº de colunas, [funções]) — uma sub-aba por figura da analise_9
SUBABAS_B = [
    ("Fig 1 · Ref.", 1, [f1_ref]),
    ("Fig 2 · Sonda", 1, [f2_sonda]),
    ("Fig 3 · Intensidade", 1, [f3_intensidade]),
    ("Fig 4 · Coerência/Fase", 1, [f4a_coerencia, f4b_fase]),
    ("Fig 5 · Ref. 1/3", 1, [f5_ref_terco]),
    ("Fig 6 · Sonda 1/3", 1, [f6_sonda_terco]),
    ("Fig 7 · Int. 1/3", 1, [f7_int_terco]),
    ("Fig 8 · Coer./Fase 1/3", 1, [f8a_coe_terco, f8b_fase_terco]),
    ("Fig 9 · ΔpI", 1, [f9_dpi]),
]


# ----------------------------------------------------------------- Modos A / C / D
def a_alpha(ax, r):
    m = r["f"] >= 50
    ax.semilogx(r["f"][m], r["alpha"][m], color=P["CL"], lw=1.2, alpha=.8, label="Banda estreita")
    ax.plot(r["f_third"], r["alpha_third"], "o-", color=P["CL2"], ms=4, label="1/3 de oitava")
    ax.step(r["f_oct"], r["alpha_oct"], "s-", color=P["CR"], ms=5, where="mid", label="Oitava")
    if r.get("ref") is not None:
        ax.plot(r["ref"][:, 0], r["ref"][:, 1], "--", color=P["WARN"], label="Referência")
    ax.set(ylim=(0, 1.05), xlabel="Frequência (Hz)", ylabel="α", title="Coeficiente de absorção (in situ)")
    ax.legend()


def a_coe(ax, r):
    ax.semilogx(r["f"][r["f"] >= 50], r["gamma2"][r["f"] >= 50], color=P["CL2"])
    ax.axhline(0.9, ls="--", color=P["BAD"], lw=1.1)
    ax.set(ylim=(0, 1.05), xlabel="Frequência (Hz)", ylabel="γ²", title="Coerência (mín. direta/trocada)")


def a_z(ax, r):
    m = r["f"] >= 50
    ax.semilogx(r["f"][m], r["z"].real[m], color=P["CL"], label="Re{z}")
    ax.semilogx(r["f"][m], r["z"].imag[m], color=P["CR"], label="Im{z}")
    ax.set(ylim=(-10, 10), xlabel="Frequência (Hz)", ylabel="z/ρc", title="Impedância superficial normalizada")
    ax.legend()


def _fm(r):
    f = r["f"]
    return (f >= 20) & (f <= 8000)


def c_psd(ax, r):
    m = _fm(r)
    ax.semilogx(r["f"][m], r["psd1"][m], color=P["CL"], label="Mic 1")
    ax.semilogx(r["f"][m], r["psd2"][m], color=P["CR"], label="Mic 2" + (" (corr. Hc)" if r["corr"] else ""))
    top = max(r["psd1"][m].max(), r["psd2"][m].max())
    ax.set(ylim=(top - 90, top + 3), xlabel="Frequência (Hz)", ylabel="PSD (dB re 20 µPa²/Hz)",
           title="PSD — medição simples")
    ax.legend()


def c_spl(ax, r):
    m = _fm(r)
    ax.semilogx(r["f"][m], r["spl1"][m], color=P["CL"], label="Mic 1")
    ax.semilogx(r["f"][m], r["spl2"][m], color=P["CR"], label="Mic 2")
    top = max(r["spl1"][m].max(), r["spl2"][m].max())
    ax.set(ylim=(top - 90, top + 3), xlabel="Frequência (Hz)", ylabel="SPL (dB re 20 µPa)",
           title="SPL em banda estreita")
    ax.legend()


def c_terco(ax, r):
    x = np.arange(len(r["f_third"]))
    ax.plot(x, r["l3_1"], "o-", color=P["CL"], ms=4, label="Mic 1")
    ax.plot(x, r["l3_2"], "s-", color=P["CR"], ms=4, label="Mic 2")
    top = max(np.max(r["l3_1"]), np.max(r["l3_2"]))
    ax.set_xticks(x)
    ax.set_xticklabels(["%g" % v for v in r["f_third"]], rotation=60, fontsize=7)
    ax.set(ylim=(top - 60, top + 3), xlabel="Banda de 1/3 de oitava (Hz)", ylabel="SPL (dB re 20 µPa)",
           title=f"SPL em 1/3 de oitava — global: {r['tot1']:.1f} / {r['tot2']:.1f} dB")
    ax.legend()


def d_ganho(ax, r):
    m = (r["f"] >= 20) & (r["f"] <= 8000)
    ax.semilogx(r["f"][m], r["gain_db"][m], color=P["CL"])
    ax.axhline(0, color=P["BORDER"], lw=.8)
    ax.set(xlabel="Frequência (Hz)", ylabel="|Hc| (dB)", title="Calibração cruzada — erro de ganho")


def d_fase(ax, r):
    m = (r["f"] >= 20) & (r["f"] <= 8000)
    ax.semilogx(r["f"][m], r["phase_deg"][m], color=P["CR"])
    ax.axhline(0, color=P["BORDER"], lw=.8)
    ax.set(xlabel="Frequência (Hz)", ylabel="∠Hc (graus)", title="Calibração cruzada — erro de fase")


def d_coe(ax, r):
    m = (r["f"] >= 20) & (r["f"] <= 8000)
    ax.semilogx(r["f"][m], r["gamma2"][m], color=P["CL2"], label="γ² (mín. D/S)")
    ax.axhline(0.9, ls="--", color=P["BAD"], lw=1.2, label="γ² = 0,9")
    ax.set(ylim=(0, 1.05), xlabel="Frequência (Hz)", ylabel="γ²", title="Coerência")
    ax.legend()


SUBABAS = {
    "A": [("Absorção in situ", 2, [a_alpha, a_coe, a_z])],
    "C": [("Medição simples", 2, [c_psd, c_spl, c_terco])],
    "D": [("Calibração cruzada", 2, [d_ganho, d_fase, d_coe])],
}


# ----------------------------------------------------------------- comparação de aquisições
# ctx = {"itens": [(nome, R), ...]}; cada item pode ter CL e/ou CR
def _comp(ax, ctx, chave, titulo, ylabel, x="fc", dB=None, ylim=None, terco=True):
    pal = [P["CL"], P["CR"], P["CL2"], P["CR2"], P["WARN"], P["ACC2"]]
    estilos = {"CL": "-", "CR": "--"}
    k = 0
    for nome, R in ctx["itens"]:
        cor = pal[k % len(pal)]
        k += 1
        for cond in CONDICOES:
            if cond in R and chave in R[cond]:
                y = R[cond][chave]
                y = dB(y) if dB else y
                xs = R["fc"] if x == "fc" else R[cond][x]
                d = R.get("params", {}).get("d")
                ax.plot(xs, y, estilos[cond], color=cor, marker="o" if x == "fc" else None, ms=3.5,
                        label=f"{nome}" + (f" · d={d * 1000:g} mm" if d else "") + f" · {cond}")
    if x == "fc":
        ax.set_xscale("log")
        ax.set_xlabel("1/3 Octave Center Frequency [Hz]")
        if terco:
            _terco(ax)
    else:
        ax.set_xlabel("Frequency [Hz]")
        ax.set_xlim(0, 8100)
    ax.set(ylabel=ylabel, title=titulo)
    if ylim:
        ax.set_ylim(*ylim)
    if ax.get_legend_handles_labels()[0]:
        ax.legend(ncol=2, fontsize=8)


def cmp_ref(ax, c):
    _comp(ax, c, "L_ref_1_3", "Referência — 1/3 de oitava", "SPL [dB]")


def cmp_sonda(ax, c):
    _comp(ax, c, "L_sonda_1_3", "Sonda (pressão corrigida) — 1/3 de oitava", "SPL [dB]")


def cmp_int(ax, c):
    _comp(ax, c, "L_I_1_3", "Intensidade (Fahy) — 1/3 de oitava", "Intensity Level [dB]")


def cmp_dpi(ax, c):
    _comp(ax, c, "dpI", "ΔpI = Lp − LI", "ΔpI [dB]")
    ax.axhline(7, ls=":", color=P["OK"], lw=1.2)


def cmp_coe(ax, c):
    _comp(ax, c, "coe_1_3", "Coerência da sonda — 1/3 de oitava", "Coherence", ylim=(0, 1.1))


def cmp_espectro(ax, c):
    _comp(ax, c, "G_sonda", "Espectro da sonda (banda estreita)", "SPL [dB]", x="f", dB=lambda g: _db(g, P0 ** 2))


SUBABAS_COMP = [("Sonda 1/3", 1, [cmp_sonda]), ("Intensidade 1/3", 1, [cmp_int]), ("Referência 1/3", 1, [cmp_ref]),
                ("ΔpI", 1, [cmp_dpi]), ("Coerência", 1, [cmp_coe]), ("Espectro da sonda", 1, [cmp_espectro])]
