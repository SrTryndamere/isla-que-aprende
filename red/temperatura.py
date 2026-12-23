import random

peso, sesgo = 0.0, 0.0 # lo que la neurona aprende
ALFA = 0.1 # el mismo α de siempre

for intento in range(1, 2001):
    sed = random.choice([0.0, 0.2, 0.4, 0.8, 1.0])
    real = 1 - abs(2 * sed - 1)
    
    prediccion = peso * sed + sesgo
    error = real - prediccion 

    peso += ALFA * error * sed
    sesgo += ALFA * error

    if intento in (1, 10, 100, 500, 2000):
        print(f"intento {intento:>4} | peso {peso:.2f} | sesgo {sesgo:.2f}")
        
vida = peso * 0.6 + sesgo
print(f"Con temperatura 0.6 dice {vida:.2f}. Lo correcto es 0.80")