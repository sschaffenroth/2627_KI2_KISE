# DS 13 · Eine Stellschraube untersuchen

Startet `unser_cnn.py` zuerst unverändert: das ist eure **Basis**. Dann ändert ihr je Lauf **eine** Sache und vergleicht die Kurven mit der Basis. Wie man ändert, steht hinten.

## Gruppe A · Netzaufbau

**Auftrag:** Wie verändern Blöcke und Filtergröße den Loss?

![Die Netze von Gruppe A: Blöcke, Filtergröße, Kopf](02_Arbeitsblatt_Netzaufbau.png)

Probiert aus, je ein Lauf:

1. **3 Blöcke:** Block 4 weglassen.
2. **2 Blöcke:** Block 3 und 4 weglassen.
3. **Filter 1 × 1:** alle vier Blöcke mit Filtergröße 1.
4. **Filter 5 × 5:** Filtergröße 5. Startet erst mit vier Blöcken: Was passiert? Dann mit drei.

Bei jedem Lauf rechnet ihr die Zahl in `nn.Linear` neu aus (die ? im Bild).

*Nachschlagen:* Infoblatt B aus DS 12 (Ordner `Gruppe_B`), 3c und 3d; Plakat B.

## Gruppe B · Learning Rate und Optimizer

**Auftrag:** Wie verändern Learning Rate und Optimizer den Loss?

Die Basis lernt mit **Adam** und der Learning Rate `1e-3` (0,001). Ihr ändert nur Zeile 69.

Probiert aus, je ein Lauf:

- **Adam, andere Learning Rate:** `1e-1` (100-mal größer) · `1e-2` (10-mal größer) · `1e-4` (10-mal kleiner)
- **SGD statt Adam:** `1e-3` (wie die Basis) · `1e-4`

Schaut vor allem auf die Kurve des Trainings-Verlusts: Wie schnell fällt sie, wie ruhig ist sie?

*Nachschlagen:* Infoblatt C aus DS 12 (Ordner `Gruppe_C`), 3b und 3c; Plakat C; AYYADEVARA S. 95–98.

## Gruppe C · Augmentation

**Auftrag:** Wie verändert Augmentation den Loss?

Augmentation heißt: Die Trainingsfotos werden vor jedem Lernschritt zufällig verändert, bevor sie ins Netz gehen. Das Netz sieht so jede Epoche etwas andere Fotos. Die Testfotos bleiben, wie sie sind.

![Augmentation an einem Trainingsfoto](02_Arbeitsblatt_Augmentation.png)

Probiert aus, je ein Lauf:

1. **Spiegeln:** Mal wird das Foto links-rechts gespiegelt, mal nicht, per Zufall je zur Hälfte.
2. **Helligkeit:** Das Foto wird per Zufall dunkler oder heller (mal 0.6 bis 1.4).
3. **Beides.**
4. **Zum Vergleich: Basis mit Seed 1.** Nichts verändert, nur ein anderer Zufall. So viel macht der Zufall allein aus.

*Nachschlagen:* eure Beleuchtungsversuche aus DS 07; AYYADEVARA S. 135–137.

---

## So ändert ihr die Hyperparameter

**Parameter** (Weights, Bias) stellt das Netz beim Lernen selbst ein. **Hyperparameter** stellen wir ein, bevor das Training startet. Im Skript sind sie mit `# HYPERPARAMETER` markiert.

### Blöcke · Zeilen 61 bis 66 (Gruppe A)

Jede Zeile `conv_layer(...)` ist ein Block; jeder macht das Bild kleiner. Weniger Blöcke: Zeilen löschen und die Zahl in `nn.Linear` anpassen.

```python
        conv_layer(3, 64, 3),        # Channels rein, Filter, Filtergröße
        conv_layer(64, 128, 3),
        conv_layer(128, 256, 3),     # 3 Blöcke: Zeile 64 löschen
        conv_layer(256, 256, 3),     # 2 Blöcke: Zeilen 63 und 64 löschen
        nn.Flatten(),
        nn.Linear(256 * 2 * 2, len(klassen))
```

**Größenkette:** Nach jedem Block ist das Bild (Größe − Filtergröße + 1) // 2 groß (`//` = teilen und abrunden). Basis: 64 → 31 → 14 → 6 → 2. `nn.Linear` bekommt: Filter des letzten Blocks · Größe · Größe.

**Selbstkontrolle:** Ist die Zahl falsch, bricht das Skript ab mit `mat1 and mat2 shapes cannot be multiplied (8x… and …x2)`. Die Zahl hinter `8x` ist die richtige.

### Filtergröße · letzte Zahl in den Zeilen 61 bis 64 (Gruppe A)

Wie viele Nachbarpixel ein Filter auf einmal sieht. In allen vier Zeilen die letzte 3 durch 1 oder 5 ersetzen, dann `nn.Linear` mit der Größenkette anpassen.

### Learning Rate · Zeile 69 (Gruppe B)

Wie weit ein Lernschritt die Weights verstellt. `1e-3` heißt 0,001; `1e-2` ist zehnmal größer, `1e-4` zehnmal kleiner.

```python
    optimizer = Adam(model.parameters(), lr=1e-3)
```

### Optimizer · Zeile 69 (Gruppe B)

Die Regel, nach der die Weights verstellt werden. **SGD** rechnet genau neu = alt − Learning Rate · Steigung: kleine Learning Rate, kleine Schritte. **Adam** nimmt Schwung mit und passt die Schrittweite für jedes Weight selbst an. Deshalb passt zu jedem Optimizer eine andere Learning Rate.

```python
    optimizer = torch.optim.SGD(model.parameters(), lr=1e-3)
```

### Augmentation · neue Zeilen nach Zeile 73 (Gruppe C)

Die Trainingsfotos werden beim Lernen jedes Mal etwas verändert, als hätte man mehr Fotos. Erlaubt ist nur, was die Klasse nicht ändert: Ein Riss bleibt gespiegelt ein Riss. Die Zeilen stehen in `train_batch`, also nur beim Lernen; die Testfotos bleiben, wie sie sind. `torch.rand(1)` würfelt jedes Mal eine neue Zahl zwischen 0 und 1.

```python
    model.train()
    x = x.flip(3) if torch.rand(1) < 0.5 else x               # Spiegeln
    x = (x * (0.6 + 0.8 * torch.rand(1))).clamp(0, 1)         # Helligkeit
```

- **Spiegeln:** Ist die Zufallszahl kleiner als 0.5, wird der Batch links-rechts gespiegelt, sonst nicht. So ist jedes Foto mal gespiegelt, mal nicht.
- **Helligkeit:** Alle Pixel mal einem Faktor zwischen 0.6 und 1.4: dunkler oder heller, wie anderes Licht. `.clamp(0, 1)` schneidet ab, was heller als Weiß wäre.
- **Beides:** beide Zeilen untereinander.

### Seed · Zeile 98 (Gruppe C)

Der Seed legt den Zufall fest: Startwerte der Weights, Mischen der Batches. `torch.manual_seed(1)` statt `0` zeigt, wie viel allein der Zufall ausmacht. Danach wieder 0.

### Nicht in den Gruppen

- **Epochen** (Zeile 103, `range(20)`): wie oft das Netz alle Trainingsfotos sieht. Zu wenige: nicht fertig; zu viele: auswendig.
- **Batch Size** (Zeile 44, `batch_size=8`): wie viele Fotos einen Lernschritt bestimmen.
