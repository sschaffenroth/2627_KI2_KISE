# DS 11 · Python mit PyTorch auf dem eigenen Laptop

Am Dienstag, 08.12., ist Distanzunterricht. Ihr programmiert das CNN aus DS 10 selbst, und zwar auf eurem eigenen Laptop. Dafür muss vorher alles laufen. **Bitte bis Montagabend, 07.12., erledigen.** Rechnet mit 20 bis 30 Minuten; der Download ist einige hundert MB groß.

Eine Grafikkarte braucht ihr nicht. Das Netz ist klein, die Fotos haben nur 64 × 64 Pixel, ein Training dauert auf einem normalen Laptop weniger als eine Minute.

## Schritt 1 · Python

Wer schon Python 3.11, 3.12 oder 3.13 hat, überspringt diesen Schritt. Prüfen: Eingabeaufforderung (Windows) oder Terminal (Mac) öffnen und `python --version` eingeben (Windows auch `py --version`, Mac `python3 --version`).

- **Windows:** Python 3.12 von python.org/downloads herunterladen. Beim Installieren unten den Haken **Add python.exe to PATH** setzen.
- **Mac:** Python 3.12 von python.org/downloads, den Installer durchklicken.

## Schritt 2 · VS Code

VS Code von code.visualstudio.com installieren, falls noch nicht da. Dann links auf das Symbol mit den vier Kästchen (Erweiterungen) klicken und diese zwei Erweiterungen von Microsoft installieren: **Python** und **Jupyter**.

## Schritt 3 · PyTorch und die anderen Pakete

In VS Code oben im Menü **Terminal → Neues Terminal**. Dort eine Zeile eingeben:

- **Windows:**

      py -m pip install torch opencv-python matplotlib ipykernel

- **Mac:**

      python3 -m pip install torch opencv-python matplotlib ipykernel

- **Linux:** in einer virtuellen Umgebung (`python3 -m venv ki` und `source ki/bin/activate`), dann zuerst `pip install torch --index-url https://download.pytorch.org/whl/cpu`, danach `pip install opencv-python matplotlib ipykernel`. Ohne den Zusatz lädt pip unter Linux die viel größere Fassung für Grafikkarten.

Am Ende muss `Successfully installed …` dastehen. Rote Warnungen über eine neuere pip-Version könnt ihr übergehen.

## Schritt 4 · Material holen

Alles liegt im Klassen-Repository: github.com/sschaffenroth/2627_KI2_KISE

1. Legt einen eigenen Ordner an, zum Beispiel `Dokumente\KI\DS11`.
2. Im Repository den Ordner `11_2026-12-08_CNN_programmieren` öffnen, auf `02_Arbeitsblatt.ipynb` klicken und rechts oben über das Download-Symbol (**Download raw file**) in euren Ordner speichern. Dasselbe mit `40_Material_Tipps_CNN_programmieren.md`.
3. Im Ordner `09_2026-11-24_Fotos_als_Datensatz` die Datei `sys09_ersatzdatensatz.zip` herunterladen und **in euren Ordner entpacken**. Danach muss es so aussehen:

```
DS11\
    02_Arbeitsblatt.ipynb
    datensatz\
        training\
        test\
```

Wer das ganze Repository auf einmal will: grüner Knopf **Code → Download ZIP**.

## Schritt 5 · Prüfen

1. In VS Code **Datei → Ordner öffnen** und euren Ordner `DS11` wählen, dann `02_Arbeitsblatt.ipynb` anklicken.
2. Oben rechts im Notebook steht der **Kernel**, die Python-Umgebung, in der das Notebook läuft. Klickt darauf und wählt das Python aus Schritt 1 (zum Beispiel *Python 3.12*).
3. Die erste Codezelle ausführen (Umschalt + Enter). Sie muss die Versionen ausgeben und am Ende `Datensatz da: True` zeigen.
4. Die zweite Codezelle ausführen. Am Ende muss stehen: `torch.Size([80, 3, 64, 64]) torch.Size([20, 3, 64, 64]) ['fehlerhaft', 'in_ordnung']`

Weiter müsst ihr vor Dienstag nicht arbeiten.

## Wenn es klemmt

| Meldung | Was hilft |
|---|---|
| `pip` oder `python` wird nicht gefunden | Windows: `py -m pip …` statt `pip …`. Hilft das nicht, Python neu installieren und den Haken **Add python.exe to PATH** setzen. |
| `No module named 'torch'` im Notebook | Oben rechts ist der falsche Kernel gewählt. Den Kernel nehmen, in dem ihr in Schritt 3 installiert habt. |
| VS Code fragt nach `ipykernel` | auf **Installieren** klicken |
| `Datensatz da: False` | Der Ordner `datensatz` liegt nicht direkt neben dem Notebook. Oft ist beim Entpacken ein Ordner zu viel entstanden, etwa `sys09_ersatzdatensatz\datensatz`. Den inneren Ordner `datensatz` neben das Notebook schieben. |
| Die Installation von torch bricht ab | Python-Version prüfen: Mit sehr neuen oder sehr alten Versionen gibt es manchmal noch kein passendes torch. Python 3.12 funktioniert. |

**Notlösung, wenn gar nichts geht:** Google Colab (colab.research.google.com) braucht keine Installation; PyTorch und OpenCV sind dort schon da. Das Notebook über **Datei → Notebook hochladen** öffnen, links über das Ordnersymbol `sys09_ersatzdatensatz.zip` hochladen und in einer neuen Zelle `!unzip -q sys09_ersatzdatensatz.zip` ausführen.

**Meldet euch bis Montag im Teams-Chat der Klasse**, wenn ihr nicht weiterkommt, dann klären wir es vor der Stunde.
