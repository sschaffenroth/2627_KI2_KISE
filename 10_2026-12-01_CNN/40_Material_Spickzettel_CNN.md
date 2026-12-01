# Werkzeugkasten · Ein Netz für Fotos: das CNN

Die Befehle der Stunde, geordnet nach den vier Teilen des Notebooks. Vorlage ist das Buch, Kapitel 4, S. 117–161. Alles aus DS 09 (`fotos_laden`, `get_data`, `train_batch`, `accuracy`, die Schleife) bleibt gleich und steht im Werkzeugkasten der DS 09.

```python
import torch
import torch.nn as nn
from torch.optim import Adam
```

---

## Teil 1 · Faltung, Stride und Pooling

| Befehl | bedeutet |
|---|---|
| `nn.Conv2d(ein, aus, kernel_size=3)` | Faltung: `aus` Filter, jeder 3 × 3 × `ein` groß |
| `stride=2` | der Filter rückt zwei Stellen weiter, das Ergebnis wird etwa halb so groß |
| `padding=1` | Rand aus Nullen; bei Filter 3 × 3 bleibt das Bild gleich groß |
| `bias=False` | ohne Bias, nur für die Rechnung von Hand |
| `faltung.weight.data = B` | Filterzahlen von Hand setzen (nur zur Demonstration) |
| `nn.MaxPool2d(2)` | aus jedem 2 × 2-Feld der größte Wert; halbiert Höhe und Breite, keine Gewichte |
| `.view(1, 1, 4, 4)` | Form für ein Netz: ein Bild, ein Kanal, 4 × 4 |
| `.detach()` | Ergebnis ohne Gradienten, zum Ausgeben und Anzeigen |

| Rechnung | |
|---|---|
| Faltung an einer Stelle | Filter auflegen, Feld für Feld malnehmen, zusammenzählen: 1·1 + 2·2 + 5·3 + 6·4 = 44 |
| Größe danach | (Größe − Filter + 2 · Padding) / Stride + 1, abgerundet |
| Größe nach `MaxPool2d(2)` | Größe / 2, abgerundet |

## Teil 2 · Das CNN

| Befehl | bedeutet |
|---|---|
| `x.view(-1, 3, 64, 64)` | im Dataset: das Foto bleibt ein Bild (Buch S. 133) |
| `conv_layer(ein, aus, 3)` | Block aus `Conv2d`, `ReLU`, `BatchNorm2d`, `MaxPool2d(2)` (Buch S. 152) |
| `nn.BatchNorm2d(aus)` | bringt die Werte jedes Kanals in einen ähnlichen Bereich; 2 Gewichte je Kanal |
| `nn.Flatten()` | macht (256, 2, 2) flach zu 1 024 Zahlen |
| `nn.Linear(256 * 2 * 2, len(klassen))` | ein Ausgang je Klasse |
| `Adam(model.parameters(), lr=1e-3)` | Optimierer aus Kapitel 4 |
| `for nummer, schicht in enumerate(model):` | das Netz Block für Block durchgehen |
| `sum(p.numel() for p in schicht.parameters())` | Gewichte eines Blocks |

| Rechnung | |
|---|---|
| Gewichte einer Faltung | Filter · Filter · Eingangskanäle · Filterzahl + Filterzahl; erster Block 3·3·3·64 + 64 = 1 792 |
| Formkette bei 64 × 64 | 64 → 62 → 31 → 29 → 14 → 12 → 6 → 4 → 2; flach 256 · 2 · 2 = 1 024 |

## Teil 3 · Trainieren und vergleichen

Die Schleife ist dieselbe wie in DS 09. Neu ist nur die Linie für das flache Netz im Diagramm:

| Befehl | bedeutet |
|---|---|
| `ax.axhline(0.5, linestyle='--')` | waagrechte Linie bei 50 % |
| `range(5)` statt `range(10)` | wenn das Training auf dem Rechner zu lange dauert |

## Teil 4 · Was die Filter sehen

| Befehl | bedeutet |
|---|---|
| `list(model.children())[:1]` | der erste Block des Netzes |
| `nn.Sequential(*…)` | daraus ein eigenes kleines Netz machen |
| `foto[None]` | ein Foto als Stapel mit einem Foto: (1, 3, 64, 64) |
| `first_layer(foto[None])[0].detach()` | die 64 Merkmalskarten des Fotos: (64, 31, 31) |
| `plt.subplots(8, 8)`, `ax.flat` | 64 Felder, der Reihe nach |

---

## Fehler und was sie heißen

| Meldung | Ursache |
|---|---|
| `Expected 3D (unbatched) or 4D (batched) input to conv2d, but got input of size: [8, 12288]` | das alte Dataset aus DS 09 (flach); die neue Zelle in Teil 2 ausführen |
| `mat1 and mat2 shapes cannot be multiplied (8x1024 and …)` | die Zahl in `nn.Linear` passt nicht zu 256 · 2 · 2 |
| `Calculated padded input size per channel: (2 x 2). Kernel size: (3 x 3)` | das Bild ist für vier Blöcke zu klein geworden (z. B. 32 × 32 statt 64 × 64) |
| `Target 2 is out of bounds` | weniger Ausgänge als Klassen: `nn.Linear(…, len(klassen))` |
| Training dauert sehr lange | Faltungen rechnen viel; 5 statt 10 Epochen |
| Training 100 %, Test deutlich weniger | kein Fehler: Auswendiglernen, Thema DS 11 und DS 12 |

---

Zum Nachschlagen: *Modern Computer Vision with PyTorch*, Kap. 4, S. 121–128 (Faltung, Filter, Stride, Padding, Pooling, Aufbau), S. 132–136 (CNN für FashionMNIST), S. 142–143 (Merkmalskarten), S. 149–159 (CNN für echte Fotos, `conv_layer`, Bildzahl).
