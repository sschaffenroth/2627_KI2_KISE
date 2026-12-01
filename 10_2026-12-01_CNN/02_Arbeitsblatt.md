# DS 10 · Ein Netz für Fotos: das CNN

**KI-Systementwicklung · 01.12.2026**

**Frage der Stunde:** Lernt ein Netz mit Faltungsschichten eure Fotos besser als das flache Netz?

```
Ordner mit Fotos  →  Tensoren  →  Dataset  →  DataLoader  →  NETZ (neu: CNN)  →  Verlust  →  Gewichte verstellen
```

## Überblick

Letzte Woche lief die ganze Kette mit euren Fotos, aber das flache Netz hat nur geraten. Heute tauschen wir ein Glied der Kette aus: das Netz. Wir gehen dafür wie das Buch in Kapitel 4 vor. Alles andere aus DS 09 bleibt: `fotos_laden`, `get_data`, `train_batch`, `accuracy` und die Schleife.

![Die Kette aus DS 09, heute wird das Netz getauscht](bilder/07_Grafik_01_Kette.png)

| Teil | Thema | Im Buch | Zeit |
|---|---|---|---|
| 1 | Faltung, Stride und Pooling im Kleinen | S. 118–126 | 20 min |
| 2 | Das CNN für eure Fotos | S. 126–127, 133–134, 152–154 | 17 min |
| 3 | Trainieren und vergleichen | S. 134–135, 155–159 | 20 min |
| 4 | Was die Filter sehen | S. 142–143 | 10 min |

Ihr arbeitet heute allein. Lest in jedem Teil zuerst den Text und die Bilder, dann führt den Code aus (Umschalt + Enter). Die Zellen von oben nach unten ausführen.

## Vorbereitung

Legt den Ordner `datensatz` wie in DS 09 neben dieses Notebook, mit `training/<klasse>/` und `test/<klasse>/`. Ohne eigene Fotos entpackt ihr `sys09_ersatzdatensatz.zip` an diese Stelle. Oben rechts muss der Kernel `realsense` stehen.

Die erste Zelle enthält alles aus DS 09, was unverändert bleibt: Bibliotheken, `bild_laden` und `fotos_laden` für die Tensoren `tr_images` und `val_images`, `train_batch` für einen Lernschritt und `accuracy` für das Treffer-Zählen. Neu ist nur `Adam`, der Optimierer, den das Buch in Kapitel 4 verwendet.

```python
import os
import cv2
import numpy as np
import torch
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
print(tr_images.shape, val_images.shape, klassen, val_klassen == klassen)
```

---

## Teil 1 · Faltung, Stride und Pooling im Kleinen · 12 min

Das flache Netz aus DS 09 sieht jedes Foto als lange Reihe von 12 288 Zahlen. Welche Pixel Nachbarn sind, weiß es nicht. Das Buch zeigt auf S. 118–121, was daraus folgt: Verschiebt man ein Bild um mehr als 2 Pixel, erkennt das flache Netz es nicht mehr. Ein **CNN** (Convolutional Neural Network, Netz mit Faltungsschichten) wertet dagegen Nachbarschaften aus, so wie eure Filterkerne in DS 05.

![Dasselbe Zahnrad 6 Pixel verschoben; das flache Netz erkennt im Buch nur bis 2 Pixel, das CNN bis 4 Pixel](bilder/07_Grafik_02_Verschieben.png)

Eine **Faltung** legt eine kleine Matrix, den **Filter** (oder Kern), auf das Bild, multipliziert Feld für Feld und zählt zusammen. Dann rückt der Filter eine Stelle weiter. Das Buch rechnet es auf S. 121–123 mit Matrix A (die Zahlen 1 bis 16) und Matrix B (1, 2, 3, 4) vor: oben links 1·1 + 2·2 + 5·3 + 6·4 = 44. In PyTorch macht das `nn.Conv2d`.

![Matrix A mal Matrix B ergibt 44 bis 144](bilder/07_Grafik_03_Faltung.png)

 Normalerweise sucht das Netz die Zahlen im Filter selbst; hier setzen wir sie von Hand auf B, damit wir das Ergebnis aus dem Buch nachprüfen können. Die Form (1, 1, 4, 4) heißt: ein Bild, ein Kanal, 4 × 4 Pixel.

Mit `stride=2` rückt der Filter zwei Stellen weiter statt einer, das Ergebnis wird kleiner (S. 124–125). **Pooling** fasst Nachbarn zusammen: `nn.MaxPool2d(2)` nimmt aus jedem 2 × 2-Feld den größten Wert und halbiert so Höhe und Breite (S. 125–126). Pooling hat nichts zu lernen, es hat keine Gewichte.

![Stride 2, Padding, Max-Pooling und die Formel für die Größe](bilder/07_Grafik_05_Stride_Pooling.png)

```python
A = torch.tensor([[1, 2, 3, 4],
                  [5, 6, 7, 8],
                  [9, 10, 11, 12],
                  [13, 14, 15, 16]]).float().view(1, 1, 4, 4)
B = torch.tensor([[1, 2],
                  [3, 4]]).float().view(1, 1, 2, 2)

faltung = nn.Conv2d(1, 1, kernel_size=2, bias=False)
faltung.weight.data = B
print(faltung(A).detach())

schritt2 = nn.Conv2d(1, 1, kernel_size=2, stride=2, bias=False)
schritt2.weight.data = B
print(schritt2(A).detach())

pool = nn.MaxPool2d(2)
print(pool(A))
```

Die drei Ausgaben sind die Zahlen aus dem Buch: 44 bis 144 als 3 × 3 (Abb. 4.6), mit Stride 2 nur noch 44, 64, 124, 144 (Abb. 4.8), nach dem Pooling 6, 8, 14, 16 (Abb. 4.13).

Jetzt dasselbe an einem Foto, mit einem Filter, den ihr aus DS 05 kennt: Sobel-x findet Kanten, an denen es von links nach rechts heller oder dunkler wird. Das Foto wird dafür grau (Mittelwert der drei Farben). `padding=1` legt einen Rand aus Nullen um das Bild, dann bleibt es 64 × 64 groß (S. 125). In einem CNN legt niemand die neun Zahlen fest: Sie starten als Zufallszahlen und werden beim Training gelernt (S. 123). Bei einem Farbfoto hat ein Filter außerdem die Tiefe 3, also 3 × 3 × 3 Zahlen, eine Schicht pro Farbe (S. 123–124).

![Farbfoto, ein Filter 3 × 3 × 3, eine Merkmalskarte; 64 Filter ergeben 64 Karten](bilder/07_Grafik_04_Filter.png)

```python
sobel_x = torch.tensor([[-1, 0, 1],
                        [-2, 0, 2],
                        [-1, 0, 1]]).float().view(1, 1, 3, 3)
kante = nn.Conv2d(1, 1, kernel_size=3, padding=1, bias=False)
kante.weight.data = sobel_x

grau = tr_images[0].float().mean(0).view(1, 1, 64, 64) / 255
karte = kante(grau).detach()
print(grau.shape, karte.shape)

fig, ax = plt.subplots(1, 2, figsize=(8, 4))
ax[0].imshow(grau[0, 0], cmap='gray')
ax[0].set_title('Foto, grau')
ax[1].imshow(karte[0, 0], cmap='gray')
ax[1].set_title('nach Sobel-x')
for a in ax:
    a.axis('off')
plt.show()
```

---

## Teil 2 · Das CNN für eure Fotos · 12 min

Ein CNN hat zwei Teile (Buch S. 126–127, Abb. 4.14). Der erste Teil lernt **Merkmale**: Faltung, ReLU und Pooling, mehrmals hintereinander. Jede Faltungsschicht hat viele Filter, jeder Filter liefert ein eigenes Bild, eine **Merkmalskarte** (feature map). Aus 3 Farbkanälen werden so 64 Kanäle, dann 128 und mehr. Das Pooling macht die Karten dabei immer kleiner. Der zweite Teil **klassifiziert**: `Flatten` macht das Ergebnis flach, und eine `nn.Linear`-Schicht entscheidet wie in DS 09.

![Foto, vier Blöcke bis (256, 2, 2), Flatten 1024, Linear](bilder/07_Grafik_06_Aufbau.png)

Im Code ändert sich zuerst eine Zeile im Dataset, genau wie im Buch auf S. 133, wo sie fett gedruckt ist: Das Foto wird nicht mehr flach gemacht, sondern bleibt ein Bild mit (3, 64, 64), denn eine Faltungsschicht braucht Kanäle, Höhe und Breite. `get_data` bleibt gleich. Die Übersicht zeigt, was sich gegenüber DS 09 ändert und was bleibt:

![DS 09 gegen DS 10: nur das Dataset und get_model ändern sich](bilder/07_Grafik_08_Code.png)

Für das Netz nehmen wir die Bausteine aus dem Buchbeispiel mit echten Fotos (Katzen und Hunde, S. 152–153). `conv_layer` packt vier Schichten zu einem Block: `Conv2d` (die Faltung, Filter 3 × 3, ohne Rand), `ReLU`, `BatchNorm2d` und `MaxPool2d(2)`. `BatchNorm2d` bringt die Werte nach jeder Faltung wieder in einen ähnlichen Bereich, so wie das Teilen durch 255 am Eingang; das Buch sagt auf S. 157, dass das viel bringt. Das Buch rechnet mit 224 × 224 Pixeln und 512 Filtern; für 64 × 64 auf dem Prozessor reichen vier Blöcke mit 64, 128, 256 und 256 Filtern, wie es der Kasten auf S. 157 vorschlägt (kleinere Bilder, weniger Schichten). Am Ende steht wie in DS 09 ein Ausgang je Klasse mit `CrossEntropyLoss`. Das Buch hat bei Katzen und Hunden nur einen Ausgang mit `Sigmoid` und `BCELoss`, weil es genau zwei Klassen sind; eine Gruppe von euch hat drei. Als Optimierer nimmt das Buch `Adam` mit der Lernrate 0,001 (S. 133, 153).

```python
class FotoDataset(Dataset):
    def __init__(self, x, y):
        x = x.float() / 255
        x = x.view(-1, 3, 64, 64)              # neu: jedes Foto bleibt ein Bild (Buch S. 133)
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

def conv_layer(ni, no, kernel_size, stride=1):
    return nn.Sequential(
        nn.Conv2d(ni, no, kernel_size, stride),
        nn.ReLU(),
        nn.BatchNorm2d(no),
        nn.MaxPool2d(2)
    )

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

Was mit der Form eines Stapels passiert, rechnet man Block für Block. Eine Faltung 3 × 3 ohne Rand macht das Bild an jeder Seite einen Pixel kleiner, also um 2; das Pooling halbiert und rundet ab. So wird 64 → 62 → 31, dann 29 → 14, dann 12 → 6, dann 4 → 2. Nach dem letzten Block sind es 256 Karten mit 2 × 2 Pixeln, flach also 256 · 2 · 2 = 1 024 Zahlen; daher steht `256 * 2 * 2` in der letzten Schicht. Das Buch zeigt das mit `summary` aus dem Paket `torchsummary` (S. 153–154). Wir schicken einen Stapel Block für Block durch das Netz und geben nach jedem Block die Form und die Zahl der Gewichte aus.

Die Gewichte einer Faltung zählt man wie im Buch auf S. 134: Filtergröße mal Eingangskanäle mal Zahl der Filter, dazu ein Bias je Filter. Für den ersten Block sind das 3 · 3 · 3 · 64 + 64 = 1 792, dazu kommen 2 · 64 = 128 von `BatchNorm2d`; dieselben Zahlen stehen im Buch auf S. 154.

```python
torch.manual_seed(0)
trn_dl, val_dl = get_data()
model, loss_fn, optimizer = get_model()

x, y = next(iter(trn_dl))
print('Eingabe', tuple(x.shape))
z = x
for nummer, schicht in enumerate(model):
    z = schicht(z)
    gewichte = sum(p.numel() for p in schicht.parameters())
    print(nummer, type(schicht).__name__, tuple(z.shape), gewichte, 'Gewichte')
print(sum(p.numel() for p in model.parameters()), 'Gewichte insgesamt')
```

![Flaches Netz 12 291 002 Gewichte, CNN 964 354](bilder/07_Grafik_07_Gewichte.png)

Das CNN hat knapp eine Million Gewichte, das flache Netz aus DS 09 hatte über 12 Millionen. Die meisten stecken jetzt in den Faltungen, und jeder Filter wird an jeder Stelle des Bildes wieder verwendet.

---

## Teil 3 · Trainieren und vergleichen · 16 min

Die Schleife ist dieselbe wie in DS 09, Zeichen für Zeichen; nur das Netz ist ein anderes. Das ist der Vorteil der Funktionen aus dem Buch. Ein Wort ändern wir ab heute: Die Fotos im Ordner `test` nennen wir **Validierung**. Ab jetzt vergleichen wir mit ihnen Netze und Einstellungen und suchen das bessere aus; dafür heißt dieser Teil der Daten Validierung, und das Buch nennt ihn genauso `val_dl` (S. 154–155: `val = cats_dogs(test_data_dir)`). Einen echten Test, mit Fotos, mit denen nie etwas entschieden wurde, machen wir am Ende in DS 13. Jede Zeile der Ausgabe zeigt Epoche, Verlust, Trefferquote im Training und in der Validierung. Zehn Epochen dauern auf dem Schulrechner etwa eine Minute, weil eine Faltung viel mehr zu rechnen hat als eine einzige `nn.Linear`-Schicht.

```python
losses, accuracies, val_accuracies = [], [], []
for epoch in range(10):
    epoch_losses = []
    for x, y in trn_dl:
        epoch_losses.append(train_batch(x, y, model, optimizer, loss_fn))
    epoch_accuracies = []
    for x, y in trn_dl:
        epoch_accuracies.extend(accuracy(x, y, model))
    val_epoch_accuracies = []
    for x, y in val_dl:
        val_epoch_accuracies.extend(accuracy(x, y, model))
    losses.append(np.mean(epoch_losses))
    accuracies.append(np.mean(epoch_accuracies))
    val_accuracies.append(np.mean(val_epoch_accuracies))
    print(epoch + 1, round(losses[-1], 3), round(accuracies[-1], 2), round(val_accuracies[-1], 2))
```

Die Kurven zeigen dasselbe als Bild, wie Abb. 4.18 im Buch. Die gestrichelte Linie bei 50 % ist das Ergebnis des flachen Netzes aus DS 09 beim Ersatzdatensatz.

```python
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
ax[0].plot(range(1, 11), losses)
ax[0].set_title('Verlust im Training')
ax[0].set_xlabel('Epoche')
ax[1].plot(range(1, 11), accuracies, label='Training')
ax[1].plot(range(1, 11), val_accuracies, label='Validierung')
ax[1].axhline(0.5, color='gray', linestyle='--', label='flaches Netz (DS 09)')
ax[1].set_title('Trefferquote')
ax[1].set_xlabel('Epoche')
ax[1].set_ylim(0, 1.05)
ax[1].legend()
plt.show()
```

Beim Ersatzdatensatz steigt die Trefferquote im Training jetzt bis nahe 100 %, und auch in der Validierung liegt sie deutlich über dem Raten des flachen Netzes. Das CNN lernt also tatsächlich etwas aus den Fotos. Aber zwischen Training und Validierung bleibt eine Lücke: Die Trainingsfotos kennt das Netz fast perfekt, bei neuen Fotos liegt es öfter daneben. Es hat einen Teil der Trainingsfotos auswendig gelernt. Das Buch zeigt auf S. 158–159, woran das liegt: Mit 500 Bildern je Klasse kommt dasselbe CNN bei neuen Bildern nur auf etwa 66 %, mit mehr Bildern wird es immer besser. Ihr habt 40 je Klasse. Das Netz ist jetzt besser, das Ergebnis aber noch nicht gut. Daran arbeiten die nächsten Stunden: in DS 11 am Training, in DS 12 mit einem Netz, das schon an sehr vielen Bildern vorgelernt hat.

---

## Teil 4 · Was die Filter sehen · 10 min

Welche Merkmale hat das CNN gelernt? Das Buch schaut dafür auf S. 142–143 in die erste Schicht: Es schickt ein Bild nur durch den ersten Block und zeigt die 64 Merkmalskarten, eine je Filter. `model.children()` liefert die Blöcke des Netzes der Reihe nach, `[:1]` nimmt nur den ersten, `nn.Sequential` macht daraus ein eigenes kleines Netz. `foto[None]` macht aus dem einzelnen Foto einen Stapel mit einem Foto, denn ein Netz erwartet immer einen Stapel. `[0]` nimmt dieses eine Foto wieder heraus.

```python
foto, klasse = trn_dl.dataset[0]
model.eval()
first_layer = nn.Sequential(*list(model.children())[:1])
intermediate_output = first_layer(foto[None])[0].detach()
print(intermediate_output.shape)

plt.imshow(foto.permute(1, 2, 0))
plt.title(klassen[klasse])
plt.axis('off')
plt.show()

fig, ax = plt.subplots(8, 8, figsize=(10, 10))
for ix, axis in enumerate(ax.flat):
    axis.imshow(intermediate_output[ix], cmap='gray')
    axis.set_title('Filter ' + str(ix), fontsize=8)
    axis.axis('off')
plt.tight_layout()
plt.show()
```

Die Ausgabe hat die Form (64, 31, 31): 64 Karten, jede 31 × 31 groß (62 nach der Faltung, halbiert durch das Pooling). Manche Karten heben Kanten in einer Richtung hervor wie euer Sobel-Filter, manche helle oder dunkle Flächen, manche den Untergrund. Niemand hat diese Filter festgelegt; das Netz hat sie in zehn Epochen aus euren Fotos gelernt. Genau das unterscheidet ein CNN von den Merkmalen von Hand aus DS 03 bis DS 06.
