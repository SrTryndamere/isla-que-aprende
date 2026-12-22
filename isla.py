"""
Isla que aprende - Día 9
Un agente aprende a sobrevivir con Q-learning, visto en directo.

  python isla.py            carga el cerebro entrenado (cerebro_q.json)
  python isla.py --nuevo    aprende desde cero, para ver cómo aprende
                            (no toca el cerebro guardado)

Teclas:
  +  /  -    acelerar / frenar
  Espacio    entrenar a tope sin dibujar / volver a verlo
  Esc        salir

Leyenda del mapa:
  ~  mar (no se puede pisar)
  .  tierra
  C  comida
  A  agua dulce

Ejecutar:  python isla.py      (Esc o cerrar la ventana para salir)
"""
import sys
import os
import json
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
RECOMPENSA_COMER = 0
RECOMPENSA_BEBER = 0
RECOMPENSA_MUERTE = -100

# Q-learning (los ajustarás el día 8)
ALFA = 0.1            # cuánto se fía de lo nuevo frente a lo que ya sabía
GAMMA = 0.99          # cuánto le importa el futuro (0 = solo el ahora)
EPSILON_INICIAL = 1.0 # al principio explora el 100 % de las veces
EPSILON_MINIMO = 0.05 # nunca deja de explorar del todo
DECAIMIENTO = 0.995   # tras cada partida, epsilon se multiplica por esto
NIVELES = 4           # el hambre y la sed se ven en 4 niveles, no de 0 a 100

# Una partida acaba al morir o al llegar a este tope (si no, un agente
# entrenado no moriría nunca y la partida no terminaría)
MAX_PASOS_PARTIDA = 2000
ARCHIVO_CEREBRO = "cerebro_q.json"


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
        self.pasos = 0
        self.vivo = True
        self.causa_muerte = None

    def partida_acabada(self):
        return not self.vivo or self.pasos >= MAX_PASOS_PARTIDA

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
        self.pasos += 1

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

    def guardar(self, ruta=ARCHIVO_CEREBRO):
        """JSON no admite tuplas como clave: (3, 4, 0, 1) -> "3,4,0,1"."""
        datos = {
            "epsilon": self.epsilon,
            "q": {",".join(map(str, e)): v for e, v in self.q.items()},
        }
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos, f)

    def cargar(self, ruta=ARCHIVO_CEREBRO):
        with open(ruta, encoding="utf-8") as f:
            datos = json.load(f)
        self.epsilon = datos["epsilon"]
        self.q = {tuple(map(int, k.split(","))): v for k, v in datos["q"].items()}


def un_paso(agente, cerebro):
    """Un paso completo: percibir, decidir, actuar y aprender.
    Lo usan tanto la ventana (isla.py) como el entrenamiento rápido
    (entrenar.py), así no hay dos versiones de lo mismo."""
    estado = agente.estado()
    accion = cerebro.elegir(estado)
    evento = agente.paso(accion)
    r = recompensa(evento)
    # Solo morir es un final de verdad. Llegar al tope es cortar la partida
    # por tiempo: el agente seguía vivo y tenía futuro, así que sí se cuenta.
    cerebro.aprender(estado, accion, r, agente.estado(),
                     terminado=(evento == "muerte"))
    return evento, r


# ---------------------------------------------------------------------------
# DIBUJO
# ---------------------------------------------------------------------------
TAM = 60            # píxeles por casilla
ALTO_BARRA = 128    # zona de texto y barras de abajo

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

VELOCIDADES = [1, 2, 5, 10, 30, 60, 120, 300, 1000]   # pasos por segundo
VELOCIDAD_INICIAL = 3     # posición en la lista: 10 pasos por segundo
FPS = 60
MS_TURBO = 14             # cuánto entrena entre fotograma y fotograma
VENTANA_MEDIA = 50        # partidas para la media (como en grafica.py)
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


def dibujar_barra(pantalla, fuente, isla, agente, partida, record, cerebro,
                  media, velocidad):
    y0 = isla.alto * TAM
    pygame.draw.rect(pantalla, FONDO, (0, y0, isla.ancho * TAM, ALTO_BARRA))

    texto = f"Partida: {partida}  |  Pasos: {agente.pasos}  |  Récord: {record}"
    if not agente.vivo:
        texto += f"  |  Muerto de {agente.causa_muerte}"
    elif agente.partida_acabada():
        texto += "  |  ¡Sobrevive!"
    pantalla.blit(fuente.render(texto, True, TEXTO), (10, y0 + 8))

    texto = (f"Velocidad: {velocidad}/s  |  Explora: {cerebro.epsilon:.0%}  |  "
             f"Media de {VENTANA_MEDIA}: {media:.0f}")
    pantalla.blit(fuente.render(texto, True, TEXTO), (10, y0 + 38))

    dibujar_necesidad(pantalla, fuente, 10, y0 + 70, "Hambre",
                      agente.hambre, HAMBRE_MAX, COLOR_HAMBRE)
    dibujar_necesidad(pantalla, fuente, 300, y0 + 70, "Sed",
                      agente.sed, SED_MAX, COLOR_SED)

    ayuda = "+ / -  velocidad     Espacio  entrenar a tope     Esc  salir"
    pantalla.blit(fuente.render(ayuda, True, (140, 140, 145)), (10, y0 + 100))


def dibujar_turbo(pantalla, fuente, partida, record, cerebro, media):
    """Lo que se ve mientras entrena a tope: solo números, sin isla."""
    pantalla.fill(FONDO)
    lineas = ["Entrenando a toda velocidad...", "",
              f"Partida: {partida}",
              f"Media de las últimas {VENTANA_MEDIA}: {media:.0f} pasos",
              f"Récord: {record} pasos",
              f"Explora: {cerebro.epsilon:.0%}", "",
              "Espacio para volver a ver la isla"]
    for n, linea in enumerate(lineas):
        pantalla.blit(fuente.render(linea, True, TEXTO), (150, 180 + n * 34))


def main():
    nuevo = "--nuevo" in sys.argv
    isla = Isla()
    agente = Agente(isla)
    cerebro = CerebroQ()
    if nuevo:
        print("Cerebro nuevo: aprende desde cero (no se guardará)")
    elif os.path.exists(ARCHIVO_CEREBRO):
        cerebro.cargar()
        print(f"Cerebro cargado: {len(cerebro.q)} estados, "
              f"explora {cerebro.epsilon:.0%}")
    else:
        print("No hay cerebro guardado: aprende desde cero")

    partida, record = 1, 0
    ultimas = []              # pasos de las últimas partidas, para la media
    indice = VELOCIDAD_INICIAL
    turbo = False
    pendientes = 0.0          # pasos que tocan y aún no se han dado
    pausa = 0                 # ms que faltan para empezar otra partida

    pygame.init()
    pantalla = pygame.display.set_mode((isla.ancho * TAM, isla.alto * TAM + ALTO_BARRA))
    pygame.display.set_caption("Isla que aprende")
    fuente = pygame.font.SysFont(None, 26)
    reloj = pygame.time.Clock()

    def avanzar():
        """Un paso. Si la partida ya había acabado, empieza otra.
        Devuelve True si la partida acaba en este paso."""
        nonlocal partida, record
        if agente.partida_acabada():
            agente.reiniciar()
            partida += 1
        un_paso(agente, cerebro)
        if not agente.partida_acabada():
            return False
        record = max(record, agente.pasos)
        ultimas.append(agente.pasos)
        del ultimas[:-VENTANA_MEDIA]
        final = f"muerto de {agente.causa_muerte}" if not agente.vivo else "sobrevive"
        print(f"Partida {partida}: {agente.pasos} pasos ({final}), "
              f"explora {cerebro.epsilon:.0%}")
        cerebro.fin_de_partida()
        return True

    while True:
        # El tope de 100 ms evita un acelerón si la ventana se queda parada
        ms = min(reloj.tick(FPS), 100)

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT or (
                    evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE):
                if not nuevo:
                    cerebro.guardar()
                    print(f"Guardado en {ARCHIVO_CEREBRO}")
                pygame.quit()
                sys.exit()
            if evento.type == pygame.KEYDOWN:
                if evento.unicode == "+":
                    indice = min(indice + 1, len(VELOCIDADES) - 1)
                elif evento.unicode == "-":
                    indice = max(indice - 1, 0)
                elif evento.key == pygame.K_SPACE:
                    turbo = not turbo
                    pendientes, pausa = 0.0, 0

        velocidad = VELOCIDADES[indice]
        if turbo:
            # Todos los pasos que quepan en MS_TURBO milisegundos
            fin = pygame.time.get_ticks() + MS_TURBO
            while pygame.time.get_ticks() < fin:
                avanzar()
        elif pausa > 0:
            pausa -= ms
        else:
            # A 300 pasos/s y 60 fotogramas/s tocan 5 pasos por fotograma;
            # a 1 paso/s, uno cada 60. Por eso se van acumulando.
            pendientes += velocidad * ms / 1000
            while pendientes >= 1:
                pendientes -= 1
                if avanzar() and velocidad <= 30:
                    pausa, pendientes = PAUSA_AL_MORIR_MS, 0.0

        media = sum(ultimas) / len(ultimas) if ultimas else 0
        if turbo:
            dibujar_turbo(pantalla, fuente, partida, record, cerebro, media)
        else:
            pantalla.fill(FONDO)
            dibujar_isla(pantalla, isla)
            dibujar_agente(pantalla, agente)
            dibujar_barra(pantalla, fuente, isla, agente, partida, record,
                          cerebro, media, velocidad)
        pygame.display.flip()


if __name__ == "__main__":
    main()
