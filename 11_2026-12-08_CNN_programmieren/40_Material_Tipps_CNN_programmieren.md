# DS 11 · Tipps zum Notebook · nur bei Bedarf öffnen

Zu jeder Aufgabe gibt es Tipps in Stufen. Lest immer nur den nächsten Tipp und probiert es dann wieder selbst. Im Notebook von DS 10 steht fast alles, was ihr heute braucht.

## 1a · Ein Convolutional Layer

1. Die ersten 8 Fotos bekommt ihr mit `tr_images[:8]`. Sie sind noch ganze Zahlen von 0 bis 255.
2. `.float()` macht Kommazahlen daraus, `/ 255` bringt sie zwischen 0 und 1.
3. Einen Layer legt man an wie eine Variable: `faltung = nn.Conv2d(3, 8, 3)`. Dann ruft man ihn wie eine Funktion auf: `faltung(x)`.
4. Die Form zeigt `.shape`. Warum 62? Ein 3 × 3-Filter passt in 64 Pixel an 64 − 3 + 1 = 62 Stellen.

## 1b · Die Weights zählen

1. `faltung.weight` sind die Zahlen in den Filtern, `faltung.bias` die Zusatzwerte.
2. `faltung.parameters()` liefert beide. `p.numel()` zählt die Zahlen in einem davon.
3. `sum(p.numel() for p in faltung.parameters())` zählt alles zusammen.

## 2a · conv_layer

1. Die Funktion bekommt `ni, no, kernel_size, stride=1` und gibt **eine** Sache zurück: `return nn.Sequential(…)`.
2. In die Klammer von `nn.Sequential` kommen die vier Layers, durch Kommas getrennt, in dieser Reihenfolge: Convolution, ReLU, BatchNorm, Pooling.
3. Die Convolution bekommt alle vier Werte: `nn.Conv2d(ni, no, kernel_size, stride)`. `BatchNorm2d` braucht die Zahl der Channels, die aus der Convolution kommen, also `no`.
4. Buch S. 152 zeigt genau diese Funktion.

## 2b · get_model

1. Das Netz ist ein großes `nn.Sequential`: vier Aufrufe von `conv_layer`, dann `nn.Flatten()`, dann `nn.Linear(…)`.
2. Die Channels müssen zusammenpassen: Was ein Block herausgibt, muss der nächste hereinbekommen. `conv_layer(3, 64, 3)`, dann `conv_layer(64, 128, 3)` …
3. Die Zahl in `nn.Linear`: Ein Block macht aus der Größe n erst n − 2 (Convolution) und dann die Hälfte, abgerundet (Pooling). 64 → 62 → 31, dann 29 → 14, dann 12 → 6, dann 4 → 2. Am Ende stehen 256 Karten mit 2 × 2 Pixeln.
4. Die Funktion endet mit `return model, loss_fn, optimizer`. `Adam` braucht `model.parameters()`, deshalb muss das Modell vorher angelegt sein.

## 3a · Die eine Zeile im Dataset

1. In DS 09 stand an dieser Stelle `x = x.view(-1, 3 * 64 * 64)`: Jedes Foto wurde flach.
2. Eine Convolutional Layer braucht Channels, Höhe und Breite. Also bleibt jedes Foto (3, 64, 64).
3. `-1` heißt: so viele Fotos, wie da sind.
4. `len(trn_dl)` gibt die Zahl der Batches an, nicht die Zahl der Fotos.

## 3b · val_loss

1. Kopiert `accuracy` aus der zweiten Zelle und benennt sie um.
2. Statt `prediction.max(-1)` und dem Vergleich rechnet ihr den Loss: `loss_fn(prediction, y)`.
3. `.item()` macht aus dem Tensor eine gewöhnliche Zahl.
4. Die Funktion braucht `loss_fn` als vierten Parameter: `def val_loss(x, y, model, loss_fn):`.

## 3c · Die Schleife

1. Ihr ändert nur die zwei Zeilen mit `# NEU`, alles andere bleibt.
2. NEU 1 steht in der Schleife über `val_dl`, also gleich eingerückt wie die Zeile mit `accuracy` darüber. Sie ruft eure Funktion auf: `val_loss(x, y, model, loss_fn)`, und hängt das Ergebnis mit `.append(…)` an `val_epoch_losses` an.
3. NEU 2 steht nach der Schleife über die Batches, gleich eingerückt wie `losses.append(…)`. Vorbild ist genau diese Zeile: statt `losses` und `epoch_losses` nehmt ihr `val_losses` und `val_epoch_losses`.
4. Meldung `IndexError: list index out of range` bei `val_losses[-1]`: NEU 2 fehlt noch.

## Stufe 4 · Experiment

- **Die Zahl in `nn.Linear` passt nicht mehr?** Die Prüfzelle aus Stufe 2 noch einmal ausführen. Die Fehlermeldung `mat1 and mat2 shapes cannot be multiplied (8xNNNN and …)` nennt die richtige Zahl NNNN.
- **Stride statt Pooling:** In `conv_layer` die Zeile mit `MaxPool2d` löschen und das Komma davor nicht vergessen. In `get_model` jeden Block so aufrufen: `conv_layer(3, 64, 3, stride=2)`.
- **Ein Block weniger:** Die Zeile mit dem vierten `conv_layer` löschen. Nach drei Blöcken sind es 256 Karten mit 6 × 6 Pixeln.
- **SGD:** Den Import `from torch.optim import SGD` in die Zelle mit `get_model` schreiben.
- **Ändert sich nichts?** Nach jeder Änderung zuerst die Zelle mit der Funktion ausführen, dann die Schleife. Die Schleife holt sich das Netz mit `get_model()` jedes Mal neu.
- **Nach dem Experiment wieder zurück?** Die Lösung der Basis steht im Notebook von DS 10, Teil 2.
