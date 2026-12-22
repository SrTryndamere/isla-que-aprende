"""
Isla que aprende v2 - Paso 2
Entrena al agente en la isla de 40x40 casillas, sin dibujar nada.

Lee:
  mapa.json         las casillas (lo calcula index.html a partir del relieve)
Crea:
  cerebro3d.json    la tabla Q y las reglas (index.html lo carga para mover al agente)
  historial3d.csv   cómo ha ido cada bloque de 1.000 partidas

No usa ni toca nada de la v1.

Ejecutar:  python 3d/entrenar3d.py             (tarda unos minutos)
           python 3d/entrenar3d.py --semilla 5  (otro entrenamiento distinto)
"""
import argparse
import csv
import json
import random
import time
from pathlib import Path

CARPETA = Path(__file__).parent      # así funciona desde cualquier carpeta

# Las 5 acciones, en el mismo orden que la v1: la columna i de la tabla Q
ACCIONES = [(0, -1), (0, 1), (-1, 0), (1, 0), (0, 0)]      # arriba, abajo, izquierda, derecha, sentarse

# Las reglas se guardan junto al cerebro, para que la página use exactamente
# las mismas con las que ha aprendido.
REGLAS = {
    "maximo": 100,           # con 100 de hambre o de sed, muere
    "sube_hambre": 0.25,     # la cuarta parte que en la v1: los pasos son
    "sube_sed": 0.5,         # cuatro veces más cortos
    "quita_comer": 50,
    "quita_beber": 60,
    "niveles": 4,            # percibe el hambre y la sed en 4 niveles
}
RECOMPENSA_VIVO = 1
RECOMPENSA_MUERTE = -100

PARTIDAS = 100_000
MAX_PASOS = 3_000            # 2.000 pasos de la v1 x 4
BLOQUE = 1_000               # cada cuántas partidas informa

GAMMA = 0.97
EPSILON_INICIAL, EPSILON_MINIMO, DECAIMIENTO = 1.0, 0.05, 0.999
# α baja en línea recta durante el entrenamiento: al principio aprende rápido y
# al final apenas retoca. Con α fijo, una mala racha borraba lo ya aprendido.
ALFA_INICIAL, ALFA_FINAL = 0.1, 0.001


class Isla:
    """El mapa, con los movimientos ya calculados. Numera las casillas pisables
    0, 1, 2... porque una lista es más rápida que buscar por (x, y)."""

    def __init__(self, mapa):
        self.casillas = [(x, y) for y, fila in enumerate(mapa)
                         for x, t in enumerate(fila) if t not in "~#"]
        numero = {c: n for n, c in enumerate(self.casillas)}
        self.tipo = [mapa[y][x] for x, y in self.casillas]
        self.salidas = [n for n, t in enumerate(self.tipo) if t == "."]
        # destino[n][a]: a dónde llega desde n con la acción a (si choca, no se mueve)
        self.destino = [[numero.get((x + dx, y + dy), n) for dx, dy in ACCIONES]
                        for n, (x, y) in enumerate(self.casillas)]


def nivel(valor):
    n = REGLAS["niveles"]
    return min(n - 1, int(valor * n / REGLAS["maximo"]))


def jugar(isla, q, salida, epsilon, alfa):
    """Una partida completa. q[casilla][hambre][sed] = valor de cada acción.
    Con alfa = 0 solo juega, no aprende. Devuelve (pasos, final)."""
    # Copias locales: Python las lee más rápido, y esto se repite 100 millones de veces
    maximo, sube_hambre, sube_sed = REGLAS["maximo"], REGLAS["sube_hambre"], REGLAS["sube_sed"]
    quita_comer, quita_beber = REGLAS["quita_comer"], REGLAS["quita_beber"]
    tipo, destino, azar = isla.tipo, isla.destino, random.random

    casilla, hambre, sed = salida, 0.0, 0.0
    valores = q[casilla][0][0]
    for pasos in range(1, MAX_PASOS + 1):
        # Decidir (ε-greedy); si hay empate, al azar entre las mejores
        if azar() < epsilon:
            accion = int(azar() * len(ACCIONES))
        else:
            mejor = max(valores)
            accion = valores.index(mejor)
            if valores.count(mejor) > 1:
                accion = random.choice([a for a in range(len(ACCIONES)) if valores[a] == mejor])

        # Actuar
        casilla = destino[casilla][accion]
        hambre += sube_hambre
        sed += sube_sed
        if tipo[casilla] == "C":
            hambre = max(0.0, hambre - quita_comer)
        elif tipo[casilla] == "A":
            sed = max(0.0, sed - quita_beber)

        # Aprender: Q(s,a) <- Q(s,a) + α (r + γ max Q(s',·) - Q(s,a))
        if hambre >= maximo or sed >= maximo:
            valores[accion] += alfa * (RECOMPENSA_MUERTE - valores[accion])
            return pasos, "hambre" if hambre >= maximo else "sed"
        nuevos = q[casilla][nivel(hambre)][nivel(sed)]
        if alfa:
            objetivo = RECOMPENSA_VIVO + GAMMA * max(nuevos)
            valores[accion] += alfa * (objetivo - valores[accion])
        valores = nuevos
    return MAX_PASOS, "sobrevive"      # sigue vivo: el tope no es un final de verdad


def examen(isla, q, epsilon):
    """Una partida desde cada casilla de suelo, sin aprender. % que sobrevive."""
    finales = [jugar(isla, q, s, epsilon, 0)[1] for s in isla.salidas]
    return 100 * finales.count("sobrevive") / len(finales)


def guardar(isla, q, epsilon):
    tabla = {f"{x},{y},{h},{s}": q[n][h][s]
             for n, (x, y) in enumerate(isla.casillas)
             for h in range(REGLAS["niveles"]) for s in range(REGLAS["niveles"])
             if any(q[n][h][s])}
    with open(CARPETA / "cerebro3d.json", "w", encoding="utf-8") as f:
        json.dump({"reglas": REGLAS, "epsilon": epsilon, "q": tabla}, f)
    return len(tabla)


def main():
    opciones = argparse.ArgumentParser()
    opciones.add_argument("--semilla", type=int, default=1)
    random.seed(opciones.parse_args().semilla)

    isla = Isla(json.loads((CARPETA / "mapa.json").read_text(encoding="utf-8")))
    n = REGLAS["niveles"]
    q = [[[[0.0] * len(ACCIONES) for _ in range(n)] for _ in range(n)] for _ in isla.casillas]
    print(f"{len(isla.casillas)} casillas, {len(isla.casillas) * n * n} estados. "
          f"Entrenando {PARTIDAS} partidas...")

    epsilon, historial, bloque, inicio = EPSILON_INICIAL, [], [], time.time()
    for partida in range(1, PARTIDAS + 1):
        alfa = ALFA_INICIAL + (ALFA_FINAL - ALFA_INICIAL) * partida / PARTIDAS
        bloque.append(jugar(isla, q, random.choice(isla.salidas), epsilon, alfa))
        epsilon = max(EPSILON_MINIMO, epsilon * DECAIMIENTO)
        if partida % BLOQUE == 0:
            fila = {
                "partida": partida,
                "media_pasos": round(sum(p for p, _ in bloque) / BLOQUE),
                "sobreviven_%": round(100 * sum(f == "sobrevive" for _, f in bloque) / BLOQUE, 1),
                "epsilon": round(epsilon, 3),
                "alfa": round(alfa, 4),
            }
            historial.append(fila)
            bloque = []
            print(f"  {partida:>6} partidas | media {fila['media_pasos']:>5} pasos | "
                  f"sobreviven {fila['sobreviven_%']:>5} % | explora {epsilon:.0%} | "
                  f"{time.time() - inicio:.0f} s", flush=True)

    estados = guardar(isla, q, epsilon)
    with open(CARPETA / "historial3d.csv", "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=historial[0].keys())
        escritor.writeheader()
        escritor.writerows(historial)

    print(f"\nGuardado cerebro3d.json ({estados} estados aprendidos) e historial3d.csv")
    print("Examen: una partida desde cada casilla de suelo, sin aprender")
    print(f"  sin explorar:     sobrevive el {examen(isla, q, 0):.0f} %")
    print(f"  explorando {epsilon:.0%}:    sobrevive el {examen(isla, q, epsilon):.0f} %")


if __name__ == "__main__":
    main()
