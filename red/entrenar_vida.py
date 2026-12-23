"""
DQN con vista, memoria e intenciones, y arbustos que se vacían.
Se examina cada poco y se queda con el mejor cerebro, no con el último.

Ejecutar:  python red/entrenar_vida.py             (guarda red/cerebro_vida.pt)
           python red/entrenar_vida.py --semilla 5
"""
import argparse
import copy
import random
import time
from pathlib import Path

import torch
from torch import nn

from islas import islas_de_la_pagina
from vida import Agente, INTENCIONES

PASOS = 1_000_000
AGENTES = 32
VIDA_MAXIMA = 1_500
GAMMA = 0.99
LOTE = 64
REPASOS = 4                  # veces que repasa en cada vuelta
MEMORIA = 200_000
CADA_CUANTO_COPIA = 2_000    # pasos
EXAMENES = 15                # repartidos por el entrenamiento

torch.set_num_threads(1)


def crear_red():
    return nn.Sequential(
        nn.Linear(5, 32), nn.ReLU(),
        nn.Linear(32, 32), nn.ReLU(),
        nn.Linear(32, len(INTENCIONES)),
    )


def elegir(red, situaciones, epsilon):
    with torch.no_grad():
        mejores = red(situaciones).argmax(dim=1).tolist()
    return [random.randrange(len(INTENCIONES)) if random.random() < epsilon else a for a in mejores]


def examen(red, islas, epsilon, tope):
    """Un agente en cada isla. Devuelve (% que sobrevive, arbustos que usa)."""
    todos = [Agente(i) for i in islas]
    vivos = todos
    for _ in range(tope):
        if not vivos:
            break
        intenciones = elegir(red, torch.tensor([a.percibir() for a in vivos]), epsilon)
        for agente, intencion in zip(vivos, intenciones):
            agente.paso(intencion)
        vivos = [a for a in vivos if a.vivo]
    return 100 * len(vivos) / len(todos), sum(len(a.usados) for a in todos) / len(todos)


def main():
    opciones = argparse.ArgumentParser()
    opciones.add_argument("--semilla", type=int, default=1)
    semilla = opciones.parse_args().semilla
    random.seed(semilla)
    torch.manual_seed(semilla)

    # Tres montones que no se mezclan: aprender, elegir el mejor cerebro y examen final
    islas = islas_de_la_pagina()
    para_aprender, para_elegir, para_el_final = islas[:300], islas[300:400], islas[400:]

    def nacer():
        return Agente(random.choice(para_aprender), random.uniform(0, 50), random.uniform(0, 50))

    agentes = [nacer() for _ in range(AGENTES)]
    ahora = torch.tensor([a.percibir() for a in agentes], dtype=torch.float32)
    red = crear_red()
    copia = copy.deepcopy(red)
    corrector = torch.optim.Adam(red.parameters(), lr=0.0005)
    vueltas = PASOS // AGENTES

    m_antes, m_despues = torch.zeros(MEMORIA, 5), torch.zeros(MEMORIA, 5)
    m_accion = torch.zeros(MEMORIA, dtype=torch.long)
    m_premio, m_muerto = torch.zeros(MEMORIA), torch.zeros(MEMORIA)
    muertes, inicio = 0, time.time()
    mejor_nota, mejor_red = -1, None

    for vuelta in range(vueltas):
        avance = vuelta / vueltas
        epsilon = max(0.05, 1 - avance / 0.3)
        corrector.param_groups[0]["lr"] = 0.0005 * (1 - 0.95 * avance)

        # Vivir
        intenciones = elegir(red, ahora, epsilon)
        for agente, intencion in zip(agentes, intenciones):
            agente.paso(intencion)
        despues = torch.tensor([a.percibir() for a in agentes], dtype=torch.float32)
        muerto = torch.tensor([float(not a.vivo) for a in agentes])

        # Recordar
        sitio = torch.arange(vuelta * AGENTES, (vuelta + 1) * AGENTES) % MEMORIA
        m_antes[sitio], m_despues[sitio] = ahora, despues
        m_accion[sitio], m_muerto[sitio] = torch.tensor(intenciones), muerto
        m_premio[sitio] = torch.where(muerto > 0, -1.0, 0.01)

        for n, agente in enumerate(agentes):
            if not agente.vivo or agente.pasos >= VIDA_MAXIMA:
                muertes += not agente.vivo
                agentes[n] = nacer()
                despues[n] = torch.tensor(agentes[n].percibir())
        ahora = despues

        # Aprender
        guardados = min((vuelta + 1) * AGENTES, MEMORIA)
        if guardados > 5_000:
            for _ in range(REPASOS):
                i = torch.randint(guardados, (LOTE,))
                respuesta = red(m_antes[i])[torch.arange(LOTE), m_accion[i]]
                with torch.no_grad():
                    mejor = red(m_despues[i]).argmax(dim=1)
                    futuro = copia(m_despues[i])[torch.arange(LOTE), mejor]
                    objetivo = m_premio[i] + GAMMA * futuro * (1 - m_muerto[i])
                fallo = ((objetivo - respuesta) ** 2).mean()
                corrector.zero_grad()
                fallo.backward()
                corrector.step()
        if vuelta % (CADA_CUANTO_COPIA // AGENTES) == 0:
            copia.load_state_dict(red.state_dict())

        # Examinarse, y guardar el cerebro si es el mejor hasta ahora
        if (vuelta + 1) % (vueltas // EXAMENES) == 0:
            nota, _ = examen(red, para_elegir, 0, 3_000)
            es_mejor = nota >= mejor_nota
            if es_mejor:
                mejor_nota, mejor_red = nota, copy.deepcopy(red)
            print(f"{avance:4.0%} | explora {epsilon:4.0%} | muertes {muertes:>5} | examen {nota:3.0f} % "
                  f"{'<- el mejor' if es_mejor else '           '} | {time.time() - inicio:.0f} s", flush=True)
            muertes = 0

    torch.save(mejor_red.state_dict(), Path(__file__).parent / "cerebro_vida.pt")
    print("Examen final, en 100 islas que no ha visto nunca...")
    nota, usados = examen(mejor_red, para_el_final, 0, 8_000)
    print(f"  sobrevive el {nota:.0f} % sin explorar, usando {usados:.1f} arbustos de media")
    print(f"  y el {examen(mejor_red, para_el_final, 0.05, 8_000)[0]:.0f} % explorando un 5 %")


if __name__ == "__main__":
    main()
