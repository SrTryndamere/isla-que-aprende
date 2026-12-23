"""
Pasa el cerebro entrenado a un archivo que entiende la página 3D.

Ejecutar:  python red/exportar.py      (de red/cerebro_vida.pt a 3d/vida.json)
"""
import json
from pathlib import Path

import torch

CARPETA = Path(__file__).parent
SALIDA = CARPETA.parent / "3d" / "vida.json"

red = torch.load(CARPETA / "cerebro_vida.pt")      # {"0.weight": pesos, "0.bias": sesgos, ...}
capas = [{"pesos": red[f"{n}.weight"].tolist(), "sesgos": red[f"{n}.bias"].tolist()} for n in (0, 2, 4)]
SALIDA.write_text(json.dumps({"capas": capas}), encoding="utf-8")
print(f"Guardado {SALIDA.name}: percibe {len(capas[0]['pesos'][0])} números y elige entre {len(capas[-1]['sesgos'])} intenciones")
