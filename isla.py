"""
Isla que aprende - Día 5
Mapa 10x10 + hambre y sed + recompensas + Q-learning.
El agente ya no se mueve al azar: tiene un "cerebro" (tabla Q) que aprende
de los puntos que recibe.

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
LISTA_ACCIONES = list(ACCIONES)   # orden fijo: la columna i de la tabla Q

# Necesidades (juega con estos números)
HAMBRE_MAX = 100
SED_MAX = 100
SUBIDA_HAMBRE = 1     # cuánto sube el hambre en cada paso
SUBIDA_SED = 2        # la sed sube más rápido que el hambre
LO_QUE_QUITA_COMER = 50
LO_QUE_QUITA_BEBER = 60

# Recompensas: lo que el agente "siente" en cada paso (juega con ellas el día 8)
RECOMPENSA_VIVO = 1       # por cada paso que sigue vivo
RECOMPENSA_COMER = 10
RECOMPENSA_BEBER = 10
RECOMPENSA_MUERTE = -100

# Q-learning (los ajustarás el día 8)
ALFA = 0.1            # cuánto se fía de lo nuevo frente a lo que ya sabía
GAMMA = 0.95          # cuánto le importa el futuro (0 = solo el ahora)
EPSILON_INICIAL = 1.0 # al principio explora el 100 % de las veces
EPSILON_MINIMO = 0.05 # nunca deja de explorar del todo
DECAIMIENTO = 0.995   # tras cada partida, epsilon se multiplica por esto
NIVELES = 4           # el hambre y la sed se ven en 4 niveles, no de 0 a 100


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
    def __init__(self, isla):
        self.isla = isla
        self.reiniciar()

    def reiniciar(self):
        """Empieza una partida nueva: sitio al azar, sin hambre ni sed."""
        self.x, self.y = self.isla.casilla_aleatoria()
        self.hambre = 0
        self.sed = 0
        self.vivo = True
        self.causa_muerte = None

    def mover(self, accion):
        """Intenta moverse. Si la casilla destino es mar, se queda quieto.
        Devuelve True si se ha movido."""
        dx, dy = ACCIONES[accion]
        nx, ny = self.x + dx, self.y + dy
        if self.isla.es_pisable(nx, ny):
            self.x, self.y = nx, ny
            return True
        return False

    def estado(self):
        """Lo que el agente "percibe": dónde está y cómo de hambriento y
        sediento está (en niveles). Es la fila de la tabla Q."""
        return (self.x, self.y,
                nivel(self.hambre, HAMBRE_MAX),
                nivel(self.sed, SED_MAX))

    def paso(self, accion):
        """Un paso completo del mundo: moverse, gastar, comer/beber y
        comprobar si muere. Devuelve lo que ha pasado: None, "comer",
        "beber" o "muerte". (El día 4 las recompensas saldrán de aquí.)"""
        self.mover(accion)

        self.hambre += SUBIDA_HAMBRE
        self.sed += SUBIDA_SED

        evento = None
        casilla = self.isla.tipo(self.x, self.y)
        if casilla == COMIDA:
            self.hambre = max(0, self.hambre - LO_QUE_QUITA_COMER)
            evento = "comer"
        elif casilla == AGUA:
            self.sed = max(0, self.sed - LO_QUE_QUITA_BEBER)
            evento = "beber"

        if self.hambre >= HAMBRE_MAX:
            self.vivo, self.causa_muerte = False, "hambre"
        elif self.sed >= SED_MAX:
            self.vivo, self.causa_muerte = False, "sed"
        if not self.vivo:
            evento = "muerte"

        return evento


def nivel(valor, maximo):
    """Convierte 0..maximo en 0..NIVELES-1. Con 4 niveles:
    0-24 -> 0, 25-49 -> 1, 50-74 -> 2, 75-99 -> 3."""
    return min(NIVELES - 1, valor * NIVELES // maximo)


def recompensa(evento):
    """Traduce lo que ha pasado en un paso a un número."""
    if evento == "muerte":
        return RECOMPENSA_MUERTE
    if evento == "comer":
        return RECOMPENSA_VIVO + RECOMPENSA_COMER
    if evento == "beber":
        return RECOMPENSA_VIVO + RECOMPENSA_BEBER
    return RECOMPENSA_VIVO


class CerebroQ:
    """El que decide. El Agente es el cuerpo; esto es la cabeza.
    (En la versión 4 se podría cambiar por otro cerebro, p. ej. un LLM.)"""

    def __init__(self):
        self.q = {}          # estado -> [valor de cada acción]
        self.epsilon = EPSILON_INICIAL

    def valores(self, estado):
        """Fila de la tabla Q para ese estado. Si es nuevo, empieza a ceros."""
        if estado not in self.q:
            self.q[estado] = [0.0] * len(LISTA_ACCIONES)
        return self.q[estado]

    def elegir(self, estado):
        """ε-greedy: con probabilidad epsilon explora (al azar); si no,
        usa lo que ya sabe (la acción con más valor)."""
        if random.random() < self.epsilon:
            return random.choice(LISTA_ACCIONES)
        v = self.valores(estado)
        mejor = max(v)
        empatadas = [a for a, q in zip(LISTA_ACCIONES, v) if q == mejor]
        return random.choice(empatadas)

    def aprender(self, estado, accion, r, estado_nuevo, terminado):
        """La fórmula de Q-learning (la misma que en el Nim):
        Q(s,a) <- Q(s,a) + alfa * (r + gamma * max Q(s',·) - Q(s,a))"""
        v = self.valores(estado)
        i = LISTA_ACCIONES.index(accion)
        if terminado:
            objetivo = r                      # muerto: no hay futuro
        else:
            objetivo = r + GAMMA * max(self.valores(estado_nuevo))
        v[i] += ALFA * (objetivo - v[i])

    def fin_de_partida(self):
        """Cada partida explora un poco menos."""
        self.epsilon = max(EPSILON_MINIMO, self.epsilon * DECAIMIENTO)


# ---------------------------------------------------------------------------
# DIBUJO
# ---------------------------------------------------------------------------
TAM = 60            # píxeles por casilla
ALTO_BARRA = 100    # zona de texto y barras de abajo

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
COLOR_MUERTO = (120, 120, 120)
COLOR_HAMBRE = (220, 120, 40)
COLOR_SED = (70, 160, 230)

PASOS_POR_SEGUNDO = 30    # máximo 30 (un paso por fotograma)
PAUSA_AL_MORIR_MS = 800   # para que veas dónde ha muerto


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
    color = COLOR_AGENTE if agente.vivo else COLOR_MUERTO
    pygame.draw.circle(pantalla, color, centro, TAM // 3)
    pygame.draw.circle(pantalla, LINEA, centro, TAM // 3, 2)


def dibujar_necesidad(pantalla, fuente, x, y, nombre, valor, maximo, color):
    img = fuente.render(nombre, True, TEXTO)
    pantalla.blit(img, (x, y))
    bx, ancho, alto = x + 70, 180, 14
    pygame.draw.rect(pantalla, (60, 60, 65), (bx, y + 2, ancho, alto))
    lleno = int(ancho * min(valor, maximo) / maximo)
    pygame.draw.rect(pantalla, color, (bx, y + 2, lleno, alto))
    pygame.draw.rect(pantalla, TEXTO, (bx, y + 2, ancho, alto), 1)


def dibujar_barra(pantalla, fuente, isla, agente, partida, pasos, record,
                  puntos, record_puntos, cerebro):
    y0 = isla.alto * TAM
    pygame.draw.rect(pantalla, FONDO, (0, y0, isla.ancho * TAM, ALTO_BARRA))

    texto = f"Día 5  |  Partida: {partida}  |  Pasos: {pasos}  |  Récord: {record}"
    if not agente.vivo:
        texto += f"  |  Muerto de {agente.causa_muerte}"
    pantalla.blit(fuente.render(texto, True, TEXTO), (10, y0 + 8))

    texto = (f"Puntos: {puntos}  |  Récord de puntos: {record_puntos}  |  "
             f"Explora: {cerebro.epsilon:.0%}  |  Estados: {len(cerebro.q)}")
    pantalla.blit(fuente.render(texto, True, TEXTO), (10, y0 + 38))

    dibujar_necesidad(pantalla, fuente, 10, y0 + 70, "Hambre",
                      agente.hambre, HAMBRE_MAX, COLOR_HAMBRE)
    dibujar_necesidad(pantalla, fuente, 300, y0 + 70, "Sed",
                      agente.sed, SED_MAX, COLOR_SED)


def main():
    isla = Isla()
    isla.imprimir()  # versión consola
    agente = Agente(isla)
    cerebro = CerebroQ()
    partida, pasos, record = 1, 0, 0
    puntos, record_puntos = 0, None

    pygame.init()
    pantalla = pygame.display.set_mode((isla.ancho * TAM, isla.alto * TAM + ALTO_BARRA))
    pygame.display.set_caption("Isla que aprende - Día 5")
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

        ahora = pygame.time.get_ticks()
        if agente.vivo:
            # Un paso del agente cada ms_por_paso milisegundos
            if ahora - ultimo_paso >= ms_por_paso:
                estado = agente.estado()
                accion = cerebro.elegir(estado)
                evento = agente.paso(accion)
                r = recompensa(evento)
                cerebro.aprender(estado, accion, r, agente.estado(),
                                 terminado=(evento == "muerte"))
                puntos += r
                pasos += 1
                if evento == "muerte":
                    record = max(record, pasos)
                    if record_puntos is None or puntos > record_puntos:
                        record_puntos = puntos
                    print(f"Partida {partida}: {pasos} pasos, {puntos} puntos "
                          f"(muerto de {agente.causa_muerte}), "
                          f"explora {cerebro.epsilon:.0%}")
                    cerebro.fin_de_partida()
                ultimo_paso = ahora
        elif ahora - ultimo_paso >= PAUSA_AL_MORIR_MS:
            # Ha pasado la pausa: partida nueva
            agente.reiniciar()
            partida += 1
            pasos = 0
            puntos = 0
            ultimo_paso = ahora

        pantalla.fill(FONDO)
        dibujar_isla(pantalla, isla)
        dibujar_agente(pantalla, agente)
        dibujar_barra(pantalla, fuente, isla, agente, partida, pasos, record,
                      puntos, record_puntos if record_puntos is not None else 0,
                      cerebro)
        pygame.display.flip()
        reloj.tick(30)


if __name__ == "__main__":
    main()