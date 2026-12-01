# DS 10 · Hausaufgabe

**Ein Netz für Fotos: das CNN · bis Dienstag, 08.12.2026**

Zeitbedarf: etwa 25 Minuten, ohne Rechner. Zwei Fragen stammen aus dem Buch, S. 160.

**H1** (Buch, Frage 1) Warum erkennt das flache Netz aus Kapitel 3 ein Bild nicht mehr, wenn es um ein paar Pixel verschoben ist? Und warum hilft ein CNN dabei?

**H2** Ein Foto hat die Form (3, 64, 64). Welche Form hat es nach `nn.Conv2d(3, 16, kernel_size=3)`, und welche danach nach `nn.MaxPool2d(2)`? Was ändert sich mit `padding=1`?

**H3** Wie viele Gewichte hat `nn.Conv2d(3, 16, kernel_size=3)`? Wie viele hätte eine vollverbundene Schicht, die dieselbe Eingabe auf dieselbe Ausgabegröße abbildet? Rechenweg wie im Buch auf S. 134.

**H4** (Buch, Fragen 2 und 6) Wie wird eine Faltung gerechnet? Wozu ist das Pooling gut?

**H5** Schreibt die Trefferquoten eurer Gruppe auf: flaches Netz im Ordner test (DS 09), CNN im Training und in der Validierung (DS 10). Was fällt euch auf, und woran könnte es liegen?
