# Isla que aprende

Un agente que aprende solo a sobrevivir en una isla, con Q-learning programado desde cero en Python y visto en directo con Pygame.

Nadie le dice que tiene que beber cuando tiene sed. Solo recibe **+1 por cada paso que sigue vivo** y **−100 si muere**. Lo demás lo descubre.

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

## Cómo funciona

- **Isla:** cuadrícula de 10×10 con mar, tierra, comida y agua dulce.
- **Necesidades:** en cada paso el hambre sube 1 y la sed 2. Si una llega a 100, el agente muere.
- **Lo que percibe:** su casilla y su nivel de hambre y de sed, en 4 niveles cada uno. Son 960 estados posibles.
- **Lo que decide:** arriba, abajo, izquierda o derecha.
- **Cómo aprende:** guarda en una tabla cuánto espera ganar con cada acción en cada estado y la corrige en cada paso:

```
Q(s,a) ← Q(s,a) + α · (r + γ · max Q(s',·) − Q(s,a))
```

| Parámetro | Valor | Por qué |
|---|---|---|
| α | 0,1 | Corrige poco a poco, para que una partida rara no borre lo aprendido |
| γ | 0,99 | Con 0,05 solo veía un paso por delante y no aprendía a caminar hacia el agua |
| ε | de 1 a 0,05 | Empieza explorando siempre y cada vez usa más lo que sabe |

## Probarlo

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

En la ventana: `+` y `-` cambian la velocidad, `Espacio` entrena a tope sin dibujar y `Esc` guarda y sale (con `--nuevo`, sale sin guardar).

## Limitaciones

- La comida y el agua no se agotan, así que le basta con encontrar un rincón seguro y dar vueltas en él.
- Todo lo aprendido vale solo para este mapa. Si cambia la isla, hay que volver a entrenar.

## Siguiente versión

- La isla en 3D, con relieve.
- Día y noche, frío y un fuego que calienta y quema.
- Dormir, cocinar y construir refugio.
