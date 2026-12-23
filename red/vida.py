"""
Un agente que ve, recuerda y decide qué quiere hacer.
La red solo elige la intención; las piernas van solas por el camino que recuerda.

Comprobarlo:  python red/vida.py
"""
import random
from collections import deque

from islas import LADO, VECINAS, islas_de_la_pagina

INTENCIONES = ["comer", "beber", "explorar", "descansar"]
COMER, BEBER, EXPLORAR, DESCANSAR = range(4)

VISTA = 6                # casillas a la redonda (60 m)
FRUTA_TARDA = 600        # pasos que tarda un arbusto en volver a dar fruta
LEJISIMOS = 999          # no conoce ninguno


def arbustos(mapa):
    """A qué arbusto pertenece cada casilla de comida: {(x, y): número}."""
    comida = {(x, y) for y in range(LADO) for x in range(LADO) if mapa[y][x] == "C"}
    de_quien, numero = {}, 0
    while comida:
        cola = [comida.pop()]
        while cola:
            x, y = cola.pop()
            de_quien[x, y] = numero
            cerca = {c for c in comida if abs(c[0] - x) <= 2 and abs(c[1] - y) <= 2}
            comida -= cerca
            cola.extend(cerca)
        numero += 1
    return de_quien


class Agente:
    def __init__(self, isla, hambre=0, sed=0):
        self.isla = isla
        if not hasattr(isla, "arbustos"):
            isla.arbustos = arbustos(isla.mapa)
        self.x, self.y = random.choice(isla.suelo)
        self.hambre, self.sed, self.pasos, self.vivo = hambre, sed, 0, True
        self.con_fruta_en = {}      # arbusto -> en qué paso vuelve a tener fruta
        self.usados = set()         # de cuántos arbustos ha comido

        # La memoria empieza en blanco
        self.visto = [[False] * LADO for _ in range(LADO)]
        self.mirar()
        self.pensar_caminos()

    # --- Vista y memoria -------------------------------------------------
    def mirar(self):
        """Apunta en self.visto las casillas que ve desde donde está.
        Devuelve True si ha visto algo nuevo."""
        nuevo = False
        # TE TOCA A TI
        for dy in range(-VISTA, VISTA + 1):
            for dx in range(-VISTA, VISTA + 1):
                x, y = self.x + dx, self.y + dy
                if dx * dx + dy * dy > VISTA * VISTA + 1:
                    continue                      # demasiado lejos
                if x < 0 or y < 0 or x >= LADO or y >= LADO:
                    continue                      # fuera del mapa
                if not self.visto[y][x]:          # si no la había visto...
                    self.visto[y][x] = True       # ...la apunta
                    nuevo = True                  # ...y avisa de que hay algo nuevo
        return nuevo

    def tiene_fruta(self, x, y):
        return self.con_fruta_en.get(self.isla.arbustos[x, y], 0) <= self.pasos

    def pensar_caminos(self):
        """A cuántos pasos está lo más cercano de cada cosa, andando solo por
        lo que recuerda. caminos[COMER][y][x], caminos[BEBER]..."""
        mapa, visto = self.isla.mapa, self.visto
        metas = [[], [], []]
        for y in range(LADO):
            for x in range(LADO):
                if not visto[y][x] or mapa[y][x] in "~#":
                    continue
                if mapa[y][x] == "C" and self.tiene_fruta(x, y):
                    metas[COMER].append((x, y))
                if mapa[y][x] == "A":
                    metas[BEBER].append((x, y))
                if any(not visto[y + dy][x + dx] for dx, dy in VECINAS):
                    metas[EXPLORAR].append((x, y))      # el borde de lo conocido

        self.caminos = []
        for meta in metas:
            pasos = [[LEJISIMOS] * LADO for _ in range(LADO)]
            for x, y in meta:
                pasos[y][x] = 0
            cola = deque(meta)
            while cola:
                x, y = cola.popleft()
                for dx, dy in VECINAS:
                    a, b = x + dx, y + dy
                    if visto[b][a] and mapa[b][a] not in "~#" and pasos[b][a] == LEJISIMOS:
                        pasos[b][a] = pasos[y][x] + 1
                        cola.append((a, b))
            self.caminos.append(pasos)
        # Cuándo hay que volver a pensar porque un arbusto dará fruta
        self.proxima_fruta = min((p for p in self.con_fruta_en.values() if p > self.pasos), default=10 ** 9)

    # --- Lo que entra en la red ------------------------------------------
    def percibir(self):
        datos = [self.hambre / 100, self.sed / 100]
        for camino in self.caminos:
            datos.append(min(2.0, camino[self.y][self.x] / 20))      # 2 = no conoce ninguno
        return datos

    # --- El cuerpo -------------------------------------------------------
    def _andar_hacia(self, intencion):
        camino, x, y = self.caminos[intencion], self.x, self.y
        for dx, dy in VECINAS:
            a, b = x + dx, y + dy
            if self.isla.bloqueada(a, b):
                continue
            if camino[b][a] < camino[y][x] or (
                    intencion == EXPLORAR and camino[y][x] == 0 and not self.visto[b][a]):
                self.x, self.y = a, b
                return

    def paso(self, intencion):
        if intencion != DESCANSAR:
            self._andar_hacia(intencion)
        self.pasos += 1
        self.hambre += 0.25
        self.sed += 0.5
        casilla, repensar = self.isla.mapa[self.y][self.x], False
        if intencion == COMER and casilla == "C" and self.tiene_fruta(self.x, self.y):
            self.hambre = max(0, self.hambre - 50)
            arbusto = self.isla.arbustos[self.x, self.y]
            self.con_fruta_en[arbusto] = self.pasos + FRUTA_TARDA
            self.usados.add(arbusto)
            repensar = True
        elif intencion == BEBER and casilla == "A":
            self.sed = max(0, self.sed - 60)
        if self.mirar() or repensar or self.pasos >= self.proxima_fruta:
            self.pensar_caminos()
        self.vivo = self.hambre < 100 and self.sed < 100


if __name__ == "__main__":
    random.seed(1)
    agente = Agente(islas_de_la_pagina()[0])
    for _ in range(25):
        agente.paso(EXPLORAR)
    vistas = sum(sum(fila) for fila in agente.visto)
    print(f"Tras 25 pasos explorando ha visto {vistas} casillas")
    for y in range(LADO):
        print(" ".join("@" if (x, y) == (agente.x, agente.y)
                       else agente.isla.mapa[y][x] if agente.visto[y][x] else " " for x in range(LADO)))
