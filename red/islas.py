"""
Generador de islas al azar de 40x40, con las mismas letras de siempre:
  ~ mar   . suelo   C comida   A agua   # no se puede pasar

Ver una:  python red/islas.py
"""
import json
import math
import random
from collections import deque
from pathlib import Path

LADO = 40
VECINAS = [(0, -1), (0, 1), (-1, 0), (1, 0)]      # arriba, abajo, izquierda, derecha
SIN_OLOR = 99


class Isla:
    def __init__(self, mapa):
        self.mapa = mapa
        self.suelo = [(x, y) for y in range(LADO) for x in range(LADO) if mapa[y][x] == "."]
        # olor_comida[y][x]: a cuántos pasos ANDANDO está la comida más cercana
        self.olor_comida = self._oler("C")
        self.olor_agua = self._oler("A")

    def bloqueada(self, x, y):
        return self.mapa[y][x] in "~#"

    def _oler(self, letra):
        """El olor sale de la comida (o del agua) y se extiende casilla a
        casilla, rodeando los obstáculos. Cuanto más lejos, más pasos."""
        olor = [[SIN_OLOR] * LADO for _ in range(LADO)]
        cola = deque((x, y) for y in range(LADO) for x in range(LADO) if self.mapa[y][x] == letra)
        for x, y in cola:
            olor[y][x] = 0
        while cola:
            x, y = cola.popleft()
            for dx, dy in VECINAS:
                nx, ny = x + dx, y + dy
                if not self.bloqueada(nx, ny) and olor[ny][nx] == SIN_OLOR:
                    olor[ny][nx] = olor[y][x] + 1
                    cola.append((nx, ny))
        return olor


def _intentar(azar):
    # Un círculo con la costa ondulada, y obstáculos sueltos
    radio = azar.uniform(13, 15.5)
    ondas = [(k, azar.uniform(0, 0.13), azar.uniform(0, 2 * math.pi)) for k in range(2, 6)]
    m = [["~"] * LADO for _ in range(LADO)]
    for y in range(2, LADO - 2):
        for x in range(2, LADO - 2):
            ang = math.atan2(y - 19.5, x - 19.5)
            costa = radio * (1 + sum(a * math.sin(k * ang + f) for k, a, f in ondas))
            if math.hypot(x - 19.5, y - 19.5) < costa:
                m[y][x] = "#" if azar.random() < 0.17 else "."

    # 5 arbustos de 2x2 y 4 charcas de 3x3
    for letra, lado, cuantos in (("C", 2, 5), ("A", 3, 4)):
        for _ in range(cuantos):
            for _ in range(500):
                x, y = azar.randrange(3, 35), azar.randrange(3, 35)
                trozo = [(x + i, y + j) for i in range(lado) for j in range(lado)]
                if all(m[b][a] in ".#" for a, b in trozo):
                    for a, b in trozo:
                        m[b][a] = letra
                    break

    # Se queda con la zona más grande; lo que quede aislado se cierra
    pendientes = {(x, y) for y in range(LADO) for x in range(LADO) if m[y][x] not in "~#"}
    mayor = set()
    while pendientes:
        zona, cola = set(), [pendientes.pop()]
        while cola:
            x, y = cola.pop()
            zona.add((x, y))
            for dx, dy in VECINAS:
                v = (x + dx, y + dy)
                if v in pendientes:
                    pendientes.remove(v)
                    cola.append(v)
        mayor = max(mayor, zona, key=len)
    for y in range(LADO):
        for x in range(LADO):
            if m[y][x] != "~" and (x, y) not in mayor:
                m[y][x] = "#"
    return ["".join(f) for f in m]


def isla_al_azar(semilla=None):
    """La misma semilla da siempre la misma isla."""
    azar = random.Random(semilla)
    while True:
        mapa = _intentar(azar)
        todo = "".join(mapa)
        if todo.count(".") > 250 and "C" in todo and "A" in todo:
            return Isla(mapa)


def isla_original():
    """La isla de la página 3D."""
    ruta = Path(__file__).parent.parent / "3d" / "mapa.json"
    return Isla(json.loads(ruta.read_text(encoding="utf-8")))


def islas_de_la_pagina():
    """500 islas sacadas de la página 3D, que tienen más árboles y la cueva."""
    ruta = Path(__file__).parent / "islas_web.json"
    return [Isla(m) for m in json.loads(ruta.read_text(encoding="utf-8"))]


if __name__ == "__main__":
    print("\n".join(isla_al_azar().mapa))
