"""
DQN en la isla de 10x10: una red neuronal en lugar de la tabla Q.
Usa la Isla y el Agente de la v1 (isla.py), sin tocarlos.

Ejecutar:  python red/dqn.py             (guarda red/cerebro.pt)
           python red/dqn.py --semilla 5
"""
import argparse
import copy
import random
import sys
import time
from collections import deque
from pathlib import Path

import torch
from torch import nn

CARPETA = Path(__file__).parent
sys.path.append(str(CARPETA.parent))        # para encontrar isla.py
from isla import Isla, Agente, LISTA_ACCIONES

PASOS = 300_000
VIDA_MAXIMA = 1_000          # pasos; luego empieza otra partida
GAMMA = 0.99
LOTE = 64                    # recuerdos que repasa cada vez
CADA_CUANTO_APRENDE = 4      # pasos
CADA_CUANTO_COPIA = 1_000    # pasos

torch.set_num_threads(1)     # con redes pequeñas, un solo hilo va más rápido


def crear_red():
    return nn.Sequential(
        nn.Linear(4, 64), nn.ReLU(),
        nn.Linear(64, 64), nn.ReLU(),
        nn.Linear(64, 4),
    )


def percibir(agente):
    """Los 4 números que entran en la red, pequeños."""
    return [agente.x / 10, agente.y / 10, agente.hambre / 100, agente.sed / 100]


def elegir(red, situacion, epsilon):
    if random.random() < epsilon:
        return random.randrange(4)
    with torch.no_grad():                   # solo pensar, sin aprender
        return red(torch.tensor(situacion)).argmax().item()


def aprender(red, copia, corrector, memoria):
    recuerdos = random.sample(memoria, LOTE)
    antes, accion, premio, despues, muerto = map(torch.tensor, zip(*recuerdos))

    # Lo que la red cree que valía cada acción que hizo
    respuesta = red(antes)[range(LOTE), accion]

    # Lo que debería valer: premio + futuro (si ha muerto, no hay futuro)
    with torch.no_grad():
        futuro = copia(despues).max(dim=1).values
        objetivo = premio + GAMMA * futuro * (1 - muerto)

    fallo = ((objetivo - respuesta) ** 2).mean()
    corrector.zero_grad()
    fallo.backward()
    corrector.step()


def examen(red, isla, epsilon, tope=2_000):
    """Una partida desde cada casilla de tierra. % que sobrevive."""
    agente, vivos = Agente(isla), 0
    salidas = isla.posiciones(".")
    for x, y in salidas:
        agente.reiniciar()
        agente.x, agente.y = x, y
        while agente.vivo and agente.pasos < tope:
            agente.paso(LISTA_ACCIONES[elegir(red, percibir(agente), epsilon)])
        vivos += agente.vivo
    return 100 * vivos / len(salidas)


def main():
    opciones = argparse.ArgumentParser()
    opciones.add_argument("--semilla", type=int, default=1)
    semilla = opciones.parse_args().semilla
    random.seed(semilla)
    torch.manual_seed(semilla)

    isla = Isla()
    agente = Agente(isla)
    red = crear_red()
    copia = copy.deepcopy(red)
    corrector = torch.optim.Adam(red.parameters(), lr=0.001)
    ritmo = torch.optim.lr_scheduler.LambdaLR(corrector, lambda n: 1 - 0.95 * n / (PASOS / CADA_CUANTO_APRENDE))
    memoria = deque(maxlen=100_000)
    inicio, muertes = time.time(), 0

    for paso in range(1, PASOS + 1):
        epsilon = max(0.05, 1 - paso / (PASOS * 0.3))

        antes = percibir(agente)
        accion = elegir(red, antes, epsilon)
        agente.paso(LISTA_ACCIONES[accion])
        premio = 0.01 if agente.vivo else -1.0        # +1 y -100, divididos entre 100
        memoria.append((antes, accion, premio, percibir(agente), float(not agente.vivo)))

        if not agente.vivo or agente.pasos >= VIDA_MAXIMA:
            muertes += not agente.vivo
            agente.reiniciar()
        if paso > 1_000 and paso % CADA_CUANTO_APRENDE == 0:
            aprender(red, copia, corrector, memoria)
            ritmo.step()
        if paso % CADA_CUANTO_COPIA == 0:
            copia.load_state_dict(red.state_dict())
        if paso % 30_000 == 0:
            print(f"paso {paso:>6} | explora {epsilon:4.0%} | muertes {muertes:>4} | {time.time() - inicio:.0f} s", flush=True)
            muertes = 0

    torch.save(red.state_dict(), CARPETA / "cerebro.pt")
    print(f"Examen: sobrevive el {examen(red, isla, 0):.0f} % sin explorar "
          f"y el {examen(red, isla, 0.05):.0f} % explorando un 5 %")


if __name__ == "__main__":
    main()
