"""
SIMPATH Training Tool — command-line trainer.

Usage:
  python train.py --data dataset.json --epochs 30 --out models/path_cnn
  python train.py --generate 1000 --grid 20 --epochs 20 --out models/path_cnn
  python train.py --data dataset.json --backend pytorch --epochs 30

Adapted from simpath/DL_augmented_a_star/ds-version/train_model.py
"""
import argparse, os, json, numpy as np
from pathlib import Path
from dataset import load_json, load_npz, generate_synthetic, to_xy, save_npz
from model import build_model

def main():
    p = argparse.ArgumentParser(description='SIMPATH path-planning model trainer')
    p.add_argument('--data',     help='Path to dataset (.json exported from engine, or .npz)')
    p.add_argument('--generate', type=int, default=0, help='Generate N synthetic samples')
    p.add_argument('--grid',     type=int, default=20, help='Grid size for synthetic data')
    p.add_argument('--density',  type=float, default=0.20, help='Obstacle density (0-1)')
    p.add_argument('--epochs',   type=int, default=20)
    p.add_argument('--batch',    type=int, default=32)
    p.add_argument('--val',      type=float, default=0.1, help='Validation split (0-1)')
    p.add_argument('--out',      default='models/path_cnn', help='Output path (no extension)')
    p.add_argument('--save-data', help='Save generated dataset to this .npz path')
    args = p.parse_args()

    # ── Load or generate data ────────────────────────────────────────────────
    if args.generate > 0:
        print(f"[train] Generating {args.generate} synthetic samples…")
        data = generate_synthetic(args.generate, args.grid, args.density)
        if args.save_data:
            save_npz(data, args.save_data)
    elif args.data:
        ext = Path(args.data).suffix.lower()
        print(f"[train] Loading {args.data}…")
        data = load_json(args.data) if ext == '.json' else load_npz(args.data)
    else:
        p.error("Provide --data or --generate")

    print(f"[train] Dataset: {data['count']} samples")
    if data['count'] < 10:
        print("[train] Warning: very small dataset — results may be poor")

    # ── Build X, y ───────────────────────────────────────────────────────────
    # Detect grid size from data
    g_size = args.grid
    if data['grids']:
        g_size = len(data['grids'][0])
    print(f"[train] Grid size: {g_size}×{g_size}")

    X, y = to_xy(data, g_size)
    print(f"[train] X shape: {X.shape}, y shape: {y.shape}")

    # ── Build model ──────────────────────────────────────────────────────────
    model, backend = build_model(g_size)
    print(f"[train] Backend: {backend}")

    # ── Train ────────────────────────────────────────────────────────────────
    print(f"[train] Training for {args.epochs} epochs…")

    loss_history, val_loss_history = [], []

    if backend == 'tensorflow':
        import tensorflow as tf
        callbacks = [
            tf.keras.callbacks.ModelCheckpoint(
                args.out + '.keras', save_best_only=True, monitor='val_loss', verbose=0),
            tf.keras.callbacks.EarlyStopping(
                patience=5, monitor='val_loss', restore_best_weights=True, verbose=1),
        ]
        hist = model.fit(X, y,
            epochs=args.epochs, batch_size=args.batch,
            validation_split=args.val, callbacks=callbacks, verbose=1)
        loss_history     = hist.history['loss']
        val_loss_history = hist.history.get('val_loss', [])
        model.save(args.out + '.keras')
        print(f"[train] Model saved: {args.out}.keras")

    else:  # pytorch
        def _log(ep, h):
            loss_history.clear(); loss_history.extend(h['loss'])
            val_loss_history.clear(); val_loss_history.extend(h['val_loss'])
            print(f"  Epoch {ep+1}/{args.epochs} — "
                  f"loss {h['loss'][-1]:.4f}  val_loss {h['val_loss'][-1]:.4f}")

        model.fit(X, y, epochs=args.epochs, batch_size=args.batch,
                  validation_split=args.val, callbacks=[_log])
        model.save(args.out)
        print(f"[train] Model saved: {args.out}.pt")

    # ── Save training log ────────────────────────────────────────────────────
    log_path = args.out + '_log.npz'
    np.savez(log_path,
             loss=np.array(loss_history),
             val_loss=np.array(val_loss_history))
    print(f"[train] Training log: {log_path}")
    print(f"[train] Final loss: {loss_history[-1]:.4f}"
          + (f"  val: {val_loss_history[-1]:.4f}" if val_loss_history else ""))


if __name__ == '__main__':
    main()
