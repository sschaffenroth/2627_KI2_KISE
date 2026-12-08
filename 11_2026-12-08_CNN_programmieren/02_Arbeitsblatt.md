# DS 11 · Das CNN selbst programmieren

**KI-Systementwicklung · 08.12.2026 · Distanzunterricht**

| Zeit | Wo | Was |
|---|---|---|
| 10:30 | Plenum | Start, Wiederholung |
| 10:50 | Gruppenraum | Stufe 1 und 2: das Netz bauen |
| 11:08 | Plenum | Zwischenstand |
| 11:15 | Gruppenraum | Stufe 3 und 4: trainieren, Experiment |
| 11:40 | Plenum | Vorstellen |

**So arbeitet ihr:**

1. Jede und jeder schreibt den Code am eigenen Laptop.
2. Nach jeder Aufgabe: Ausgabe mit dem **Kontrollwert** vergleichen.
3. Stimmt es nicht: Text über der Aufgabe lesen, Gruppe fragen, Tipps-Datei `40_Material_Tipps_CNN_programmieren.md`, Notebook DS 10, Chat an Herrn Schaffenroth.

## Das Wichtigste aus DS 10

- Ein **Block** ist `Conv2d`, `ReLU`, `BatchNorm2d`, `MaxPool2d(2)`.
- Eine Convolution 3 × 3 ohne Rand macht das Bild um 2 kleiner (64 → 62), das Pooling halbiert (62 → 31).
- Ein Filter reicht durch alle Channels, die hineinkommen. Jeder Filter ergibt eine Feature Map.
- Weights einer Convolution: Filtergröße × Eingangskanäle × Zahl der Filter + ein Bias je Filter.

![Bauplan: blaue Kästen sind die Layers (Block 1 bis 4 mit je Conv2d, ReLU, BatchNorm2d, MaxPool2d, dann Flatten und Linear), dazwischen Stapel von Feature Maps mit 3, 64, 128, 256, 256 Channels; darunter was jede Layer tut](bilder/07_Grafik_01_Aufbau.png)

## Stufe 0 · Vorbereitung

Ordner `datensatz` (aus `sys09_ersatzdatensatz.zip`) neben dieses Notebook legen. Anleitung: `40_Material_Installation_Laptop.md`.

**Führt die beiden Zellen aus.**

```python
import sys, os
import torch, cv2, matplotlib
print('Python', sys.version.split()[0])
print('PyTorch', torch.__version__)
print('OpenCV', cv2.__version__)
print('Datensatz da:', os.path.isdir('datensatz/training') and os.path.isdir('datensatz/test'))
```

**Kontrollwert:** `Datensatz da: True`

```python
import numpy as np
import torch.nn as nn
import matplotlib.pyplot as plt
from torch.utils.data import Dataset, DataLoader
from torch.optim import Adam

def bild_laden(pfad, groesse=64):
    bild = cv2.cvtColor(cv2.imread(pfad), cv2.COLOR_BGR2RGB)
    bild = cv2.resize(bild, (groesse, groesse))
    return torch.tensor(bild).permute(2, 0, 1)       # (3, 64, 64)

def fotos_laden(ordner):
    klassen = sorted(os.listdir(ordner))
    bilder, ziele = [], []
    for nummer, klasse in enumerate(klassen):
        for datei in sorted(os.listdir(os.path.join(ordner, klasse))):
            if datei.lower().endswith(('.jpg', '.jpeg', '.png')):
                bilder.append(bild_laden(os.path.join(ordner, klasse, datei)))
                ziele.append(nummer)
    return torch.stack(bilder), torch.tensor(ziele), klassen

def train_batch(x, y, model, optimizer, loss_fn):
    model.train()
    prediction = model(x)
    batch_loss = loss_fn(prediction, y)
    batch_loss.backward()
    optimizer.step()
    optimizer.zero_grad()
    return batch_loss.item()

@torch.no_grad()
def accuracy(x, y, model):
    model.eval()
    prediction = model(x)
    max_values, argmaxes = prediction.max(-1)
    is_correct = argmaxes == y
    return is_correct.tolist()

tr_images, tr_targets, klassen = fotos_laden('datensatz/training')
val_images, val_targets, val_klassen = fotos_laden('datensatz/test')
print(tr_images.shape, val_images.shape, klassen)
```

**Kontrollwert:** `torch.Size([80, 3, 64, 64]) torch.Size([20, 3, 64, 64]) ['fehlerhaft', 'in_ordnung']`

Danach gibt es vier Variablen, die ihr heute immer wieder braucht:

| Variable | Inhalt | Form |
|---|---|---|
| `tr_images` | alle 80 Trainingsfotos, Pixelwerte 0 bis 255 | (80, 3, 64, 64): Fotos, Channels, Höhe, Breite |
| `tr_targets` | zu jedem Trainingsfoto die richtige Klasse als Nummer (Target, auch Label): 0 = `fehlerhaft`, 1 = `in_ordnung` | (80,) |
| `val_images` | die 20 Fotos für die Validation | (20, 3, 64, 64) |
| `val_targets` | ihre richtigen Klassen | (20,) |

Die Namen stammen aus dem Buch (Kap. 3). `images` ist das, was das Netz sieht; `targets` ist die Antwort, die es geben soll.

---

## Stufe 1 · Ein Convolutional Layer · bis 11:08

**1a · Fotos durch einen Convolutional Layer**

Bevor wir das ganze Netz bauen, schauen wir uns einen einzelnen Convolutional Layer an. Wir schicken 8 Fotos hindurch und vergleichen die Form vorher und nachher. Daran seht ihr, was eine Convolution mit einem Batch macht: Aus 3 Farbkanälen werden so viele Feature Maps, wie die Layer Filter hat, und das Bild wird an jedem Rand einen Pixel kleiner. Genau diese Rechnung braucht ihr später für die Zahl in `nn.Linear`.

Schickt 8 Fotos durch einen Convolutional Layer.

1. `x = tr_images[:8].float() / 255`
2. Einen Layer `faltung = nn.Conv2d(3, 8, 3)` anlegen.
3. `z = faltung(x)` und die Formen von `x` und `z` ausgeben.

Die drei Zahlen in `nn.Conv2d(3, 8, 3)`:

| Parameter | Wert | Bedeutung | Warum dieser Wert |
|---|---|---|---|
| `in_channels` | 3 | Channels, die hineinkommen | Ein Farbfoto hat 3 Channels (Rot, Grün, Blau). Die Zahl muss zur Eingabe passen, sonst meldet PyTorch einen Fehler. |
| `out_channels` | 8 | Zahl der Filter, also der Feature Maps, die herauskommen | frei gewählt; 8 sind wenig und reichen zum Ausprobieren. Im Netz nehmen wir 64 wie im Buch (S. 152–153). |
| `kernel_size` | 3 | Filter 3 × 3 | der kleinste Filter mit einer Mitte; Standard in fast allen CNNs und im Buch |

Zwei weitere Parameter bleiben auf ihrem Standardwert: `stride=1` (der Filter rückt immer eine Stelle weiter) und `padding=0` (kein Rand aus Nullen). Deshalb wird das Bild kleiner: 64 → 62.

```loesung
x = tr_images[:8].float() / 255
faltung = nn.Conv2d(3, 8, 3)
z = faltung(x)
print(x.shape, z.shape)
```

**Kontrollwert:** `torch.Size([8, 3, 64, 64]) torch.Size([8, 8, 62, 62])`

**1b · Weights zählen**

Was lernt dieser Layer eigentlich? Es sind die Zahlen in ihren Filtern, die Weights. Wenn ihr sie zählt, seht ihr, dass ein Filter nicht 3 × 3, sondern 3 × 3 × 3 Zahlen hat, weil er durch alle drei Farbkanäle reicht. Jedes dieser Weights wird beim Training verstellt. Je mehr Weights ein Netz hat, desto mehr kann es lernen, aber desto mehr Fotos braucht es auch. Am Ende von Stufe 2 seht ihr: Unser ganzes CNN hat knapp eine Million Weights.

Zählt die Weights des Layers.

1. `faltung.weight.shape` ausgeben.
2. Alle Weights zählen: `sum(p.numel() for p in faltung.parameters())`.

```loesung
print(faltung.weight.shape)
print(sum(p.numel() for p in faltung.parameters()))
```

**Kontrollwert:** `torch.Size([8, 3, 3, 3])` und `224` (3 · 3 · 3 · 8 + 8)

## Stufe 2 · Das ganze Netz · bis 11:08

**2a · Ein Block: conv_layer**

Unser CNN besteht aus vier gleich gebauten Blöcken: Convolution, ReLU, BatchNorm und Pooling. Statt diese vier Layers viermal hinzuschreiben, packen wir sie in eine Funktion. Der Test zeigt, was ein Block mit der Größe macht: Die Convolution nimmt 2 Pixel weg, das Pooling halbiert, aus 64 × 64 wird 31 × 31.

Schreibt die Funktion `conv_layer(ni, no, kernel_size, stride=1)`.

1. Sie gibt ein `nn.Sequential` zurück mit: `nn.Conv2d(ni, no, kernel_size, stride)`, `nn.ReLU()`, `nn.BatchNorm2d(no)`, `nn.MaxPool2d(2)`.
2. Testen: `print(conv_layer(3, 64, 3)(x).shape)`

<details>
<summary><b>Hinweis: So legt man ein nn.Sequential an</b> (aufklappen)</summary>

`nn.Sequential` hängt Layers hintereinander. Ihr schreibt sie der Reihe nach in die Klammer, durch Kommas getrennt. Was ein Layer ausgibt, bekommt die nächste als Eingabe. Ein Beispiel mit zwei Layers:

```py
block = nn.Sequential(
    nn.Conv2d(3, 8, 3),
    nn.ReLU()
)
z = block(x)          # x läuft erst durch Conv2d, dann durch ReLU
```

Als Funktion, die so einen Block zurückgibt:

```py
def mein_block(ni, no):
    return nn.Sequential(
        nn.Conv2d(ni, no, 3),
        nn.ReLU()
    )

print(mein_block(3, 8)(x).shape)
```

Für `conv_layer` kommen noch `nn.BatchNorm2d(no)` und `nn.MaxPool2d(2)` dazu, und `nn.Conv2d` bekommt `kernel_size` und `stride`.

</details>

```loesung
def conv_layer(ni, no, kernel_size, stride=1):
    return nn.Sequential(
        nn.Conv2d(ni, no, kernel_size, stride),
        nn.ReLU(),
        nn.BatchNorm2d(no),
        nn.MaxPool2d(2)
    )

print(conv_layer(3, 64, 3)(x).shape)
```

**Kontrollwert:** `torch.Size([8, 64, 31, 31])`

**2b · Das ganze Netz: get_model**

Aus vier Blöcken, `Flatten` und einem `nn.Linear`-Layer entsteht das ganze Netz. Die Blöcke finden Merkmale im Foto, der Linear-Layer entscheidet am Ende, zu welcher Klasse das Foto gehört. Die Prüfzelle darunter schickt 8 Fotos Layer für Layer hindurch und zeigt, ob alle Formen zusammenpassen.

Schreibt die Funktion `get_model()` nach dem Bauplan. Sie gibt `model, loss_fn, optimizer` zurück.

![Bauplan: blaue Kästen sind die Layers Block 1 bis 4 mit je Conv2d, ReLU, BatchNorm2d, MaxPool2d, dann Flatten und Linear; dazwischen Stapel von Feature Maps mit 3, 64, 128, 256, 256 Channels; unter Block 1 conv_layer(3, 64, 3), unter Block 2 bis 4 Lücken](bilder/07_Grafik_12_Bauplan_conv_layer.png)

> **Wichtig: So lest ihr das Bild.** Die **blauen Kästen** sind die **Layers**. Jeder Kasten ist ein **Block**, also ein Aufruf `conv_layer(ni, no, 3)`. Vier Blöcke, vier Aufrufe. Die **Stapel dazwischen** sind die **Daten** (Feature Maps), die von Block zu Block weitergegeben werden. Für `conv_layer` braucht ihr nur die **Channels** (orange):
> - `ni` = Channels der Feature Maps **vor** dem Block (was hineinkommt)
> - `no` = Channels der Feature Maps **nach** dem Block (was herauskommt)
>
> Die **Größe** (64 × 64, 31 × 31 …) stellt ihr **nicht** ein. Sie ergibt sich von selbst aus Convolution und Pooling.

| Teil | Code |
|---|---|
| Block 1 bis 4 | je ein Aufruf `conv_layer(ni, no, 3)`; die Channel-Zahlen lest ihr aus dem Bild ab |
| dann | `nn.Flatten()`, `nn.Linear(?, len(klassen))` |
| Loss | `nn.CrossEntropyLoss()` |
| Optimizer | `Adam(model.parameters(), lr=1e-3)` |

Die Zahl `?` steht im Bild unter `Flatten`. Zu den Filterzahlen 64, 128, 256, 256: Wie im Buch (S. 152–153) beginnt das Netz mit 64 Filtern, und die Zahl wächst, während das Bild von Block zu Block kleiner wird. Die späteren Filter setzen aus einfachen Merkmalen größere Formen zusammen und brauchen dafür mehr Karten. Das Buch geht bei Bildern mit 224 × 224 Pixeln bis 512 Filter; für unsere 64 × 64 Pixel reichen vier Blöcke bis 256 (Kasten S. 157: kleinere Bilder, weniger Layers).

<details>
<summary><b>Hinweis: So baut ihr das Netz zusammen</b> (aufklappen)</summary>

- Das Netz ist ein großes `nn.Sequential`, genau wie ein Block in 2a, nur mit mehr Teilen.
- Pro Block braucht ihr einen Aufruf `conv_layer(ni, no, 3)`, also vier Aufrufe.
- `ni` sind die Channels, die hineinkommen, `no` die Filter, also die Channels, die herauskommen. Beim ersten Block kommen die 3 Farbkanäle hinein.
- Was ein Block herausgibt, bekommt der nächste: Das `no` eines Blocks ist das `ni` des nächsten.
- Nach den vier Blöcken kommen `nn.Flatten()` und `nn.Linear(…, len(klassen))`.
- Danach Loss und Optimizer anlegen und alle drei zurückgeben.

```py
def get_model():
    model = nn.Sequential(
        conv_layer(3, 64, 3),     # Block 1: 3 Farbkanäle hinein, 64 Feature Maps heraus
        conv_layer(64, ..., 3),   # Block 2: was Block 1 herausgibt, kommt hier hinein
        ...                       # Block 3 und 4
        nn.Flatten(),
        nn.Linear(..., len(klassen))
    )
    loss_fn = nn.CrossEntropyLoss()
    optimizer = Adam(model.parameters(), lr=1e-3)
    return model, loss_fn, optimizer
```

</details>

```loesung
def get_model():
    model = nn.Sequential(
        conv_layer(3, 64, 3),
        conv_layer(64, 128, 3),
        conv_layer(128, 256, 3),
        conv_layer(256, 256, 3),
        nn.Flatten(),
        nn.Linear(256 * 2 * 2, len(klassen))
    )
    loss_fn = nn.CrossEntropyLoss()
    optimizer = Adam(model.parameters(), lr=1e-3)
    return model, loss_fn, optimizer
```

**Führt die Prüfzelle aus.** Nicht ändern.

```python
torch.manual_seed(0)
model, loss_fn, optimizer = get_model()
z = tr_images[:8].float() / 255
for schicht in model:
    z = schicht(z)
    print(type(schicht).__name__, tuple(z.shape))
print(sum(p.numel() for p in model.parameters()), 'Gewichte')
```

**Kontrollwert:** letzte Zeilen `Linear (8, 2)` und `964354 Gewichte`. Fehler `mat1 and mat2 shapes cannot be multiplied (8x1024 …)`: In `nn.Linear` gehört die Zahl nach dem `8x`.

**Ende Gruppenphase 1.** Zurück ins Plenum.

---

## Stufe 3 · Trainieren · bis 11:40

**3a · Die Fotos als Bilder**

Damit das Netz trainieren kann, braucht es die Fotos in der richtigen Form. Das flache Netz aus DS 09 bekam jedes Foto als lange Zahlenreihe. Eine Convolution braucht dagegen ein Bild mit Channels, Höhe und Breite, sonst kann der Filter nicht über das Bild wandern. Deshalb ändert sich im Dataset genau eine Zeile.

`FotoDataset` bereitet die Fotos für das Netz vor. Die Zelle ist fast fertig, nur **eine Zeile** fehlt:

1. Sucht in der Zelle die Zeile `x = ...` (vierte Zeile).
2. In DS 09 stand dort `x = x.view(-1, 3 * 64 * 64)`. Damit wurde jedes Foto zu **einer Reihe** von 12 288 Zahlen.
3. Ersetzt `...` durch ein `x.view(…)`, das jedes Foto als **Bild** lässt: `x.view(-1, Channels, Höhe, Breite)`. Die `-1` heißt: so viele Fotos, wie da sind.
4. Zelle ausführen.

```vorlage
class FotoDataset(Dataset):
    def __init__(self, x, y):
        x = x.float() / 255
        x = ...                     # ergänzen: x.view(-1, Channels, Höhe, Breite)
        self.x, self.y = x, y

    def __getitem__(self, ix):
        x, y = self.x[ix], self.y[ix]
        return x, y

    def __len__(self):
        return len(self.x)

def get_data():
    train = FotoDataset(tr_images, tr_targets)
    trn_dl = DataLoader(train, batch_size=8, shuffle=True)
    val = FotoDataset(val_images, val_targets)
    val_dl = DataLoader(val, batch_size=8, shuffle=False)
    return trn_dl, val_dl

trn_dl, val_dl = get_data()
print(len(trn_dl), len(val_dl))
```

```loesung
class FotoDataset(Dataset):
    def __init__(self, x, y):
        x = x.float() / 255
        x = x.view(-1, 3, 64, 64)
        self.x, self.y = x, y

    def __getitem__(self, ix):
        x, y = self.x[ix], self.y[ix]
        return x, y

    def __len__(self):
        return len(self.x)

def get_data():
    train = FotoDataset(tr_images, tr_targets)
    trn_dl = DataLoader(train, batch_size=8, shuffle=True)
    val = FotoDataset(val_images, val_targets)
    val_dl = DataLoader(val, batch_size=8, shuffle=False)
    return trn_dl, val_dl

trn_dl, val_dl = get_data()
print(len(trn_dl), len(val_dl))
```

**Kontrollwert:** `10 3`

**3b · Der Loss in der Validation**

**Was ist der Loss?** Der Loss ist eine Zahl, die misst, wie falsch das Netz liegt: je kleiner, desto besser. Für Klassifikation nehmen wir `nn.CrossEntropyLoss`. Das Netz gibt für jedes Foto einen Wert je Klasse aus, daraus wird eine Wahrscheinlichkeit je Klasse (Softmax). Der Loss eines Fotos ist **−ln(p)**, wobei p die Wahrscheinlichkeit ist, die das Netz der **richtigen** Klasse gibt. Für einen Batch wird der Mittelwert über alle Fotos genommen.

| p für die richtige Klasse | Loss = −ln(p) |
|---|---|
| 1,0 (sicher und richtig) | 0 |
| 0,9 | 0,11 |
| 0,5 (Raten bei zwei Klassen) | 0,69 |
| 0,1 (sicher und falsch) | 2,30 |

In DS 10 haben wir nur die Accuracy gemessen: wie viele Validation-Fotos richtig erkannt werden. Der Loss sagt mehr, weil er auch zeigt, wie sicher das Netz ist. Am untrainierten Netz liegt er bei etwa 0,69, dem Wert für reines Raten. Unter diesen Wert muss das Netz beim Training kommen, sonst hat es nichts gelernt.

Schreibt die Funktion `val_loss(x, y, model, loss_fn)` und testet sie. Schritt für Schritt:

1. Kopiert die Funktion `accuracy` aus der zweiten Zelle (Stufe 0) in die leere Zelle. Sie ist eure **Vorlage**; aufgerufen wird sie hier nicht.
2. Benennt die Kopie um und gebt ihr `loss_fn` als vierten Parameter: `def val_loss(x, y, model, loss_fn):`
3. Was bleibt: die Zeile `@torch.no_grad()` **direkt über** `def` und in der Funktion `model.eval()` und `prediction = model(x)`.
4. Löscht die beiden Zeilen mit `max` und `is_correct`. Schreibt stattdessen: `batch_loss = loss_fn(prediction, y)`
5. Gebt den Loss als Zahl zurück: `return batch_loss.item()`
6. Testen, unter der Funktion in derselben Zelle:
   - ein frisches, untrainiertes Netz holen: `torch.manual_seed(0)` und `model, loss_fn, optimizer = get_model()`
   - 8 Validation-Fotos wie in 1a: `x = val_images[:8].float() / 255` und die Klassen dazu: `y = val_targets[:8]`
   - die Funktion aufrufen und das Ergebnis ausgeben: `print(val_loss(x, y, model, loss_fn))`

<details>
<summary><b>Hinweis: Von accuracy zu val_loss</b> (aufklappen)</summary>

So sieht `accuracy` aus der zweiten Zelle (Stufe 0) aus:

```py
@torch.no_grad()                          # beim Messen nichts lernen
def accuracy(x, y, model):
    model.eval()                          # Messmodus
    prediction = model(x)                 # Vorhersage für den Batch
    max_values, argmaxes = prediction.max(-1)
    is_correct = argmaxes == y            # richtig oder falsch je Foto
    return is_correct.tolist()
```

**Was macht `@torch.no_grad()`?** Eine Zeile mit `@` direkt über `def` heißt **Decorator**. Sie gehört zur Funktion darunter und verändert, wie sie läuft. `@torch.no_grad()` schaltet für die ganze Funktion das Mitschreiben für `backward()` aus. Beim Messen soll das Netz nichts lernen; so geht es schneller und braucht weniger Speicher. `train_batch` hat diese Zeile nicht, denn dort wird gelernt.

Daraus wird `val_loss`, mit Lücken zum Ausfüllen:

```py
@torch.no_grad()
def val_loss(x, y, model, ____):          # vierter Parameter: die Loss-Funktion
    model.eval()
    prediction = model(x)
    batch_loss = ____(prediction, y)      # Loss-Funktion mit Vorhersage und richtigen Klassen
    return batch_loss.____()              # aus dem Tensor eine Zahl machen

torch.manual_seed(0)
model, loss_fn, optimizer = get_model()   # frisches, untrainiertes Netz
x = val_images[:8].float() / 255          # 8 Validation-Fotos, wie in 1a
y = val_targets[:8]                       # ihre richtigen Klassen
print(val_loss(x, y, model, loss_fn))
```

**Typische Fehler:**

- `NameError: name 'get_model' is not defined`: Die Zelle mit `get_model` (2b) wurde noch nicht ausgeführt.
- `TypeError: val_loss() takes 3 positional arguments but 4 were given`: In der Zeile mit `def` fehlt `loss_fn`.
- Ausgabe `tensor(0.70…)` statt einer Zahl: `.item()` fehlt.

</details>

```loesung
@torch.no_grad()
def val_loss(x, y, model, loss_fn):
    model.eval()
    prediction = model(x)
    batch_loss = loss_fn(prediction, y)
    return batch_loss.item()

torch.manual_seed(0)
model, loss_fn, optimizer = get_model()
x = val_images[:8].float() / 255
y = val_targets[:8]
print(val_loss(x, y, model, loss_fn))
```

**Kontrollwert:** etwa `0.69` (Raten bei zwei Klassen)

**3c · Trainieren**

Jetzt trainieren wir das Netz zehn Epochs lang und messen nach jeder Epoch den Loss in der Validation. Fällt der Training-Loss weiter, während der Validation-Loss wieder steigt, lernt das Netz die Trainingsfotos auswendig, statt allgemeine Merkmale zu lernen. Am Loss sieht man das oft früher als an der Accuracy.

Ergänzt die zwei Zeilen mit `# NEU`, dann ausführen.

1. NEU 1: `val_epoch_losses.append(val_loss(x, y, model, loss_fn))`
2. NEU 2: den Mittelwert von `val_epoch_losses` an `val_losses` anhängen, wie bei `losses`.

<details>
<summary><b>Hinweis: Wo genau die zwei Zeilen hinkommen</b> (aufklappen)</summary>

- **NEU 1** steht **in** der Schleife `for x, y in val_dl:`, also gleich weit eingerückt wie die Zeile mit `accuracy` darüber. So wird für jeden Validation-Batch der Loss berechnet und gesammelt:

  ```py
          val_epoch_losses.append(val_loss(x, y, model, loss_fn))
  ```

- **NEU 2** steht **nach** dieser Schleife, gleich weit eingerückt wie `losses.append(...)`. Vorbild ist genau diese Zeile darüber, nur mit `val_`:

  ```py
      val_losses.append(np.mean(val_epoch_losses))
  ```

- `IndexError: list index out of range` bei `val_losses[-1]`: NEU 2 fehlt noch.
- `NameError: name 'val_loss' is not defined`: Die Zelle aus 3b wurde noch nicht ausgeführt.

</details>

```vorlage
# Vorbereitung: gleiche Zufallszahlen für alle, Daten laden, ein frisches Netz bauen
torch.manual_seed(0)
trn_dl, val_dl = get_data()
model, loss_fn, optimizer = get_model()

# Leere Listen: Hier landet pro Epoch je ein Wert (daraus werden in 3d die Kurven)
losses, val_losses, accuracies, val_accuracies = [], [], [], []

for epoch in range(10):                  # 10 Epochs: jedes Trainingsfoto kommt 10-mal dran

    # 1. Trainieren: pro Batch ein Lernschritt, die Weights werden ein Stück verstellt
    epoch_losses = []
    for x, y in trn_dl:
        epoch_losses.append(train_batch(x, y, model, optimizer, loss_fn))

    # 2. Messen auf den Trainingsfotos: welche erkennt das Netz richtig? (nur messen, kein Lernen)
    epoch_accuracies = []
    for x, y in trn_dl:
        epoch_accuracies.extend(accuracy(x, y, model))

    # 3. Messen auf den Validation-Fotos, die das Netz nie zum Lernen sieht
    val_epoch_accuracies, val_epoch_losses = [], []
    for x, y in val_dl:
        val_epoch_accuracies.extend(accuracy(x, y, model))   # richtig/falsch je Foto
        # NEU 1: den Loss dieses Batches an val_epoch_losses anhängen

    # 4. Mittelwerte dieser Epoch in die Listen von oben schreiben
    losses.append(np.mean(epoch_losses))
    # NEU 2: den Mittelwert von val_epoch_losses an val_losses anhängen

    accuracies.append(np.mean(epoch_accuracies))
    val_accuracies.append(np.mean(val_epoch_accuracies))

    # 5. Eine Zeile pro Epoch: Epoch, Training-Loss, Validation-Loss, Accuracy Training, Accuracy Validation
    print(epoch + 1, round(losses[-1], 3), round(val_losses[-1], 3),
          round(accuracies[-1], 2), round(val_accuracies[-1], 2))
```

```loesung
# Vorbereitung: gleiche Zufallszahlen für alle, Daten laden, ein frisches Netz bauen
torch.manual_seed(0)
trn_dl, val_dl = get_data()
model, loss_fn, optimizer = get_model()

# Leere Listen: Hier landet pro Epoch je ein Wert (daraus werden in 3d die Kurven)
losses, val_losses, accuracies, val_accuracies = [], [], [], []

for epoch in range(10):                  # 10 Epochs: jedes Trainingsfoto kommt 10-mal dran

    # 1. Trainieren: pro Batch ein Lernschritt, die Weights werden ein Stück verstellt
    epoch_losses = []
    for x, y in trn_dl:
        epoch_losses.append(train_batch(x, y, model, optimizer, loss_fn))

    # 2. Messen auf den Trainingsfotos: welche erkennt das Netz richtig? (nur messen, kein Lernen)
    epoch_accuracies = []
    for x, y in trn_dl:
        epoch_accuracies.extend(accuracy(x, y, model))

    # 3. Messen auf den Validation-Fotos, die das Netz nie zum Lernen sieht
    val_epoch_accuracies, val_epoch_losses = [], []
    for x, y in val_dl:
        val_epoch_accuracies.extend(accuracy(x, y, model))   # richtig/falsch je Foto
        val_epoch_losses.append(val_loss(x, y, model, loss_fn))  # NEU 1: Loss je Batch

    # 4. Mittelwerte dieser Epoch in die Listen von oben schreiben
    losses.append(np.mean(epoch_losses))
    val_losses.append(np.mean(val_epoch_losses))                # NEU 2: Mittelwert der Epoch

    accuracies.append(np.mean(epoch_accuracies))
    val_accuracies.append(np.mean(val_epoch_accuracies))

    # 5. Eine Zeile pro Epoch: Epoch, Training-Loss, Validation-Loss, Accuracy Training, Accuracy Validation
    print(epoch + 1, round(losses[-1], 3), round(val_losses[-1], 3),
          round(accuracies[-1], 2), round(val_accuracies[-1], 2))
```

**Kontrollwert:** zehn Zeilen; Accuracy im Training am Ende 1.0 oder fast, Accuracy der Validation zwischen 0.55 und 0.8.

**3d · Die Kurven**

Die Kurven zeigen dasselbe als Bild. Links seht ihr, ob der Loss unter die Linie für Raten fällt und ab welcher Epoch der Validation-Loss nicht mehr kleiner wird. Rechts seht ihr die Lücke zwischen Training und Validation.

Führt die Zelle aus. Nicht ändern.

```python
epochen = range(1, len(losses) + 1)
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
ax[0].plot(epochen, losses, label='Training')
ax[0].plot(epochen, val_losses, label='Validierung')
ax[0].axhline(np.log(len(klassen)), color='gray', linestyle='--', label='Raten')
ax[0].set_title('Verlust')
ax[0].set_xlabel('Epoche')
ax[0].legend()
ax[1].plot(epochen, accuracies, label='Training')
ax[1].plot(epochen, val_accuracies, label='Validierung')
ax[1].axhline(1 / len(klassen), color='gray', linestyle='--', label='Raten')
ax[1].set_title('Trefferquote')
ax[1].set_xlabel('Epoche')
ax[1].set_ylim(0, 1.05)
ax[1].legend()
plt.show()
```

**Tragt als Zeile „Basis“ in die Tabelle der Gruppe ein:** Accuracy der Validation in Epoch 10 und die Epoch mit dem kleinsten Validation-Loss (linke Kurve).

## Stufe 4 · Euer Experiment · bis 11:40

Unser Netz lernt, aber die Validation bleibt deutlich hinter dem Training. Jetzt prüfen wir, ob sich das mit einer anderen Einstellung ändern lässt. Jede Person ändert genau eine Sache, damit klar bleibt, woran eine Verbesserung oder Verschlechterung liegt.

Jede Person nimmt **eine** Zeile ihrer Gruppe.

| Gruppe | Hyperparameter | Was ihr ändert |
|---|---|---|
| A | Learning Rate größer | in `get_model`: `lr=1e-2` |
| A | Learning Rate kleiner | in `get_model`: `lr=1e-4` |
| A | SGD statt Adam | `from torch.optim import SGD`, `optimizer = SGD(model.parameters(), lr=1e-2)` |
| A | länger trainieren | in 3c: `range(20)` |
| B | halb so viele Filter | 32, 64, 128, 128 statt 64, 128, 256, 256 |
| B | ein Block weniger | nur drei Blöcke: 64, 128, 256 |
| B | ohne BatchNorm | in `conv_layer` die Zeile `nn.BatchNorm2d(no)` löschen |
| C | Stride statt Pooling | in `conv_layer` `nn.MaxPool2d(2)` löschen; in `get_model` jeden Block mit `stride=2` |
| C | Rand aus Nullen | in `conv_layer`: `nn.Conv2d(ni, no, kernel_size, stride, padding=1)` |
| C | länger trainieren | in 3c: `range(20)` |

1. Ändert die Zelle und führt sie aus.
2. Führt die Prüfzelle (Stufe 2) aus. Stimmt `nn.Linear` nicht mehr, Zahl aus der Fehlermeldung nehmen.
3. Führt 3c und 3d aus.
4. Tragt in die Tabelle der Gruppe ein: Hyperparameter, Zahl der Weights, Accuracy der Validation in der letzten Epoch, Epoch mit dem kleinsten Validation-Loss.
5. Wenn Zeit bleibt: in 3c `torch.manual_seed(1)` statt `0` und noch einmal.

**Ab 11:35 Vorstellung vorbereiten** (3 Minuten): Tabelle und eine Kurve zeigen. Was habt ihr geändert? Was ist passiert? Warum?

**Ende Gruppenphase 2.** Zurück ins Plenum.

## Für Schnelle

Trainiert das Basis-Netz mit dem Datensatz eurer Gruppe: als Ordner `datensatz` neben das Notebook legen, alles von oben ausführen.
