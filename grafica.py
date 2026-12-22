"""
Isla que aprende - Día 7
Gráfica de supervivencia: ¿aprende de verdad o es casualidad?

Lee historial.csv (lo crea entrenar.py) y lo compara con un agente que se
mueve al azar jugando el mismo número de partidas en la misma isla.

Ejecutar:  python grafica.py      -> crea grafica_supervivencia.png
"""
import csv
import random

import matplotlib
matplotlib.use("Agg")          # dibuja en un archivo, sin abrir ventana
import matplotlib.pyplot as plt

from isla import Isla, Agente, LISTA_ACCIONES, MAX_PASOS_PARTIDA

ARCHIVO_HISTORIAL = "historial.csv"
ARCHIVO_GRAFICA = "grafica_supervivencia.png"
VENTANA = 50   # media móvil: cada punto es la media de las últimas 50 partidas

# Colores
AZUL = "#257de0"           # agente que aprende
AZUL_CLARO = "#b6d5f8"     # sus partidas sueltas
NARANJA = "#f47230"        # agente al azar
TEXTO = "#191919"
TEXTO_SUAVE = "#666666"
REJILLA = "#e6e6e6"


def leer_historial(ruta=ARCHIVO_HISTORIAL):
    with open(ruta, encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    pasos = [int(f["pasos"]) for f in filas]
    epsilon = [float(f["epsilon"]) for f in filas]
    return pasos, epsilon


def jugar_al_azar(partidas):
    """El agente del día 3: mismas reglas, mismo tope, pero sin cerebro."""
    isla = Isla()
    agente = Agente(isla)
    pasos = []
    for _ in range(partidas):
        agente.reiniciar()
        while not agente.partida_acabada():
            agente.paso(random.choice(LISTA_ACCIONES))
        pasos.append(agente.pasos)
    return pasos


def media_movil(valores, ventana=VENTANA):
    """Suaviza el ruido: la media de las últimas `ventana` partidas."""
    resultado = []
    suma = 0
    for i, v in enumerate(valores):
        suma += v
        if i >= ventana:
            suma -= valores[i - ventana]
        resultado.append(suma / min(i + 1, ventana))
    return resultado


def estilo(ax):
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color(REJILLA)
    ax.tick_params(colors=TEXTO_SUAVE, labelsize=9)
    ax.grid(axis="y", color=REJILLA, linewidth=0.8)
    ax.set_axisbelow(True)


def main():
    pasos_q, epsilon = leer_historial()
    n = len(pasos_q)
    print(f"Leídas {n} partidas. Jugando {n} partidas al azar para comparar...")
    pasos_azar = jugar_al_azar(n)

    partidas = range(1, n + 1)
    media_q = media_movil(pasos_q)
    media_azar = media_movil(pasos_azar)

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(10, 7), sharex=True,
        gridspec_kw={"height_ratios": [3, 1], "hspace": 0.12})

    # --- Arriba: pasos que sobrevive en cada partida ---
    ax1.scatter(partidas, pasos_q, s=6, color=AZUL_CLARO, linewidths=0,
                label="Cada partida (aprende)")
    ax1.plot(partidas, media_azar, color=NARANJA, linewidth=2,
             label=f"Al azar (media de {VENTANA})")
    ax1.plot(partidas, media_q, color=AZUL, linewidth=2,
             label=f"Q-learning (media de {VENTANA})")
    ax1.axhline(MAX_PASOS_PARTIDA, color=TEXTO_SUAVE, linewidth=1, linestyle="--")
    ax1.text(5, MAX_PASOS_PARTIDA + 25, f"tope de {MAX_PASOS_PARTIDA} pasos",
             va="bottom", fontsize=9, color=TEXTO_SUAVE)

    # Etiquetas directas al final de cada línea
    ax1.text(n + 8, media_q[-1], f"Q-learning\n{media_q[-1]:.0f} pasos",
             va="center", fontsize=9, color=TEXTO)
    ax1.text(n + 8, media_azar[-1], f"Al azar\n{media_azar[-1]:.0f} pasos",
             va="center", fontsize=9, color=TEXTO)

    ax1.set_ylabel("Pasos sobrevividos", color=TEXTO)
    ax1.set_ylim(0, MAX_PASOS_PARTIDA * 1.08)
    ax1.set_title("¿Aprende o es casualidad?", loc="left", fontsize=14,
                  color=TEXTO, fontweight="bold")
    ax1.legend(loc="upper left", bbox_to_anchor=(0.0, 0.86), frameon=False, fontsize=9, markerscale=3)
    estilo(ax1)

    # --- Abajo: cuánto explora (epsilon) ---
    ax2.plot(partidas, [e * 100 for e in epsilon], color=AZUL, linewidth=2)
    ax2.set_ylabel("Explora (%)", color=TEXTO)
    ax2.set_ylim(0, 105)
    ax2.set_xlabel("Partida", color=TEXTO)
    estilo(ax2)

    ax2.set_xlim(0, n * 1.12)   # hueco a la derecha para las etiquetas
    fig.savefig(ARCHIVO_GRAFICA, dpi=150, bbox_inches="tight", facecolor="white")

    print(f"Últimas {VENTANA} partidas: Q-learning {media_q[-1]:.0f} pasos de media, "
          f"al azar {media_azar[-1]:.0f}  (x{media_q[-1] / media_azar[-1]:.1f})")
    print(f"Guardada: {ARCHIVO_GRAFICA}")


if __name__ == "__main__":
    main()
