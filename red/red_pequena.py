import random

NEURONAS = 1
SEMILLA = 2
ALFA = 0.05
random.seed(SEMILLA)

# Una lista con un número por neurona. Empiezan al azar
pesos   = [random.uniform(-1, 1) for _ in range(NEURONAS)]
sesgos  = [random.uniform(-1, 1) for _ in range(NEURONAS)]
fuerzas = [random.uniform(-1, 1) for _ in range(NEURONAS)]


def pensar(temp):
    # Cada neurona habla, o se calla (0) si le sale negativo
    dicen = [max(0, pesos[i] * temp + sesgos[i]) for i in range(NEURONAS)]
    respuesta = sum(fuerzas[i] * dicen[i] for i in range(NEURONAS))
    return dicen, respuesta


for intento in range(1, 50_001):
    temp = random.choice([0.0, 0.2, 0.4, 0.8, 1.0])     # nunca ve 0.6
    real = 1 - abs(2 * temp - 1)

    dicen, respuesta = pensar(temp)
    error = real - respuesta

    for i in range(NEURONAS):
        if dicen[i] > 0:                       # la que se calló no tiene culpa
            culpa = error * fuerzas[i]
            fuerzas[i] += ALFA * error * dicen[i]
            pesos[i]   += ALFA * culpa * temp
            sesgos[i]  += ALFA * culpa

for temp in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]:
    print(f"temperatura {temp} | dice {pensar(temp)[1]:.2f} | correcto {1 - abs(2 * temp - 1):.2f}")