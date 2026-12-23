# Isla que aprende

Un agente que aprende solo a sobrevivir en islas que no ha visto nunca. Red neuronal en PyTorch, entrenada desde cero, e isla en 3D con Three.js.

**[Verlo en el navegador](https://srtryndamere.github.io/isla-que-aprende/3d/)** (también en el móvil). Pulsa **Isla nueva** y mira cómo se las apaña.

![La isla se hunde, sale otra del mar y el agente llega nadando y empieza a explorarla](3d/isla.gif)

Nadie le ha escrito reglas como "si tienes sed, ve a beber". Solo recibe **un punto por cada turno que sigue vivo** y **un castigo si muere**. Lo demás lo descubre.

## Resultado

En 100 islas que no ha visto nunca, **sobrevive en el 96 %** (8.000 turnos, unos 111 días de los suyos).

## Cómo funciona

- **Ve** 6 casillas a la redonda y **recuerda** lo que ha visto. El mapa oscuro del panel es lo que tiene en la cabeza.
- **Percibe 5 números:** hambre, sed y a cuántos pasos recuerda la comida, el agua y lo que aún no ha explorado.
- **Decide una intención:** comer, beber, explorar o descansar. Las piernas van solas por el camino que recuerda.
- **El mundo le obliga a moverse:** cuando se come un arbusto, tarda 600 turnos en volver a dar fruta.

El cerebro es una DQN pequeña: 5 entradas, dos capas de 32 neuronas y 4 salidas.

## Lo que he aprendido por el camino

**Memorizar no es aprender.** Entrenada siempre en la misma isla, una red sobrevivía en torno al 60 % allí y entre el 0 y el 5 % en cualquier otra. Al entrenar en cientos de islas distintas empezó a valer para todas.

**Hay que darle un motivo.** Con fruta infinita se quedaba junto a un arbusto y una charca. Al hacer que se acabe, pasó de usar 1,2 arbustos de media a usar 4,9.

**Quedarse con el mejor cerebro, no con el último.** Durante el entrenamiento la nota sube y se hunde. El mejor salió a mitad de camino; el del final sacaba un 68 %.

**Una semilla buena no es una buena receta.** Si un entrenamiento solo sale bien con un número concreto, lo que falla es el método.

## Probarlo

Para verlo en tu ordenador:

```
python -m http.server
```

y abre `localhost:8000/3d/`.

Para entrenar tu propio cerebro (entre 10 y 30 minutos):

```
pip install torch
python red/entrenar_vida.py
python red/exportar.py
```

| Carpeta | Qué hay |
|---|---|
| `3d/` | La página: la isla, el agente y su cerebro ya entrenado |
| `red/vida.py` | La vista, la memoria y las intenciones |
| `red/entrenar_vida.py` | El entrenamiento |
| `red/neurona.py`, `red/red_pequena.py` | Una neurona y una red escritas a mano, para entender la base |

## Siguiente

- Noche y frío, con la cueva como refugio.
- Que siga la hora real.
- Varios agentes, y que los hijos hereden lo aprendido.

---

# Cómo empezó: la versión 1

Una isla de 10×10 en 2D, con Q-learning programado desde cero en Python y visto en directo con Pygame.

![A la izquierda, el agente sin entrenar muere de sed; a la derecha, tras 1.000 partidas, sobrevive](demo.gif)

## Resultado

Un agente que se mueve al azar sobrevive unos 144 pasos de media. El entrenado llega al tope de 2.000 pasos en todas las partidas a partir de la 289.

![Pasos sobrevividos por partida: Q-learning frente a un agente al azar](grafica_supervivencia.png)

## Lo más interesante: premiar de más lo empeora

Al principio también le daba +10 por comer y +10 por beber. Aprendió a hacer trampas: se plantaba en una comida pegada al mar y chocaba contra el agua para no moverse y comer en cada paso. A veces, hasta morir de sed.

Al quitar esos premios aprendió antes y mejor. Media de 10 entrenamientos de cada tipo:

| | Con +10 por comer y beber | Solo +1 por vivir |
|---|---|---|
| Partida en la que supera los 1.000 pasos de media | 241 | **163** |
| Muertes entre las partidas 601 y 1.000 | 9,7 % | **0,1 %** |

Es un caso de *reward hacking*: el agente maximiza lo que premias, no lo que querías decir.

<details>
<summary>Gráfica de un entrenamiento con los premios de +10</summary>

![Entrenamiento con premios por comer y beber](grafica_premios.png)

</details>

## Probar la versión 1

```
pip install -r requirements.txt
python isla.py
```

| Comando | Qué hace |
|---|---|
| `python isla.py` | Muestra al agente ya entrenado |
| `python isla.py --nuevo` | Aprende desde cero, en directo |
| `python entrenar.py` | Entrena 1.000 partidas sin dibujar, en unos segundos |
| `python grafica.py` | Dibuja la gráfica del último entrenamiento |
