# DS 12 · Vorbereitung für DS 13 · torchvision und ResNet18 installieren

In DS 13 (22.12.) nutzt ihr ein Netz, das schon an 1,2 Millionen Bildern gelernt hat: **ResNet18**. Dafür braucht euer Laptop das Paket `torchvision` und einmal die gelernten Weights (etwa 45 MB). Macht das **zu Hause** bis Montag, 21.12.; im Schulnetz dauert es zu lange.

## 1. torchvision installieren

Im Terminal (wie bei der Installation in DS 11):

- **Windows:** `py -m pip install torchvision`
- **macOS:** `python3 -m pip install torchvision`
- **Linux** (in eurer virtuellen Umgebung): `pip install torchvision --index-url https://download.pytorch.org/whl/cpu`

## 2. Weights herunterladen und prüfen

Neues Notebook oder eine neue Zelle in eurem Notebook aus DS 12, ausführen:

```python
import torch, torchvision
from torchvision import models
netz = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1)
print('PyTorch', torch.__version__, ' torchvision', torchvision.__version__)
print(sum(p.numel() for p in netz.parameters()), 'Weights und Biases')
```

**Kontrollwert:** `11689512 Weights und Biases`. Beim ersten Mal steht davor eine Zeile `Downloading … resnet18-f37072fd.pth`. Danach liegt die Datei auf eurem Laptop, und die Zelle läuft ohne Internet.

## Wenn es nicht klappt

- `ModuleNotFoundError: No module named 'torchvision'`: Schritt 1 fehlt, oder das Notebook nutzt ein anderes Python. Oben rechts im Notebook den Kernel prüfen, wie in DS 11.
- Fehlermeldung beim Herunterladen: Internetverbindung prüfen und noch einmal ausführen.
- Klappt es bis Montagabend nicht: im Teams-Chat bei Herrn Schaffenroth melden.
