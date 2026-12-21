"""
Isla que aprende - Día 6
Entrenamiento rápido: juega muchas partidas seguidas SIN dibujar nada.

Al acabar crea dos archivos:
  cerebro_q.json  -> la tabla Q aprendida (isla.py la carga al arrancar)
  historial.csv   -> una fila por partida (para la gráfica del día 7)

Siempre empieza desde cero y sobrescribe los archivos anteriores.

Ejecutar:  python entrenar.py
"""
import csv
import time

from isla import (Isla, Agente, CerebroQ, un_paso,
                  MAX_PASOS_PARTIDA, ARCHIVO_CEREBRO)

PARTIDAS = 1000
ARCHIVO_HISTORIAL = "historial.csv"
CADA_CUANTO_INFORMAR = 100


def main():
    isla = Isla()
    agente = Agente(isla)
    cerebro = CerebroQ()
    historial = []
    inicio = time.time()

    print(f"Entrenando {PARTIDAS} partidas (tope de {MAX_PASOS_PARTIDA} pasos)...")
    for partida in range(1, PARTIDAS + 1):
        agente.reiniciar()
        puntos = 0
        while not agente.partida_acabada():
            _, r = un_paso(agente, cerebro)
            puntos += r

        final = agente.causa_muerte if not agente.vivo else "sobrevive"
        historial.append({
            "partida": partida,
            "pasos": agente.pasos,
            "puntos": puntos,
            "final": final,
            "epsilon": round(cerebro.epsilon, 4),
        })
        cerebro.fin_de_partida()

        if partida % CADA_CUANTO_INFORMAR == 0:
            bloque = historial[-CADA_CUANTO_INFORMAR:]
            media = sum(h["pasos"] for h in bloque) / len(bloque)
            sobreviven = sum(h["final"] == "sobrevive" for h in bloque)
            print(f"  Partidas {partida - CADA_CUANTO_INFORMAR + 1:>4}-{partida:<4} | "
                  f"media {media:7.0f} pasos | sobreviven {sobreviven:>3}% | "
                  f"explora {cerebro.epsilon:.0%}")

    cerebro.guardar()
    with open(ARCHIVO_HISTORIAL, "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=historial[0].keys())
        escritor.writeheader()
        escritor.writerows(historial)

    print(f"\nHecho en {time.time() - inicio:.0f} s. "
          f"{len(cerebro.q)} estados aprendidos.")
    print(f"Guardado: {ARCHIVO_CEREBRO} y {ARCHIVO_HISTORIAL}")
    print("Ahora ejecuta  python isla.py  para ver al agente entrenado.")


if __name__ == "__main__":
    main()
