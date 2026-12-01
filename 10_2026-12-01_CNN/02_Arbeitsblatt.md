# DS 10 · Ein Netz für Fotos: das CNN

**KI-Systementwicklung · 01.12.2026**

**Frage der Stunde:** Lernt ein Netz mit Faltungsschichten eure Fotos besser als das flache Netz?

```
Ordner mit Fotos  →  Tensoren  →  Dataset  →  DataLoader  →  NETZ (neu: CNN)  →  Verlust  →  Gewichte verstellen
```

## Überblick

Letzte Woche lief zum ersten Mal die ganze Kette mit euren eigenen Fotos: Die Fotos wurden geladen, in Tensoren verwandelt, in Stapeln an ein Netz gegeben, und das Netz hat zehn Epochen lang seine Gewichte verstellt. Technisch hat alles funktioniert. Das Ergebnis war trotzdem enttäuschend: In der Validierung lag das flache Netz kaum über dem Raten.

Heute suchen wir den Grund und tauschen genau ein Glied der Kette aus: das Netz. Alles andere aus DS 09 bleibt, wie es war: `fotos_laden`, `get_data`, `train_batch`, `accuracy` und die Trainingsschleife. Das ist kein Zufall, sondern der Sinn der Funktionen aus dem Buch. Wer die Kette einmal sauber gebaut hat, kann einzelne Glieder austauschen und sofort sehen, was der Tausch bringt. So arbeitet man auch in der Praxis: eine Änderung, dann messen.

![Die Kette aus DS 09, heute wird das Netz getauscht](bilder/07_Grafik_01_Kette.png)

Wir gehen dabei so vor wie das Buch in Kapitel 4. Zuerst schauen wir uns die neuen Bausteine im Kleinen an, mit Zahlen, die man im Kopf nachrechnen kann. Dann setzen wir die Bausteine zu einem Netz für eure Fotos zusammen, trainieren es und vergleichen mit DS 09. Am Ende schauen wir in das Netz hinein und sehen, was es gelernt hat.

| Teil | Thema | Im Buch | Richtzeit |
|---|---|---|---|
| 1 | Faltung, Stride und Pooling im Kleinen | S. 118–126 | bis 10:55 |
| 2 | Das CNN für eure Fotos | S. 126–127, 133–134, 152–154 | bis 11:10 |
| 3 | Trainieren und vergleichen | S. 134–135, 155–159 | bis 11:30 |
| 4 | Was die Filter sehen | S. 142–143 | bis 11:40 |

**Was ihr nach diesem Notebook könnt:**

- erklären, warum ein flaches Netz bei Fotos an seine Grenzen kommt
- eine Faltung, einen Stride und ein Max-Pooling von Hand nachrechnen
- die Form eines Stapels Block für Block durch ein CNN verfolgen und die Gewichte zählen
- ein CNN mit euren Fotos trainieren und das Ergebnis mit dem flachen Netz vergleichen
- erklären, was eine Lücke zwischen Training und Validierung bedeutet

**So arbeitet ihr:** Ihr arbeitet heute allein. Lest in jedem Teil zuerst den Text und schaut die Bilder genau an, dann führt den Code aus (Umschalt + Enter), immer von oben nach unten. Nach jeder Codezelle steht, was die Ausgabe zeigt. Vergleicht die Ausgabe mit dem Text, bevor ihr weitergeht. Wer eine Zelle nicht versteht, liest den Absatz davor noch einmal; dort steht jede Zeile erklärt.

## Vorbereitung

Legt den Ordner `datensatz` wie in DS 09 neben dieses Notebook, mit `training/<klasse>/` und `test/<klasse>/`. Ohne eigene Fotos entpackt ihr `sys09_ersatzdatensatz.zip` an diese Stelle. Oben rechts im Notebook steht der **Kernel**, also die Python-Umgebung, in der der Code läuft. Dort muss `realsense` stehen, die Umgebung aus DS 08, in der PyTorch und OpenCV installiert sind. Steht dort etwas anderes, klickt darauf und wählt `realsense` aus der Liste. Sonst meldet schon die erste Zelle `No module named 'torch'`.

Die erste Zelle enthält alles aus DS 09, was unverändert bleibt. Zur Erinnerung, was die einzelnen Teile tun:

- `bild_laden` liest ein Foto mit OpenCV, dreht die Farbreihenfolge von BGR auf RGB, verkleinert es auf 64 × 64 Pixel und stellt die Achsen so um, wie PyTorch sie erwartet: erst die Farbkanäle, dann Höhe und Breite, also (3, 64, 64).
- `fotos_laden` geht durch die Unterordner. Jeder Unterordner ist eine Klasse, sein Name wird alphabetisch nummeriert. Heraus kommen ein Tensor mit allen Fotos, ein Tensor mit den Zielnummern und die Liste der Klassennamen.
- `train_batch` ist ein einziger Lernschritt: Vorhersage berechnen, Verlust berechnen, mit `backward` für jedes Gewicht ausrechnen, in welche Richtung es den Verlust verkleinert, mit `step` die Gewichte ein Stück in diese Richtung verstellen, mit `zero_grad` die Zwischenwerte für den nächsten Schritt löschen.
- `accuracy` zählt, ob das Netz richtig liegt: Die Klasse mit dem größten Ausgangswert ist die Antwort des Netzes, und die wird mit dem Ziel verglichen.

Neu ist nur `Adam`, der Optimierer, den das Buch in Kapitel 4 verwendet. Was er anders macht als SGD, steht in Teil 2.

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

**Was die Ausgabe zeigt:** zuerst die Form aller Trainingsfotos, zum Beispiel `torch.Size([80, 3, 64, 64])` für 80 Fotos mit je 3 Farbkanälen und 64 × 64 Pixeln, dann dasselbe für die Validierungsfotos, dann die Klassennamen. Das `True` am Ende bedeutet: In beiden Ordnern stehen dieselben Klassen in derselben Reihenfolge. Steht dort `False`, heißen die Unterordner in `training` und `test` nicht gleich, und die Zielnummern passen nicht zusammen.

---

## Teil 1 · Faltung, Stride und Pooling im Kleinen · bis 10:55

### Warum ein neues Netz?

Das flache Netz aus DS 09 macht als Erstes aus jedem Foto eine lange Reihe von 3 · 64 · 64 = 12 288 Zahlen. Damit geht etwas Wichtiges verloren: Welche Pixel im Bild nebeneinander liegen, weiß das Netz danach nicht mehr. Für das flache Netz ist Pixel 1 000 neben Pixel 1 001 genauso weit weg wie neben Pixel 9 000. Jede seiner 1 000 Zwischenzellen hat für jedes einzelne Pixel ein eigenes Gewicht. Es lernt also nicht „hier ist eine Kante“, sondern „an genau dieser Stelle ist es hell“.

Das Buch zeigt auf S. 118–121, was daraus folgt. Es nimmt ein Bild einer Hose, das das flache Netz richtig erkennt, und verschiebt es Pixel für Pixel nach links und rechts. Schon bei 3 Pixeln Verschiebung hält das flache Netz die Hose für etwas anderes. Für uns Menschen ist es dasselbe Bild; für das flache Netz liegen die hellen Pixel jetzt an ganz anderen Stellen der Zahlenreihe, und seine Gewichte passen nicht mehr. Eure Fotos sind nie genau gleich ausgerichtet: Das Bauteil liegt mal etwas weiter links, mal etwas höher. Genau damit kommt ein flaches Netz schlecht zurecht.

![Dasselbe Zahnrad 6 Pixel verschoben; das flache Netz erkennt im Buch nur bis 2 Pixel, das CNN bis 4 Pixel](bilder/07_Grafik_02_Verschieben.png)

Ein **CNN** (Convolutional Neural Network, Netz mit Faltungsschichten) geht anders vor. Es schaut sich immer nur eine kleine Nachbarschaft von Pixeln an, zum Beispiel 3 × 3, und prüft mit derselben kleinen Gewichtsmatrix jede Stelle des Bildes. Eine Kante wird dadurch überall gefunden, egal wo sie liegt. Das kennt ihr schon: Eure Filterkerne aus DS 05 haben genau so gearbeitet. Neu ist nur, dass das Netz die Zahlen in den Filtern selbst lernt.

### Wie eine Faltung rechnet

Eine **Faltung** legt eine kleine Matrix, den **Filter** (auch Kern genannt), auf die linke obere Ecke des Bildes. Dann multipliziert sie jedes Feld des Filters mit dem Pixel darunter und zählt alles zusammen. Das ergibt eine einzige Zahl, das erste Feld des Ergebnisses. Danach rückt der Filter eine Stelle nach rechts und rechnet wieder, bis er am Ende der Zeile ist, dann eine Zeile nach unten. Man kann sich den Filter wie eine kleine Schablone vorstellen, die über das Bild geschoben wird und an jeder Stelle misst, wie gut das Bild dort zum Muster der Schablone passt.

Das Buch rechnet das auf S. 121–123 mit Matrix A (die Zahlen 1 bis 16) und Matrix B (1, 2, 3, 4) vor. Oben links liegt B auf den Zahlen 1, 2, 5, 6, also 1·1 + 2·2 + 5·3 + 6·4 = 44. Eine Stelle weiter rechts liegt B auf 2, 3, 6, 7, also 2·1 + 3·2 + 6·3 + 7·4 = 54. Ein 2 × 2-Filter passt auf einem 4 × 4-Bild an 3 Stellen in jede Richtung, das Ergebnis ist deshalb 3 × 3 groß. Allgemein gilt: Ein Filter der Größe k macht ein Bild der Größe n zu einem Bild der Größe n − k + 1.

![Matrix A mal Matrix B ergibt 44 bis 144](bilder/07_Grafik_03_Faltung.png)

In PyTorch macht das `nn.Conv2d`. Die Zahlen bedeuten: 1 Kanal hinein, 1 Filter, also 1 Kanal heraus, Filtergröße 2. Normalerweise sucht das Netz die Zahlen im Filter selbst; hier setzen wir sie mit `weight.data` von Hand auf B, damit wir das Ergebnis aus dem Buch nachprüfen können. `bias=False` lässt den Zusatzwert weg, der sonst zu jedem Ergebnis addiert wird. Die Form (1, 1, 4, 4) heißt: ein Bild, ein Kanal, 4 × 4 Pixel. PyTorch erwartet immer einen Stapel, auch wenn er nur ein Bild enthält.

### Stride und Pooling: das Bild verkleinern

Mit `stride=2` rückt der Filter zwei Stellen weiter statt einer (S. 124–125). Er lässt also jede zweite Position aus, und das Ergebnis wird ungefähr halb so groß. Auf A bleiben dann nur die vier Ecken-Positionen übrig.

**Pooling** fasst Nachbarn zusammen. `nn.MaxPool2d(2)` teilt das Bild in 2 × 2-Felder und behält aus jedem Feld nur den größten Wert (S. 125–126). Höhe und Breite werden dadurch halbiert. Warum ausgerechnet der größte Wert? Nach einer Faltung bedeutet ein großer Wert „hier passt das Muster gut“. Das Pooling behält die Information, dass das Muster irgendwo in diesem 2 × 2-Feld vorkommt, und vergisst, an welchem der vier Pixel genau. Genau das hilft gegen kleine Verschiebungen (S. 127–128). Pooling hat nichts zu lernen, es hat keine Gewichte.

Warum verkleinert man das Bild überhaupt? Erstens wird weniger gerechnet. Zweitens sieht jeder Filter in der nächsten Schicht einen größeren Ausschnitt des ursprünglichen Fotos, denn ein Pixel nach dem Pooling steht für vier Pixel davor. Die ersten Schichten finden so kleine Dinge wie Kanten, spätere Schichten setzen daraus größere Formen zusammen.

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

**Was die Ausgabe zeigt:** Die drei Ausgaben sind die Zahlen aus dem Buch. Die Faltung ergibt 44 bis 144 als 3 × 3 (Abb. 4.6). Mit Stride 2 bleiben nur 44, 64, 124 und 144 (Abb. 4.8). Das Pooling auf A ergibt 6, 8, 14 und 16 (Abb. 4.13), jeweils das größte Element eines 2 × 2-Feldes. `detach()` sagt PyTorch nur, dass wir das Ergebnis anschauen und nicht damit lernen wollen; die Zahlen ändert es nicht.

### Dasselbe an einem Foto

Jetzt dasselbe an einem echten Foto, mit einem Filter, den ihr aus DS 05 kennt. Sobel-x hat links negative und rechts positive Zahlen. Wo das Bild überall gleich hell ist, heben sich die Zahlen auf, und es kommt ungefähr 0 heraus. Wo es von links nach rechts heller wird, kommt eine große positive Zahl heraus, wo es dunkler wird, eine große negative. Der Filter ist also ein Kantenmelder für senkrechte Kanten.

Damit wir mit einem einzigen 3 × 3-Filter arbeiten können, wird das Foto grau: Wir nehmen den Mittelwert der drei Farbkanäle. `padding=1` legt einen Rand aus Nullen um das Bild (S. 125). Ohne Rand würde das 64 × 64-Bild nach der Faltung 62 × 62, mit Rand bleibt es 64 × 64.

In einem echten CNN legt niemand die neun Zahlen fest. Sie starten als Zufallszahlen und werden beim Training gelernt, genauso wie die Gewichte in `nn.Linear` (S. 123). Bei einem Farbfoto hat ein Filter außerdem die Tiefe 3, also 3 × 3 × 3 Zahlen, eine Schicht pro Farbe; die drei Ergebnisse werden zu einer einzigen Merkmalskarte zusammengezählt (S. 123–124). Eine Faltungsschicht hat viele solcher Filter, und jeder liefert seine eigene Karte.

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

**Was die Ausgabe zeigt:** Beide Formen sind (1, 1, 64, 64), das Padding hat die Größe erhalten. Im rechten Bild sind gleichmäßige Flächen mittelgrau, also ungefähr 0. Senkrechte Kanten erscheinen hell oder dunkel, je nachdem, ob es dort heller oder dunkler wird. Waagerechte Kanten verschwinden fast, denn für sie ist dieser Filter blind. Ein CNN mit 64 Filtern kann 64 solcher Melder gleichzeitig lernen, für Kanten in jeder Richtung, für Farben, für Flecken.

> **Das Wichtigste aus Teil 1:** Ein Filter wird über das ganze Bild geschoben und misst an jeder Stelle, wie gut das Bild zu seinem Muster passt. Weil es überall derselbe Filter ist, wird ein Muster überall gefunden. Stride und Pooling machen das Bild kleiner; Pooling macht das Netz außerdem unempfindlicher gegen kleine Verschiebungen.

---

## Teil 2 · Das CNN für eure Fotos · bis 11:10

### Der Aufbau

Ein CNN hat zwei Teile (Buch S. 126–127, Abb. 4.14). Der erste Teil lernt **Merkmale**. Er besteht aus Blöcken mit Faltung, ReLU und Pooling, mehrmals hintereinander. Jede Faltungsschicht hat viele Filter, jeder Filter liefert ein eigenes Bild, eine **Merkmalskarte** (feature map). Aus den 3 Farbkanälen werden so 64 Kanäle, dann 128 und mehr. Gleichzeitig macht das Pooling die Karten immer kleiner. Das Foto wird also Schritt für Schritt von „viele Pixel, wenige Kanäle“ zu „wenige Pixel, viele Kanäle“. Am Ende steht nicht mehr, welche Farbe ein Pixel hat, sondern welche Merkmale in welcher Gegend des Fotos vorkommen.

Der zweite Teil **klassifiziert**. `Flatten` macht die kleinen Karten zu einer flachen Reihe, und eine `nn.Linear`-Schicht entscheidet wie in DS 09, zu welcher Klasse das Foto gehört. Der Unterschied zu DS 09: Die Linear-Schicht bekommt keine rohen Pixel mehr, sondern die Merkmale, die der erste Teil gefunden hat.

![Foto, vier Blöcke bis (256, 2, 2), Flatten 1024, Linear](bilder/07_Grafik_06_Aufbau.png)

### Was sich im Code ändert

Im Code ändert sich zuerst eine einzige Zeile im Dataset, genau wie im Buch auf S. 133, wo sie fett gedruckt ist. In DS 09 stand dort `view(-1, 3*64*64)`: Jedes Foto wurde flach gemacht, weil `nn.Linear` eine flache Reihe braucht. Jetzt steht dort `view(-1, 3, 64, 64)`: Das Foto bleibt ein Bild mit Kanälen, Höhe und Breite, denn eine Faltungsschicht braucht genau diese Form. Die `-1` heißt wie immer: so viele Fotos, wie da sind. Das Teilen durch 255 bleibt; es bringt die Pixelwerte in den Bereich von 0 bis 1, in dem das Netz gut lernt. `get_data` bleibt gleich. Die Übersicht zeigt, was sich gegenüber DS 09 ändert und was bleibt:

![DS 09 gegen DS 10: nur das Dataset und get_model ändern sich](bilder/07_Grafik_08_Code.png)

### Die Bausteine des Netzes

Für das Netz nehmen wir die Bausteine aus dem Buchbeispiel mit echten Fotos (Katzen und Hunde, S. 152–153). Die Funktion `conv_layer` packt vier Schichten zu einem Block, damit man nicht viermal dasselbe schreiben muss. `ni` ist die Zahl der Kanäle, die hineingehen, `no` die Zahl der Filter, also der Kanäle, die herauskommen.

- **`Conv2d`** ist die Faltung aus Teil 1, mit Filtern der Größe 3 × 3 und ohne Rand. Jetzt mit vielen Filtern, deren Zahlen gelernt werden.
- **`ReLU`** setzt alle negativen Werte auf 0 und lässt positive durch. Ohne diesen Knick wären mehrere Faltungen hintereinander wieder nur eine einzige große Rechnung aus Malnehmen und Zusammenzählen, und das Netz könnte nichts Komplizierteres lernen als eine Schicht. Ihr kennt ReLU schon aus dem flachen Netz.
- **`BatchNorm2d`** bringt die Werte nach jeder Faltung wieder in einen ähnlichen Bereich, so wie das Teilen durch 255 am Eingang. Es rechnet dafür je Kanal über den ganzen Stapel den Mittelwert und die Streuung aus und verschiebt die Werte so, dass sie um 0 liegen. Dazu lernt es je Kanal zwei eigene Zahlen, mit denen es diese Verschiebung wieder anpassen kann. Ohne diesen Schritt können die Werte von Schicht zu Schicht immer größer oder immer kleiner werden, und das Lernen wird langsam. Das Buch sagt auf S. 157, dass BatchNorm viel bringt.
- **`MaxPool2d(2)`** halbiert Höhe und Breite wie in Teil 1.

Das Buch rechnet mit 224 × 224 Pixeln und 512 Filtern. Für 64 × 64 auf dem Prozessor eures Rechners reichen vier Blöcke mit 64, 128, 256 und 256 Filtern, wie es der Kasten auf S. 157 vorschlägt (kleinere Bilder, weniger Schichten). Am Ende steht wie in DS 09 ein Ausgang je Klasse mit `CrossEntropyLoss`. Das Buch hat bei Katzen und Hunden nur einen Ausgang mit `Sigmoid` und `BCELoss`, weil es genau zwei Klassen sind; eine Gruppe von euch hat drei Klassen, und mit einem Ausgang je Klasse funktioniert derselbe Code für zwei und für drei.

Als Optimierer nimmt das Buch `Adam` mit der Lernrate 0,001 (S. 133, 153). SGD aus DS 09 verstellt jedes Gewicht um die Lernrate mal seine Steigung. Adam merkt sich zusätzlich, wie sich die Steigung jedes einzelnen Gewichts in den letzten Schritten verhalten hat, und passt die Schrittweite für jedes Gewicht selbst an. Bei tiefen Netzen kommt man damit meist schneller und zuverlässiger zu einem guten Ergebnis.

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

Diese Zelle gibt nichts aus; sie legt nur fest, wie Dataset und Netz aussehen. Gebaut wird das Netz erst in der nächsten Zelle.

### Die Form Block für Block

Woher kommt die Zahl `256 * 2 * 2` in der letzten Schicht? Das rechnet man Block für Block. Eine Faltung 3 × 3 ohne Rand macht das Bild um 2 kleiner (n − k + 1 aus Teil 1), das Pooling halbiert und rundet ab:

| Block | Faltung | Pooling | Kanäle |
|---|---|---|---|
| 1 | 64 → 62 | 62 → 31 | 3 → 64 |
| 2 | 31 → 29 | 29 → 14 | 64 → 128 |
| 3 | 14 → 12 | 12 → 6 | 128 → 256 |
| 4 | 6 → 4 | 4 → 2 | 256 → 256 |

Nach dem letzten Block sind es 256 Karten mit 2 × 2 Pixeln, flach also 256 · 2 · 2 = 1 024 Zahlen. Jede dieser 1 024 Zahlen steht für eine Gegend, die einen großen Teil des Fotos abdeckt. Das Buch zeigt die Formen mit `summary` aus dem Paket `torchsummary` (S. 153–154). Wir machen es ohne Zusatzpaket: Wir schicken einen Stapel Block für Block durch das Netz und geben nach jedem Block die Form und die Zahl der Gewichte aus. `next(iter(trn_dl))` holt dafür den ersten Stapel aus dem DataLoader. `torch.manual_seed(0)` sorgt dafür, dass die Zufallszahlen am Anfang bei allen gleich sind und eure Ergebnisse vergleichbar werden.

Die Gewichte einer Faltung zählt man wie im Buch auf S. 134: Filtergröße mal Eingangskanäle mal Zahl der Filter, dazu ein Bias je Filter. Für den ersten Block sind das 3 · 3 · 3 · 64 + 64 = 1 792. Dazu kommen 2 · 64 = 128 von `BatchNorm2d`, die zwei gelernten Zahlen je Kanal. Dieselben Zahlen stehen im Buch auf S. 154.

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

**Was die Ausgabe zeigt:** Die Eingabe ist (8, 3, 64, 64), ein Stapel mit 8 Fotos. Danach steht für jeden Block die Form, und ihr findet die Zahlen aus der Tabelle wieder: 31, 14, 6, 2. Die erste Zahl bleibt immer 8, denn alle 8 Fotos laufen gleichzeitig durch das Netz. Nach `Flatten` ist die Form (8, 1024), nach `Linear` steht für jedes Foto ein Wert je Klasse. Der erste Block hat 1 920 Gewichte (1 792 + 128). Die großen Blöcke 3 und 4 haben die meisten, weil dort viele Kanäle auf viele Filter treffen.

![Flaches Netz 12 291 002 Gewichte, CNN 964 354](bilder/07_Grafik_07_Gewichte.png)

Das CNN hat knapp eine Million Gewichte, das flache Netz aus DS 09 hatte über 12 Millionen, obwohl das CNN viel tiefer ist. Der Grund: Ein Filter hat nur 3 × 3 × Kanäle Gewichte und wird an jeder Stelle des Bildes wieder verwendet. Das flache Netz brauchte dagegen für jedes Pixel und jede Zwischenzelle ein eigenes Gewicht. Weniger Gewichte heißt auch: Das Netz kann mit wenigen Fotos weniger auswendig lernen.

> **Das Wichtigste aus Teil 2:** Ein CNN besteht aus Blöcken (Faltung, ReLU, BatchNorm, Pooling), die Merkmale finden, und einer Linear-Schicht am Ende, die entscheidet. Im Code ändern sich nur das Dataset (das Foto bleibt ein Bild) und `get_model`. Die Form wird von Block zu Block kleiner und tiefer.

---

## Teil 3 · Trainieren und vergleichen · bis 11:30

### Dieselbe Schleife, ein anderes Netz

Die Schleife ist dieselbe wie in DS 09, Zeichen für Zeichen. Zur Erinnerung, was in einer **Epoche** passiert: Der DataLoader gibt alle Trainingsfotos in gemischten Stapeln zu 8 heraus, und für jeden Stapel macht `train_batch` einen Lernschritt. Bei 80 Trainingsfotos sind das 10 Lernschritte je Epoche. Danach misst `accuracy` die Trefferquote, einmal auf den Trainingsfotos und einmal auf den Validierungsfotos. Beim Messen lernt das Netz nicht, denn `accuracy` steht unter `torch.no_grad()`.

Hier spielt `model.train()` und `model.eval()` zum ersten Mal eine echte Rolle. BatchNorm rechnet beim Training mit Mittelwert und Streuung des aktuellen Stapels und merkt sich nebenbei einen laufenden Durchschnitt. Beim Messen mit `model.eval()` nimmt es diesen gespeicherten Durchschnitt, damit das Ergebnis eines Fotos nicht davon abhängt, mit welchen anderen Fotos es zufällig im Stapel liegt. Beide Umschalter stehen schon in `train_batch` und `accuracy`, ihr müsst nichts ändern.

### Ein neues Wort: Validierung

Ein Wort ändern wir ab heute: Die Fotos im Ordner `test` nennen wir **Validierung**. Der Grund: Ab jetzt vergleichen wir mit diesen Fotos Netze und Einstellungen und suchen das bessere aus, heute das CNN gegen das flache Netz, in DS 11 verschiedene Lernraten und Epochenzahlen. Jede solche Entscheidung passt das Netz ein kleines Stück an genau diese Fotos an, auch wenn das Netz sie nie zum Lernen bekommt. Wer oft genug an denselben Fotos auswählt, findet irgendwann eine Einstellung, die zufällig gerade dort gut passt. Ein Ergebnis auf diesen Fotos ist deshalb leicht geschönt. Das Buch nennt diesen Teil der Daten genauso `val_dl` (S. 154–155: `val = cats_dogs(test_data_dir)`). Einen echten **Test**, mit Fotos, mit denen nie etwas entschieden wurde, machen wir am Ende in DS 13.

Jede Zeile der Ausgabe zeigt die Nummer der Epoche, den mittleren Verlust im Training, die Trefferquote im Training und die Trefferquote in der Validierung. Zehn Epochen dauern auf dem Schulrechner etwa eine Minute, weil eine Faltung viel mehr zu rechnen hat als eine einzige `nn.Linear`-Schicht: Jeder Filter wird an jeder Stelle des Bildes neu angelegt. Wartet, bis die zehnte Zeile da ist.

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

**Was die Ausgabe zeigt:** Der Verlust sollte von Epoche zu Epoche kleiner werden, die Trefferquote im Training größer. Ein Wert von 1.0 heißt 100 %. Die Validierung schwankt stärker als das Training, weil es nur wenige Fotos sind: Bei 20 Validierungsfotos ändert ein einziges Foto die Trefferquote schon um 5 Prozentpunkte.

Die Kurven zeigen dasselbe als Bild, wie Abb. 4.18 im Buch. Links der Verlust, rechts die Trefferquoten. Die gestrichelte Linie bei 50 % ist das Ergebnis des flachen Netzes aus DS 09 beim Ersatzdatensatz, also Raten bei zwei Klassen.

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

### Was das Ergebnis bedeutet

Beim Ersatzdatensatz steigt die Trefferquote im Training jetzt bis nahe 100 %, und auch in der Validierung liegt sie deutlich über dem Raten des flachen Netzes. Das CNN lernt also tatsächlich etwas aus den Fotos. Die Antwort auf die Frage der Stunde ist damit: ja, besser.

Aber zwischen Training und Validierung bleibt eine Lücke. Die Trainingsfotos kennt das Netz fast perfekt, bei neuen Fotos liegt es öfter daneben. Es hat einen Teil der Trainingsfotos auswendig gelernt, statt nur das zu lernen, was alle Fotos einer Klasse gemeinsam haben. Das nennt man **Überanpassung** (overfitting). Man kennt das aus der Schule: Wer die Lösungen eines Übungsblatts auswendig lernt, schafft genau dieses Blatt fehlerfrei, aber nicht die Schulaufgabe mit neuen Aufgaben. Die Trefferquote im Training sagt deshalb wenig darüber, wie gut ein Netz wirklich ist. Was zählt, ist die Validierung.

Das Buch zeigt auf S. 158–159, woran das vor allem liegt. Mit 500 Bildern je Klasse kommt dasselbe CNN bei neuen Bildern nur auf etwa 66 %, mit mehr Bildern wird es immer besser. Ihr habt etwa 40 je Klasse. Mit so wenigen Fotos findet ein Netz mit einer Million Gewichten leicht Zufälligkeiten, die nur in den Trainingsfotos vorkommen: einen Schatten, eine bestimmte Stelle auf dem Tisch.

Das Netz ist jetzt besser, das Ergebnis aber noch nicht gut. Daran arbeiten die nächsten Stunden: In DS 11 schauen wir auf das Training selbst, also Lernrate, Epochen und den Verlust in der Validierung. In DS 12 nehmen wir ein Netz, das schon an sehr vielen Bildern vorgelernt hat.

> **Das Wichtigste aus Teil 3:** Das CNN schlägt das flache Netz deutlich. Die Lücke zwischen Training und Validierung zeigt Überanpassung, vor allem wegen der wenigen Fotos. Ab heute heißen die Fotos zum Vergleichen Validierung; der echte Test kommt in DS 13.

---

## Teil 4 · Was die Filter sehen · bis 11:40

Ein CNN ist kein Rätsel, in das man nicht hineinschauen kann. Welche Merkmale hat es gelernt? Das Buch schaut dafür auf S. 142–143 in die erste Schicht: Es schickt ein Bild nur durch den ersten Block und zeigt die 64 Merkmalskarten, eine je Filter. Jede Karte zeigt, wo im Foto der jeweilige Filter angeschlagen hat. Hell heißt: Hier passt das Foto gut zum Muster dieses Filters.

So funktioniert der Code: `trn_dl.dataset[0]` holt das erste Trainingsfoto mit seiner Klassennummer, schon durch 255 geteilt und in der Form (3, 64, 64). `model.children()` liefert die Blöcke des Netzes der Reihe nach, `[:1]` nimmt nur den ersten, und `nn.Sequential` macht daraus ein eigenes kleines Netz. Es benutzt dieselben gelernten Filter, denn es ist kein neues Netz, sondern ein Blick auf den Anfang des alten. `foto[None]` macht aus dem einzelnen Foto einen Stapel mit einem Foto, denn ein Netz erwartet immer einen Stapel. `[0]` nimmt dieses eine Foto wieder heraus. Zum Anzeigen dreht `permute(1, 2, 0)` die Achsen zurück, weil matplotlib die Farben am Ende erwartet.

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

**Was die Ausgabe zeigt:** Die Form ist (64, 31, 31): 64 Karten, jede 31 × 31 groß (62 nach der Faltung, halbiert durch das Pooling). Vergleicht die Karten mit dem Foto darüber. Manche Karten heben Kanten in einer Richtung hervor wie euer Sobel-Filter aus Teil 1, manche helle oder dunkle Flächen, manche eine bestimmte Farbe oder den Untergrund. Einige Karten sind fast leer: Diese Filter melden sich bei diesem Foto kaum, vielleicht aber bei einem anderen.

Niemand hat diese Filter festgelegt. Sie haben als Zufallszahlen angefangen, und das Netz hat sie in zehn Epochen aus euren Fotos gelernt, weil sie den Verlust kleiner gemacht haben. Genau das unterscheidet ein CNN von den Merkmalen von Hand aus DS 03 bis DS 06: Dort habt ihr entschieden, welche Kanten, Farben und Formen wichtig sind. Hier entscheidet das Netz selbst, und es braucht dafür nur genug Beispiele.

> **Das Wichtigste aus Teil 4:** Die erste Schicht eines CNN lernt einfache Melder für Kanten, Flächen und Farben. Die späteren Schichten setzen daraus größere Formen zusammen. Die Merkmale werden nicht von Hand festgelegt, sondern aus den Fotos gelernt.

## Zusammenfassung

| Frage | Antwort |
|---|---|
| Warum reicht das flache Netz nicht? | Es kennt keine Nachbarschaft von Pixeln und hat für jede Stelle eigene Gewichte; schon kleine Verschiebungen stören es. |
| Was macht eine Faltung? | Ein kleiner Filter wird über das Bild geschoben und misst an jeder Stelle, wie gut das Bild zu seinem Muster passt. |
| Was machen Stride und Pooling? | Sie verkleinern das Bild; Pooling behält das stärkste Signal und macht das Netz unempfindlicher gegen Verschiebung. |
| Was ändert sich im Code gegenüber DS 09? | Das Dataset (`view(-1, 3, 64, 64)`) und `get_model`. Alles andere bleibt. |
| Wie viele Gewichte hat das CNN? | 964 354 bei zwei Klassen, gegen über 12 Millionen beim flachen Netz. |
| Was zeigt das Ergebnis? | Besser als Raten, aber eine Lücke zwischen Training und Validierung: Überanpassung, vor allem wegen weniger Fotos. |
| Was heißt Validierung? | Die Fotos, mit denen wir Netze vergleichen und auswählen. Der echte Test kommt in DS 13. |
