# DS 13 · Hyperparameter: eine Stellschraube untersuchen

Ihr arbeitet mit `unser_cnn.py` aus diesem Ordner. Es ist das Skript der Code-Landkarte, jetzt mit 20 Epochen. Die Zeilen mit Hyperparametern sind im Skript mit `# HYPERPARAMETER` markiert. Am Ende der Ausgabe stehen zwei Zeilen Zusammenfassung, zum Beispiel:

```
Letzte Epoche: Training 1.0  Validierung 0.75  Lücke 0.25
Kleinster Validierungs-Verlust in Epoche 14 ( 0.408 )
```

## Teil 1 · Die Hyperparameter in unserem Skript

**Parameter** sind die Weights und Biases. Sie stellt das Netz beim Lernen selbst ein, bei uns 964 354 Stück. **Hyperparameter** stellen wir ein, bevor das Training startet. Sie bestimmen, wie das Netz gebaut ist und wie es lernt.

### Epochen · Zeile 103

Eine Epoche heißt: Das Netz hat jedes Trainingsfoto einmal gesehen und daraus gelernt. Zu wenige Epochen, und das Netz ist noch nicht fertig. Zu viele, und es lernt die Trainingsfotos auswendig.

```python
for epoch in range(20):
```

### Learning Rate · Zeile 69

Wie weit ein Lernschritt die Weights verstellt: neu = alt − Learning Rate · Steigung (Plakat C). Zu klein: Das Netz lernt sehr langsam. Zu groß: Es springt über das Ziel hinaus, die Kurven zappeln.

```python
optimizer = Adam(model.parameters(), lr=1e-3)
```

`1e-3` heißt 0,001; `1e-2` ist zehnmal größer, `1e-4` zehnmal kleiner.

### Optimizer · Zeile 69

Die Regel, nach der die Weights verstellt werden. `SGD` geht genau der Steigung nach: neu = alt − Learning Rate · Steigung. Kleine Learning Rate heißt hier wirklich kleine Schritte. `Adam` merkt sich zusätzlich die Richtung der letzten Schritte und nimmt Schwung mit; außerdem passt es die Schrittweite für jedes Weight selbst an. Deshalb lernt Adam auch mit kleiner Learning Rate noch schnell. Die passende Learning Rate hängt also vom Optimizer ab.

```python
optimizer = torch.optim.SGD(model.parameters(), lr=1e-3)
```

### Batch Size · Zeile 44

Wie viele Fotos zusammen einen Lernschritt bestimmen. Bei 80 Trainingsfotos und Batch Size 8 macht das Netz 10 Lernschritte je Epoche. Kleine Batches geben viele, aber unruhige Schritte; große Batches wenige, ruhige Schritte.

```python
trn_dl = DataLoader(train, batch_size=8, shuffle=True)
```

### Blöcke · Zeilen 61 bis 64

Jede Zeile `conv_layer(...)` ist ein Block: Faltung, ReLU, BatchNorm, MaxPool. Jeder Block macht das Bild kleiner und findet aus den Merkmalen davor neue. Nach dem letzten Block macht `nn.Flatten()` alles zu einer langen Reihe, und `nn.Linear` (der Kopf) entscheidet. Wer Blöcke weglässt, muss die Zahl in `nn.Linear` neu ausrechnen.

```python
conv_layer(3, 64, 3),       # Channels rein, Filter, Filtergröße
conv_layer(64, 128, 3),
conv_layer(128, 256, 3),
conv_layer(256, 256, 3),
nn.Flatten(),
nn.Linear(256 * 2 * 2, len(klassen))
```

### Filtergröße · letzte Zahl in den Zeilen 61 bis 64

Wie viele Nachbarpixel ein Filter auf einmal sieht: 3 heißt 3 × 3 Pixel. Ein Filter erkennt nur Muster, die in sein Fenster passen, etwa eine Kante oder einen Riss. Größere Filter lassen das Bild schneller schrumpfen.

**Größenkette:** Nach jedem Block ist das Bild (Größe − Filtergröße + 1) // 2 groß. `//` heißt: geteilt und abgerundet. Bei uns: 64 → 31 → 14 → 6 → 2.

### Augmentation · neue Zeilen nach Zeile 73

Augmentation heißt: Die Trainingsfotos werden beim Lernen jedes Mal ein wenig verändert. Das Netz sieht so jede Epoche etwas andere Fotos und kann sie schwerer auswendig lernen; es ist, als hätte man mehr Fotos. Erlaubt ist nur eine Veränderung, nach der das Foto noch zur selben Klasse gehört: Ein Riss bleibt gespiegelt ein Riss.

Die Zeilen kommen in `train_batch` direkt nach `model.train()`. Dort ist `x` der Batch, der gleich gelernt wird: 8 Fotos, Form (8, 3, 64, 64), Werte 0 bis 1. Weil die Zeilen nur in `train_batch` stehen, werden nur die Trainingsfotos verändert. Die Testfotos bleiben, wie sie sind.

**Der Zufall:** `torch.rand(1)` würfelt eine Zahl zwischen 0 und 1, bei jedem Aufruf eine neue. Jeder Batch wird also anders behandelt.

**Spiegeln:** mal spiegeln, mal nicht.

```python
    model.train()
    x = x.flip(3) if torch.rand(1) < 0.5 else x
```

Gelesen: Ist die gewürfelte Zahl kleiner als 0.5, dann ist `x` der gespiegelte Batch, sonst bleibt `x`, wie es ist. Das passiert in der Hälfte der Fälle. `flip(3)` dreht die Achse 3 um, das ist die Breite: links und rechts tauschen. Über eine Epoche mit 10 Batches ist so jedes Foto mal gespiegelt, mal nicht.

**Helligkeit:** jedes Mal ein anderer Faktor.

```python
    model.train()
    x = (x * (0.6 + 0.8 * torch.rand(1))).clamp(0, 1)
```

Gelesen: Die Zufallszahl 0 bis 1 wird zu einem Faktor 0.6 bis 1.4 (0.6 + 0.8 · Zufall). Alle Pixel mal 0.6 macht den Batch dunkler, mal 1.4 heller, wie bei anderem Licht (DS 07). `.clamp(0, 1)` schneidet ab, was über 1 geht: heller als Weiß gibt es nicht.

**Beides:** erst die Zeile zum Spiegeln, darunter die zur Helligkeit.

Genauer wäre es, jedes Foto einzeln zu würfeln statt den ganzen Batch. Das macht man später mit fertigen Bausteinen aus `torchvision` (`RandomHorizontalFlip`, `ColorJitter`), ab DS 14.

## Teil 2 · So arbeitet ihr in der Gruppe (bis 11:45)

1. **Basis:** Jede Person startet `unser_cnn.py` unverändert auf dem eigenen Laptop (etwa eine Minute).
2. **Aufteilen:** Jede Person rechnet einen anderen Lauf eurer Gruppe. Immer nur **eine** Sache ändern. Vor dem nächsten Lauf die Änderung zurücknehmen (Strg+Z).
3. **Notieren:** die zwei Zeilen Zusammenfassung in eure Tabelle, von den Kurven ein Bildschirmfoto (Windows: Win+Umschalt+S).
4. **Vergleichen** immer mit der Basis vom selben Laptop. Verschiedene Laptops rechnen nicht ganz gleich.
5. **Vorbereiten:** In 3 Minuten zeigt ihr der Klasse die Kurven der Basis und eurer auffälligsten Änderung und beantwortet eure Leitfrage in zwei Sätzen.

## Gruppe A · Netzaufbau (3 Personen)

**Leitfrage:** Was passiert, wenn das Netz weniger Blöcke oder andere Filtergrößen hat?

**Nachschlagen:** Infoblatt B aus DS 12 (Repository, Ordner `12_2026-12-15_CNN_Stueck_fuer_Stueck/Gruppe_B`), Abschnitt 3c „Die Größe ergibt sich“ und 3d „Rumpf und Kopf“; Plakat B an der Wand. Dort steht die Größenkette für Filter 3 × 3; in Teil 1 dieses Arbeitsblatts die Regel für jede Filtergröße.

| Lauf | Was ihr ändert | Größe nach dem letzten Block | Zahl in `nn.Linear` |
|---|---|---|---|
| Basis | nichts | 2 | `256 * 2 * 2` |
| 3 Blöcke | Zeile 64 löschen | | `256 * … * …` |
| 2 Blöcke | Zeilen 63 und 64 löschen | | `128 * … * …` |
| Filter 1 × 1 | in den Zeilen 61 bis 64 die letzte 3 durch 1 ersetzen | | `256 * … * …` |
| Filter 5 × 5 | in den Zeilen 61 bis 64 die letzte 3 durch 5 ersetzen. Startet erst mit vier Blöcken: Was passiert? Dann Zeile 64 löschen | | `256 * … * …` |

Rechnet die Größe mit der Größenkette aus Teil 1 aus, bevor ihr startet. **Selbstkontrolle:** Ist eure Zahl falsch, bricht das Skript mit `mat1 and mat2 shapes cannot be multiplied (8x… and …x2)` ab. Die erste Zahl hinter `8x` ist die richtige.

| Lauf | Training | Validierung | Lücke | Validierungs-Verlust in Epoche 20 |
|---|---|---|---|---|
| Basis | | | | |
| 3 Blöcke | | | | |
| 2 Blöcke | | | | |
| Filter 1 × 1 | | | | |
| Filter 5 × 5 (3 Blöcke) | | | | |

1. Bei welchem Lauf steigt der Validierungs-Verlust am stärksten? Was heißt das?
2. Rechnet für die Basis und für 2 Blöcke aus, wie viele Weights der Kopf hat (Zahl in `nn.Linear` · 2 + 2). Was fällt euch auf?
3. Warum kann ein Netz mit 1 × 1-Filtern einen Riss schlecht erkennen?
4. Warum geht 5 × 5 nicht mit vier Blöcken? Vergleicht 5 × 5 mit dem Lauf „3 Blöcke“: Was ändert die größere Filtergröße allein?

## Gruppe B · Learning Rate und Optimizer (2 Personen)

**Leitfrage:** Wie hängen Schrittweite und Optimizer zusammen?

**Nachschlagen:** Infoblatt C aus DS 12 (Ordner `Gruppe_C`), Abschnitt 3b „Ein Lernschritt mit echten Zahlen“ und 3c „Was die Steigung bedeutet“; Plakat C an der Wand; Teil 1 dieses Arbeitsblatts, Abschnitt Optimizer; AYYADEVARA S. 95–98.

Ihr ändert nur Zeile 69.

| Lauf | Zeile 69 |
|---|---|
| Basis | `optimizer = Adam(model.parameters(), lr=1e-3)` |
| Adam, `1e-1` | `optimizer = Adam(model.parameters(), lr=1e-1)` |
| Adam, `1e-2` | `optimizer = Adam(model.parameters(), lr=1e-2)` |
| Adam, `1e-4` | `optimizer = Adam(model.parameters(), lr=1e-4)` |
| SGD, `1e-3` | `optimizer = torch.optim.SGD(model.parameters(), lr=1e-3)` |
| SGD, `1e-4` | `optimizer = torch.optim.SGD(model.parameters(), lr=1e-4)` |

| Lauf | Verlust Training Epoche 1 | Epoche 5 | Epoche 20 | Validierung | Lücke | Wie sehen die Kurven aus? |
|---|---|---|---|---|---|---|
| Basis: Adam, `1e-3` | | | | | | |
| Adam, `1e-1` | | | | | | |
| Adam, `1e-2` | | | | | | |
| Adam, `1e-4` | | | | | | |
| SGD, `1e-3` | | | | | | |
| SGD, `1e-4` | | | | | | |

Den Verlust jeder Epoche lest ihr in der zweiten Spalte der Ausgabe ab.

1. Bei welcher Learning Rate lernt Adam so gut wie nichts? Woran seht ihr das?
2. Warum zappeln die Kurven bei großer Learning Rate? Zeichnet es an einer Parabel wie auf der Folie zur Learning Rate.
3. Vergleicht Adam und SGD bei `1e-4`: Wie schnell fällt der Verlust im Training? Erklärt den Unterschied mit dem, was die beiden Optimizer tun (Teil 1).
4. Welche Learning Rate würdet ihr für SGD wählen, welche für Adam? Begründet mit euren Kurven.

**Wer fertig ist:** SGD mit `1e-2`. Passt das besser zu SGD?

## Gruppe C · Augmentation (2 Personen)

**Leitfrage:** Machen Spiegeln und Helligkeit die Lücke kleiner?

**Nachschlagen:** Teil 1 dieses Arbeitsblatts, Abschnitt Augmentation: was die Zeilen Schritt für Schritt tun. Warum anderes Licht ein Problem ist: euer Datenblatt und die Beleuchtungsversuche aus DS 07. Dass ein Netz schon an kleinen Verschiebungen scheitern kann: AYYADEVARA S. 135–137.

| Lauf | Was ihr ändert |
|---|---|
| Basis mit Seed 1 | nur Zeile 98: `torch.manual_seed(1)`. Damit seht ihr, wie viel allein der Zufall ausmacht. Danach wieder 0. |
| Spiegeln | neue Zeile nach Zeile 73 (Teil 1, Augmentation) |
| Helligkeit | neue Zeile nach Zeile 73 (Teil 1, Augmentation) |
| beides | beide Zeilen nach Zeile 73 |

| Lauf | Training | Validierung | Lücke | kleinster Validierungs-Verlust in Epoche |
|---|---|---|---|---|
| Basis | | | | |
| Basis mit Seed 1 | | | | |
| Spiegeln | | | | |
| Helligkeit | | | | |
| beides | | | | |

1. Um wie viele Testfotos unterscheidet sich Seed 1 von der Basis? (20 Testfotos: ein Foto = 0.05)
2. Verändert die Augmentation die Lücke um mehr als der Zufall?
3. Schaut auf die Kurve der Validierung in den letzten fünf Epochen: Wie stark springt sie? Wie sicher ist dann die Zahl aus der letzten Epoche?
4. Die Idee hinter Augmentation ist gut. Warum hilft sie bei uns trotzdem wenig? Tipp: Wie viele verschiedene Fotos hat das Netz am Ende wirklich gesehen?

**Wer fertig ist:** Wählt eine eigene Augmentation, nach der das Foto noch zur selben Klasse gehört (zum Beispiel oben-unten spiegeln: `x.flip(2)`). Ist sie für unsere Bauteile erlaubt?
