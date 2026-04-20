"""
CNN model for SIMPATH path planning prediction.

Architecture: fully-convolutional (no fixed grid size dependency).
Input:  (H, W, 3) — obstacle map + start channel + goal channel
Output: (H, W, 1) — path probability mask

Adapted from simpath/DL_augmented_a_star/ds-version/train_model.py
"""

def build_model(grid_size: int = 20):
    try:
        import tensorflow as tf
        from tensorflow import keras
        BACKEND = 'tensorflow'
    except ImportError:
        try:
            import torch
            import torch.nn as nn
            BACKEND = 'pytorch'
        except ImportError:
            raise ImportError(
                "Neither TensorFlow nor PyTorch is installed.\n"
                "Install one: pip install tensorflow  or  pip install torch"
            )

    if BACKEND == 'tensorflow':
        return _build_keras(grid_size)
    else:
        return _build_pytorch(grid_size)


def _build_keras(grid_size: int):
    from tensorflow import keras
    inp = keras.Input(shape=(grid_size, grid_size, 3), name='grid_input')
    x = keras.layers.Conv2D(32, 3, activation='relu', padding='same')(inp)
    x = keras.layers.Conv2D(64, 3, activation='relu', padding='same')(x)
    x = keras.layers.Conv2D(128, 3, activation='relu', padding='same')(x)
    x = keras.layers.Conv2D(64, 3, activation='relu', padding='same')(x)
    out = keras.layers.Conv2D(1, 1, activation='sigmoid', padding='same', name='path_mask')(x)
    model = keras.Model(inputs=inp, outputs=out)
    model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])
    return model, 'tensorflow'


class _TorchModel:
    """Thin wrapper so training code can call .fit() on PyTorch too."""
    def __init__(self, net):
        self.net = net

    def fit(self, X, y, epochs=20, batch_size=32, validation_split=0.1, callbacks=None):
        import torch, torch.nn as nn
        from torch.utils.data import TensorDataset, DataLoader
        import numpy as np

        X_t = torch.tensor(X.transpose(0,3,1,2), dtype=torch.float32)
        y_t = torch.tensor(y.transpose(0,3,1,2), dtype=torch.float32)
        split = int(len(X_t) * (1 - validation_split))
        train_ds = TensorDataset(X_t[:split], y_t[:split])
        val_ds   = TensorDataset(X_t[split:], y_t[split:])
        train_dl = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
        val_dl   = DataLoader(val_ds,   batch_size=batch_size)

        opt = torch.optim.Adam(self.net.parameters())
        loss_fn = nn.BCELoss()
        history = {'loss': [], 'val_loss': []}

        for ep in range(epochs):
            self.net.train()
            tot = 0.0
            for xb, yb in train_dl:
                pred = self.net(xb); loss = loss_fn(pred, yb)
                opt.zero_grad(); loss.backward(); opt.step()
                tot += loss.item()
            self.net.eval()
            with torch.no_grad():
                vl = sum(loss_fn(self.net(xb), yb).item() for xb, yb in val_dl)
            history['loss'].append(tot / len(train_dl))
            history['val_loss'].append(vl / max(len(val_dl), 1))
            if callbacks:
                for cb in callbacks:
                    cb(ep, history)

        class _H:
            pass
        h = _H(); h.history = history
        return h

    def save(self, path: str):
        import torch
        torch.save(self.net.state_dict(), path + '.pt')

    def predict(self, X):
        import torch, numpy as np
        self.net.eval()
        with torch.no_grad():
            t = torch.tensor(X.transpose(0,3,1,2), dtype=torch.float32)
            return self.net(t).numpy().transpose(0,2,3,1)


def _build_pytorch(grid_size: int):
    import torch.nn as nn

    class PathCNN(nn.Module):
        def __init__(self):
            super().__init__()
            self.net = nn.Sequential(
                nn.Conv2d(3,  32, 3, padding=1), nn.ReLU(),
                nn.Conv2d(32, 64, 3, padding=1), nn.ReLU(),
                nn.Conv2d(64,128, 3, padding=1), nn.ReLU(),
                nn.Conv2d(128,64, 3, padding=1), nn.ReLU(),
                nn.Conv2d(64,  1, 1),             nn.Sigmoid(),
            )
        def forward(self, x): return self.net(x)

    return _TorchModel(PathCNN()), 'pytorch'
