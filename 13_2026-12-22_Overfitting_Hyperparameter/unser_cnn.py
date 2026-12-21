# Teil 1: Daten einlesen (DS 09)
import os, zipfile
os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'   # Windows: OpenMP doppelt geladen
import numpy as np
import cv2
import torch
import torch.nn as nn
import matplotlib.pyplot as plt
from torch.utils.data import Dataset, DataLoader
from torch.optim import Adam
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def bild_laden(pfad, groesse=64):
    bild = cv2.cvtColor(cv2.imread(pfad), cv2.COLOR_BGR2RGB)
    bild = cv2.resize(bild, (groesse, groesse))
    return torch.tensor(bild).permute(2, 0, 1)
def fotos_laden(ordner):
    klassen = sorted(os.listdir(ordner))
    bilder, ziele = [], []
    for nummer, klasse in enumerate(klassen):
        for datei in sorted(os.listdir(os.path.join(ordner, klasse))):
            if datei.lower().endswith(('.jpg', '.jpeg', '.png')):
                bilder.append(bild_laden(os.path.join(ordner, klasse, datei)))
                ziele.append(nummer)
    return torch.stack(bilder), torch.tensor(ziele), klassen
if not os.path.isdir('datensatz'):
    zipfile.ZipFile('sys09_ersatzdatensatz.zip').extractall()
tr_images, tr_targets, klassen = fotos_laden('datensatz/training')
val_images, val_targets, val_klassen = fotos_laden('datensatz/test')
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
    trn_dl = DataLoader(train, batch_size=8, shuffle=True)   # HYPERPARAMETER Batch Size: Fotos je Lernschritt
    val = FotoDataset(val_images, val_targets)
    val_dl = DataLoader(val, batch_size=8, shuffle=False)
    return trn_dl, val_dl


# Teil 2: das Netz, der Lernschritt, das Messen (DS 10, DS 11)
def conv_layer(ni, no, kernel_size, stride=1):
    return nn.Sequential(
        nn.Conv2d(ni, no, kernel_size, stride),
        nn.ReLU(),
        nn.BatchNorm2d(no),
        nn.MaxPool2d(2)
    )

def get_model():
    model = nn.Sequential(
        conv_layer(3, 64, 3),           # HYPERPARAMETER Netzaufbau: (Channels rein, Filter, Filtergröße)
        conv_layer(64, 128, 3),         # je Zeile ein Block; Bild danach: (Größe - Filtergröße + 1) // 2
        conv_layer(128, 256, 3),        # 64 -> 31 -> 14 -> 6 -> 2
        conv_layer(256, 256, 3),        # weniger Blöcke: Zeile löschen und nn.Linear anpassen
        nn.Flatten(),
        nn.Linear(256 * 2 * 2, len(klassen))   # Filter des letzten Blocks * Größe * Größe
    )
    loss_fn = nn.CrossEntropyLoss()
    optimizer = Adam(model.parameters(), lr=1e-3)   # HYPERPARAMETER Learning Rate und Optimizer
    return model, loss_fn, optimizer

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

@torch.no_grad()
def val_loss(x, y, model, loss_fn):
    model.eval()
    prediction = model(x)
    batch_loss = loss_fn(prediction, y)
    return batch_loss.item()


# Teil 3: trainieren und auswerten (DS 11)
torch.manual_seed(0)   # Gruppe C: 1 statt 0 = anderer Zufall
trn_dl, val_dl = get_data()
model, loss_fn, optimizer = get_model()
losses, val_losses, accuracies, val_accuracies = [], [], [], []

for epoch in range(20):   # HYPERPARAMETER Epochen
    epoch_losses = []
    for x, y in trn_dl:
        epoch_losses.append(train_batch(x, y, model, optimizer, loss_fn))

    epoch_accuracies = []
    for x, y in trn_dl:
        epoch_accuracies.extend(accuracy(x, y, model))

    val_epoch_accuracies, val_epoch_losses = [], []
    for x, y in val_dl:
        val_epoch_accuracies.extend(accuracy(x, y, model))
        val_epoch_losses.append(val_loss(x, y, model, loss_fn))

    losses.append(np.mean(epoch_losses))
    val_losses.append(np.mean(val_epoch_losses))
    accuracies.append(np.mean(epoch_accuracies))
    val_accuracies.append(np.mean(val_epoch_accuracies))

    print(epoch + 1, round(losses[-1], 3), round(val_losses[-1], 3),
          round(accuracies[-1], 2), round(val_accuracies[-1], 2))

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

# Zusammenfassung für die Ergebnistabelle (DS 13)
beste = int(np.argmin(val_losses))
luecke = accuracies[-1] - val_accuracies[-1]
print('Letzte Epoche: Training', round(accuracies[-1], 2),
      ' Validierung', round(val_accuracies[-1], 2), ' Lücke', round(luecke, 2))
print('Kleinster Validierungs-Verlust in Epoche', beste + 1,
      '(', round(val_losses[beste], 3), ')')
plt.show()
