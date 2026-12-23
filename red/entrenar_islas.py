"""
DQN en islas al azar: aprende a sobrevivir en islas que no ha visto nunca.
Lo que percibe el agente está en ojos.py.

Ejecutar:  python red/entrenar_islas.py             (guarda red/cerebro_islas.pt)
           python red/entrenar_islas.py --semilla 5
"""
import argparse
import copy
import random
import time
from pathlib import Path

import torch
from torch import nn

from islas import isla_al_azar, isla_original, islas_de_la_pagina, VECINAS
from ojos import percibir

ACCIONES = VECINAS + [(0, 0)]      # arriba, abajo, izquierda, derecha, sentarse

PASOS = 2_000_000
AGENTES = 32                 # viven a la vez, cada uno en su isla: así va más rápido
ISLAS = 400                  # distintas, para entrenar
VIDA_MAXIMA = 1_000
GAMMA = 0.99
LOTE = 64                    # recuerdos que repasa cada vez
REPASOS = 4                  # veces que repasa en cada vuelta
MEMORIA = 200_000
CADA_CUANTO_COPIA = 2_000    # pasos

torch.set_num_threads(1)


class Agente:
    def __init__(self, isla, hambre=0, sed=0):
        self.isla = isla
        self.x, self.y = random.choice(isla.suelo)
        self.hambre, self.sed, self.pasos, self.vivo = hambre, sed, 0, True

    def percibir(self):
        return percibir(self.isla, self.x, self.y, self.hambre, self.sed)

    def paso(self, accion):
        dx, dy = ACCIONES[accion]
        if not self.isla.bloqueada(self.x + dx, self.y + dy):
            self.x += dx
            self.y += dy
        self.pasos += 1
        self.hambre += 0.25
        self.sed += 0.5
        casilla = self.isla.mapa[self.y][self.x]
        if casilla == "C":
            self.hambre = max(0, self.hambre - 50)
        elif casilla == "A":
            self.sed = max(0, self.sed - 60)
        self.vivo = self.hambre < 100 and self.sed < 100


def crear_red(entradas):
    return nn.Sequential(
        nn.Linear(entradas, 64), nn.ReLU(),
        nn.Linear(64, 64), nn.ReLU(),
        nn.Linear(64, len(ACCIONES)),
    )


def elegir(red, situaciones, epsilon):
    """Una acción para cada agente."""
    with torch.no_grad():
        mejores = red(situaciones).argmax(dim=1).tolist()
    return [random.randrange(len(ACCIONES)) if random.random() < epsilon else a for a in mejores]


def examen(red, islas, epsilon, tope=8_000):
    """Un agente en cada isla. % que llega vivo al final."""
    vivos = [Agente(i) for i in islas]
    for _ in range(tope):
        if not vivos:
            break
        acciones = elegir(red, torch.tensor([a.percibir() for a in vivos]), epsilon)
        for agente, accion in zip(vivos, acciones):
            agente.paso(accion)
        vivos = [a for a in vivos if a.vivo]
    return 100 * len(vivos) / len(islas)


def main():
    opciones = argparse.ArgumentParser()
    opciones.add_argument("--semilla", type=int, default=1)
    semilla = opciones.parse_args().semilla
    random.seed(semilla)
    torch.manual_seed(semilla)

    print("Creando islas...")
    de_la_pagina = islas_de_la_pagina()
    islas = [isla_al_azar(n) for n in range(ISLAS)] + de_la_pagina[:400]
    nuevas = [isla_al_azar(10_000 + n) for n in range(100)]      # solo para el examen
    nuevas_pagina = de_la_pagina[400:]                           # estas también

    def nacer():
        # A veces nace ya con hambre y sed, para que practique los apuros
        return Agente(random.choice(islas), random.uniform(0, 75), random.uniform(0, 75))

    agentes = [nacer() for _ in range(AGENTES)]
    ahora = torch.tensor([a.percibir() for a in agentes], dtype=torch.float32)
    entradas = ahora.shape[1]
    print(f"El agente percibe {entradas} números")

    red = crear_red(entradas)
    copia = copy.deepcopy(red)
    corrector = torch.optim.Adam(red.parameters(), lr=0.0005)
    vueltas = PASOS // AGENTES

    # La memoria: cinco tablas con una fila por recuerdo
    m_antes, m_despues = torch.zeros(MEMORIA, entradas), torch.zeros(MEMORIA, entradas)
    m_accion = torch.zeros(MEMORIA, dtype=torch.long)
    m_premio, m_muerto = torch.zeros(MEMORIA), torch.zeros(MEMORIA)
    muertes, inicio = 0, time.time()

    for vuelta in range(vueltas):
        avance = vuelta / vueltas                                 # de 0 a 1
        epsilon = max(0.05, 1 - avance / 0.3)
        corrector.param_groups[0]["lr"] = 0.0005 * (1 - 0.95 * avance)

        # Vivir: cada agente da un paso
        acciones = elegir(red, ahora, epsilon)
        for agente, accion in zip(agentes, acciones):
            agente.paso(accion)
        despues = torch.tensor([a.percibir() for a in agentes], dtype=torch.float32)
        muerto = torch.tensor([float(not a.vivo) for a in agentes])

        # Recordar
        sitio = torch.arange(vuelta * AGENTES, (vuelta + 1) * AGENTES) % MEMORIA
        m_antes[sitio], m_despues[sitio] = ahora, despues
        m_accion[sitio], m_muerto[sitio] = torch.tensor(acciones), muerto
        m_premio[sitio] = torch.where(muerto > 0, -1.0, 0.01)     # -100 y +1, entre 100

        for n, agente in enumerate(agentes):
            if not agente.vivo or agente.pasos >= VIDA_MAXIMA:
                muertes += not agente.vivo
                agentes[n] = nacer()
                despues[n] = torch.tensor(agentes[n].percibir())
        ahora = despues

        # Aprender: igual que en dqn.py
        guardados = min((vuelta + 1) * AGENTES, MEMORIA)
        if guardados > 5_000:
            for _ in range(REPASOS):
                i = torch.randint(guardados, (LOTE,))
                respuesta = red(m_antes[i])[torch.arange(LOTE), m_accion[i]]
                with torch.no_grad():
                    # La red elige la mejor acción y la copia le pone nota
                    mejor = red(m_despues[i]).argmax(dim=1)
                    futuro = copia(m_despues[i])[torch.arange(LOTE), mejor]
                    objetivo = m_premio[i] + GAMMA * futuro * (1 - m_muerto[i])
                fallo = ((objetivo - respuesta) ** 2).mean()
                corrector.zero_grad()
                fallo.backward()
                corrector.step()
        if vuelta % (CADA_CUANTO_COPIA // AGENTES) == 0:
            copia.load_state_dict(red.state_dict())

        if (vuelta + 1) % (vueltas // 10) == 0:
            print(f"{avance:4.0%} | explora {epsilon:4.0%} | muertes {muertes:>5} | "
                  f"{time.time() - inicio:.0f} s", flush=True)
            muertes = 0

    torch.save(red.state_dict(), Path(__file__).parent / "cerebro_islas.pt")
    print("Examen en islas que no ha visto nunca...")
    print(f"  de la página 3D: {examen(red, nuevas_pagina, 0):.0f} % sin explorar "
          f"y {examen(red, nuevas_pagina, 0.05):.0f} % explorando un 5 %")
    print(f"  de islas.py:     {examen(red, nuevas, 0):.0f} % sin explorar "
          f"y {examen(red, nuevas, 0.05):.0f} % explorando un 5 %")
    print(f"  la original: {examen(red, [isla_original()] * 100, 0):.0f} % sin explorar")


if __name__ == "__main__":
    main()
