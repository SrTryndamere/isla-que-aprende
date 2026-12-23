import torch
from torch import nn

torch.manual_seed(1)

red = nn.Sequential(
    nn.Linear(4, 64),
    nn.ReLU(),
    nn.Linear(64, 64),
    nn.ReLU(),
    nn.Linear(64, 4),
)
red.load_state_dict(torch.load("red/cerebro.pt"))    # carga lo aprendido
# x = 5, y = 2, hambre 30, sed 90. Todo dividido para que vaya de 0 a 1
situacion = torch.tensor([5 / 10, 2 / 10, 30 / 100, 90 / 100])
notas = red(situacion)

for accion, nota in zip(["arriba", "abajo", "izquierda", "derecha"], notas):
    print(f"{accion:>9}: {nota.item():.2f}")