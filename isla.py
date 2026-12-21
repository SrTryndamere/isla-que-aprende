"""
Isla que aprende - Día 2
Mapa 10x10 + agente que se mueve al azar sin meterse en el mar.

Leyenda del mapa:
  ~  mar (no se puede pisar)
  .  tierra
  C  comida
  A  agua dulce

Ejecutar:  python isla.py      (Esc o cerrar la ventana para salir)
"""
import sys
import random
import pygame

# ---------------------------------------------------------------------------
# MAPA: edítalo a mano si quieres otra isla (todas las filas igual de largas)
# ---------------------------------------------------------------------------
MAPA = [
    "~~~~~~~~~~",
    "~~....C.~~",
    "~...A....~",
    "~.C......~",
    "~.....C..~",
    "~..A.....~",
    "~......A.~",
    "~.C......~",
    "~~...C..~~",
    "~~~~~~~~~~",
]

MAR, TIERRA, COMIDA, AGUA = "~", ".", "C", "A"

# Las 4 acciones posibles: cuánto cambia (x, y) con cada una
ACCIONES = {
    "arriba":    (0, -1),
    "abajo":     (0, 1),
    "izquierda": (-1, 0),
    "derecha":   (1, 0),
}


# ---------------------------------------------------------------------------
# LÓGICA (sin Pygame: así luego se puede entrenar sin dibujar)
# ---------------------------------------------------------------------------
class Isla:
    def __init__(self, mapa=MAPA):
        self.celdas = [list(fila) for fila in mapa]
        self.alto = len(self.celdas)
        self.ancho = len(self.celdas[0])
        assert all(len(f) == self.ancho for f in self.celdas), \
            "Todas las filas del mapa deben medir lo mismo"

    def tipo(self, x, y):
        return self.celdas[y][x]

    def dentro(self, x, y):
        return 0 <= x < self.ancho and 0 <= y < self.alto

    def es_pisable(self, x, y):
        return self.dentro(x, y) and self.tipo(x, y) != MAR

    def posiciones(self, tipo):
        return [(x, y) for y in range(self.alto) for x in range(self.ancho)
                if self.celdas[y][x] == tipo]

    def casilla_aleatoria(self, tipo=TIERRA):
        return random.choice(self.posiciones(tipo))

    def imprimir(self):
        for fila in self.celdas:
            print(" ".join(fila))


class Agente:
    def __init__(self, isla, x, y):
        self.isla = isla
        self.x = x
        self.y = y

    def mover(self, accion):
        """Intenta moverse. Si la casilla destino es mar, se queda quieto.
        Devuelve True si se ha movido."""
        dx, dy = ACCIONES[accion]
        nx, ny = self.x + dx, self.y + dy
        if self.isla.es_pisable(nx, ny):
            self.x, self.y = nx, ny
            return True
        return False


# ---------------------------------------------------------------------------
# DIBUJO
# ---------------------------------------------------------------------------
TAM = 60            # píxeles por casilla
ALTO_BARRA = 40     # barra de texto de abajo

COLORES = {
    MAR:    (36, 99, 166),
    TIERRA: (214, 190, 128),
    COMIDA: (110, 160, 80),
    AGUA:   (120, 200, 230),
}
FONDO = (20, 20, 25)
LINEA = (0, 0, 0)
FRUTA = (200, 40, 40)
TEXTO = (235, 235, 235)
COLOR_AGENTE = (255, 140, 0)

PASOS_POR_SEGUNDO = 5


def dibujar_isla(pantalla, isla):
    for y in range(isla.alto):
        for x in range(isla.ancho):
            tipo = isla.tipo(x, y)
            rect = pygame.Rect(x * TAM, y * TAM, TAM, TAM)
            pygame.draw.rect(pantalla, COLORES[tipo], rect)

            centro = rect.center
            if tipo == COMIDA:      # arbusto con una fruta roja
                pygame.draw.circle(pantalla, FRUTA, centro, TAM // 6)
            elif tipo == AGUA:      # charca: dos ondas
                pygame.draw.circle(pantalla, (255, 255, 255), centro, TAM // 4, 2)
                pygame.draw.circle(pantalla, (255, 255, 255), centro, TAM // 8, 2)

            pygame.draw.rect(pantalla, LINEA, rect, 1)


def dibujar_agente(pantalla, agente):
    centro = (agente.x * TAM + TAM // 2, agente.y * TAM + TAM // 2)
    pygame.draw.circle(pantalla, COLOR_AGENTE, centro, TAM // 3)
    pygame.draw.circle(pantalla, LINEA, centro, TAM // 3, 2)


def dibujar_barra(pantalla, fuente, isla, pasos):
    y0 = isla.alto * TAM
    pygame.draw.rect(pantalla, FONDO, (0, y0, isla.ancho * TAM, ALTO_BARRA))
    texto = f"Día 2  |  Pasos: {pasos}"
    img = fuente.render(texto, True, TEXTO)
    pantalla.blit(img, (10, y0 + (ALTO_BARRA - img.get_height()) // 2))


def main():
    isla = Isla()
    isla.imprimir()  # versión consola
    agente = Agente(isla, *isla.casilla_aleatoria())
    pasos = 0

    pygame.init()
    pantalla = pygame.display.set_mode((isla.ancho * TAM, isla.alto * TAM + ALTO_BARRA))
    pygame.display.set_caption("Isla que aprende - Día 2")
    fuente = pygame.font.SysFont(None, 26)
    reloj = pygame.time.Clock()
    ms_por_paso = 1000 // PASOS_POR_SEGUNDO
    ultimo_paso = pygame.time.get_ticks()

    while True:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT or (
                    evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE):
                pygame.quit()
                sys.exit()

        # Un paso del agente cada ms_por_paso milisegundos
        ahora = pygame.time.get_ticks()
        if ahora - ultimo_paso >= ms_por_paso:
            accion = random.choice(list(ACCIONES))
            agente.mover(accion)
            pasos += 1
            ultimo_paso = ahora

        pantalla.fill(FONDO)
        dibujar_isla(pantalla, isla)
        dibujar_agente(pantalla, agente)
        dibujar_barra(pantalla, fuente, isla, pasos)
        pygame.display.flip()
        reloj.tick(30)


if __name__ == "__main__":
    main()