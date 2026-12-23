"""
Los sentidos del agente: todo lo que sabe del mundo sale de aquí.
La red recibe la lista `datos`, y nada más. No le decimos dónde está.

Comprobarlo:  python red/ojos.py
"""
from islas import VECINAS, isla_al_azar


def percibir(isla, x, y, hambre, sed):
    # Lo que siente por dentro
    datos = [hambre / 100, sed / 100]

    # Tacto: ¿está bloqueada la casilla de arriba, abajo, izquierda y derecha?
    for dx, dy in VECINAS:
        if isla.bloqueada(x + dx, y + dy):
            datos.append(1.0)
        else:
            datos.append(0.0)

    # Olfato: TE TOCA A TI
    olor = isla.olor_comida
    datos.append(olor[y][x] / 20) #a cuanto está desde aqui
    for dx, dy in VECINAS:
        if isla.bloqueada(x + dx, y + dy):
            datos.append(-1.0)
        else:
            datos.append(olor[y][x]-olor[y + dy][x + dx]) #a cuanto está desde aqui
        
    olor = isla.olor_agua
    datos.append(olor[y][x] / 20) #a cuanto está desde aqui
    for dx, dy in VECINAS:
        if isla.bloqueada(x + dx, y + dy):
            datos.append(-1.0)
        else:
            datos.append(olor[y][x]-olor[y + dy][x + dx]) #a cuanto está desde aqui
    
    return datos


if __name__ == "__main__":
    isla = isla_al_azar(1)
    x, y = isla.suelo[100]
    datos = percibir(isla, x, y, 30, 90)
    print(f"Percibe {len(datos)} números (con el olfato completo son 16):")
    print([round(d, 2) for d in datos])
