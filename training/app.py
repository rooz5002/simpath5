"""
SIMPATH Training Tool — GUI application.
Significantly enhanced from simpath/DL_augmented_a_star/gui_manager.py.

Run: python app.py
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading, os, json
import numpy as np
from pathlib import Path

class TrainingApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('SIMPATH Training Tool')
        self.geometry('720x580')
        self.configure(bg='#1a1a2e')
        self.resizable(True, True)

        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('.', background='#1a1a2e', foreground='#e0e0f0',
                        fieldbackground='#0d0d1a', troughcolor='#2a2a4a')
        style.configure('TNotebook.Tab', background='#2a2a4a', foreground='#e0e0f0')
        style.map('TNotebook.Tab', background=[('selected','#2196f3')])
        style.configure('TButton', background='#2a2a4a', foreground='#e0e0f0')
        style.configure('TLabel', background='#1a1a2e', foreground='#e0e0f0')
        style.configure('TFrame', background='#1a1a2e')
        style.configure('TLabelframe', background='#1a1a2e', foreground='#888aaa')
        style.configure('TLabelframe.Label', background='#1a1a2e', foreground='#888aaa')

        nb = ttk.Notebook(self)
        nb.pack(fill='both', expand=True, padx=8, pady=8)

        self.data_tab   = DataTab(nb);    nb.add(self.data_tab,   text='  Dataset  ')
        self.train_tab  = TrainTab(nb);   nb.add(self.train_tab,  text='  Training  ')
        self.result_tab = ResultTab(nb);  nb.add(self.result_tab, text='  Results  ')

        self.status = tk.StringVar(value='Ready')
        tk.Label(self, textvariable=self.status, bg='#0d0d1a', fg='#888aaa',
                 font=('monospace', 9), anchor='w').pack(fill='x', padx=8, pady=2)


class DataTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.dataset = None
        self._build()

    def _build(self):
        # Load from engine export
        lf1 = ttk.LabelFrame(self, text='Load from SIMPATH Engine Export')
        lf1.pack(fill='x', padx=8, pady=8)
        ttk.Button(lf1, text='Browse JSON / NPZ…', command=self._load_file).pack(
            side='left', padx=6, pady=6)
        self.load_info = ttk.Label(lf1, text='No file loaded')
        self.load_info.pack(side='left', padx=6)

        # Generate synthetic
        lf2 = ttk.LabelFrame(self, text='Generate Synthetic Dataset')
        lf2.pack(fill='x', padx=8, pady=4)
        row = ttk.Frame(lf2); row.pack(fill='x', padx=6, pady=6)
        def lbl(t): ttk.Label(row, text=t).pack(side='left', padx=4)
        lbl('Samples'); self.n_samples = tk.IntVar(value=500)
        ttk.Spinbox(row, from_=50, to=5000, increment=50,
                    textvariable=self.n_samples, width=6).pack(side='left')
        lbl('Grid'); self.grid_sz = tk.IntVar(value=20)
        ttk.Spinbox(row, from_=10, to=50, textvariable=self.grid_sz, width=5).pack(side='left')
        lbl('Density %'); self.density = tk.IntVar(value=20)
        ttk.Spinbox(row, from_=5, to=60, textvariable=self.density, width=5).pack(side='left')
        ttk.Button(row, text='Generate', command=self._generate).pack(side='left', padx=8)

        # Save
        lf3 = ttk.LabelFrame(self, text='Save Dataset')
        lf3.pack(fill='x', padx=8, pady=4)
        ttk.Button(lf3, text='Save as NPZ…', command=self._save).pack(
            side='left', padx=6, pady=6)
        self.save_info = ttk.Label(lf3, text='')
        self.save_info.pack(side='left', padx=6)

        # Info
        self.info = tk.Text(self, height=6, bg='#0d0d1a', fg='#888aaa',
                            font=('monospace',9), state='disabled')
        self.info.pack(fill='both', expand=True, padx=8, pady=4)

    def _log(self, msg):
        self.info.config(state='normal')
        self.info.insert('end', msg + '\n')
        self.info.see('end')
        self.info.config(state='disabled')

    def _load_file(self):
        from dataset import load_json, load_npz
        path = filedialog.askopenfilename(
            filetypes=[('Dataset files', '*.json *.npz'), ('All', '*.*')])
        if not path: return
        try:
            ext = Path(path).suffix.lower()
            self.dataset = load_json(path) if ext == '.json' else load_npz(path)
            self.load_info.config(text=f"{self.dataset['count']} samples from {Path(path).name}")
            self._log(f"Loaded {self.dataset['count']} samples from {path}")
        except Exception as e:
            messagebox.showerror('Load Error', str(e))

    def _generate(self):
        from dataset import generate_synthetic
        def _run():
            self._log(f"Generating {self.n_samples.get()} samples…")
            self.dataset = generate_synthetic(
                self.n_samples.get(), self.grid_sz.get(), self.density.get()/100)
            self._log(f"Done: {self.dataset['count']} samples")
            self.load_info.config(text=f"{self.dataset['count']} synthetic samples")
        threading.Thread(target=_run, daemon=True).start()

    def _save(self):
        from dataset import save_npz
        if not self.dataset:
            messagebox.showwarning('No data', 'Load or generate a dataset first.')
            return
        path = filedialog.asksaveasfilename(defaultextension='.npz',
            filetypes=[('NumPy archive', '*.npz')])
        if not path: return
        save_npz(self.dataset, path)
        self.save_info.config(text=f"Saved to {Path(path).name}")
        self._log(f"Saved to {path}")


class TrainTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.training = False
        self._build()

    def _build(self):
        cfg = ttk.LabelFrame(self, text='Training Configuration')
        cfg.pack(fill='x', padx=8, pady=8)
        g = ttk.Frame(cfg); g.pack(fill='x', padx=6, pady=6)

        def row(label, var, lo, hi, step=1, w=7, r=0):
            ttk.Label(g, text=label).grid(row=r, column=0, sticky='w', padx=4, pady=2)
            ttk.Spinbox(g, from_=lo, to=hi, increment=step,
                        textvariable=var, width=w).grid(row=r, column=1, sticky='w', padx=4)

        self.epochs   = tk.IntVar(value=20)
        self.batch    = tk.IntVar(value=32)
        self.val_pct  = tk.IntVar(value=10)
        row('Epochs',          self.epochs,  1, 200, r=0)
        row('Batch size',      self.batch,   8, 256, 8, r=1)
        row('Validation %',    self.val_pct, 5,  30, r=2)

        r3 = ttk.Frame(cfg); r3.pack(fill='x', padx=6, pady=4)
        ttk.Label(r3, text='Output path').pack(side='left', padx=4)
        self.out_path = tk.StringVar(value='../models/path_cnn')
        ttk.Entry(r3, textvariable=self.out_path, width=30).pack(side='left', padx=4)
        ttk.Button(r3, text='…', width=3,
                   command=lambda: self.out_path.set(
                       filedialog.asksaveasfilename(title='Output model path')
                   )).pack(side='left')

        btn_row = ttk.Frame(self); btn_row.pack(fill='x', padx=8, pady=4)
        self.start_btn = ttk.Button(btn_row, text='▶ Start Training', command=self._start)
        self.start_btn.pack(side='left', padx=4)
        self.stop_btn = ttk.Button(btn_row, text='■ Stop', command=self._stop, state='disabled')
        self.stop_btn.pack(side='left', padx=4)

        self.progress = ttk.Progressbar(self, maximum=100)
        self.progress.pack(fill='x', padx=8, pady=4)

        self.log = tk.Text(self, height=10, bg='#0d0d1a', fg='#00c853',
                           font=('monospace', 9), state='disabled')
        self.log.pack(fill='both', expand=True, padx=8, pady=4)

    def _log(self, msg):
        self.log.config(state='normal')
        self.log.insert('end', msg + '\n')
        self.log.see('end')
        self.log.config(state='disabled')

    def _start(self):
        # Get dataset from DataTab
        data_tab = self.master.master.data_tab  # notebook → TrainingApp
        if not hasattr(data_tab, 'dataset') or not data_tab.dataset:
            messagebox.showwarning('No data', 'Load or generate a dataset in the Dataset tab.')
            return
        self.training = True
        self.start_btn.config(state='disabled')
        self.stop_btn.config(state='normal')
        threading.Thread(target=self._run, args=(data_tab.dataset,), daemon=True).start()

    def _stop(self):
        self.training = False
        self._log('[Stopped by user]')

    def _run(self, data):
        from dataset import to_xy
        from model import build_model
        import numpy as np

        g_size = len(data['grids'][0]) if data['grids'] else 20
        self._log(f"Grid: {g_size}×{g_size}, samples: {data['count']}")

        try:
            X, y = to_xy(data, g_size)
            model, backend = build_model(g_size)
            self._log(f"Backend: {backend}")
            epochs = self.epochs.get()
            self.progress['maximum'] = epochs

            if backend == 'tensorflow':
                import tensorflow as tf
                class _CB(tf.keras.callbacks.Callback):
                    def __init__(self_, tab): self_.tab = tab; self_.ep = 0
                    def on_epoch_end(self_, ep, logs=None):
                        self_.ep = ep + 1
                        self.progress['value'] = self_.ep
                        self._log(f"  Epoch {self_.ep}/{epochs} — "
                                  f"loss {logs.get('loss',0):.4f}  "
                                  f"val_loss {logs.get('val_loss',0):.4f}")
                        if not self.training: self_.model.stop_training = True

                out = self.out_path.get()
                os.makedirs(Path(out).parent, exist_ok=True)
                model.fit(X, y,
                    epochs=epochs, batch_size=self.batch.get(),
                    validation_split=self.val_pct.get()/100,
                    callbacks=[_CB(self),
                        tf.keras.callbacks.ModelCheckpoint(out+'.keras', save_best_only=True)],
                    verbose=0)
                model.save(out + '.keras')
                self._log(f"Saved: {out}.keras")

            else:  # pytorch
                def _log_cb(ep, h):
                    self.progress['value'] = ep + 1
                    self._log(f"  Epoch {ep+1}/{epochs} — "
                              f"loss {h['loss'][-1]:.4f}  val {h['val_loss'][-1]:.4f}")
                model.fit(X, y, epochs=epochs, batch_size=self.batch.get(),
                          validation_split=self.val_pct.get()/100, callbacks=[_log_cb])
                out = self.out_path.get()
                os.makedirs(Path(out).parent, exist_ok=True)
                model.save(out)
                self._log(f"Saved: {out}.pt")

            self._log('Training complete.')

        except Exception as e:
            self._log(f'Error: {e}')
        finally:
            self.training = False
            self.start_btn.config(state='normal')
            self.stop_btn.config(state='disabled')


class ResultTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self._build()

    def _build(self):
        r = ttk.Frame(self); r.pack(fill='x', padx=8, pady=8)
        ttk.Button(r, text='Load training log (.npz)…',
                   command=self._load_log).pack(side='left', padx=4)
        self.info = ttk.Label(r, text='')
        self.info.pack(side='left', padx=8)

        try:
            import matplotlib
            matplotlib.use('TkAgg')
            import matplotlib.pyplot as plt
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            self.fig, self.ax = plt.subplots(figsize=(6, 3), facecolor='#1a1a2e')
            self.ax.set_facecolor('#0d0d1a')
            self.ax.tick_params(colors='#888aaa')
            for sp in self.ax.spines.values(): sp.set_color('#2a2a4a')
            self.canvas_plot = FigureCanvasTkAgg(self.fig, master=self)
            self.canvas_plot.get_tk_widget().pack(fill='both', expand=True, padx=8, pady=4)
        except Exception:
            ttk.Label(self, text='Install matplotlib for loss plots.').pack(pady=20)
            self.canvas_plot = None

    def _load_log(self):
        path = filedialog.askopenfilename(filetypes=[('NumPy archive', '*.npz')])
        if not path: return
        try:
            d = np.load(path)
            loss = d['loss']; val = d.get('val_loss', np.array([]))
            self.info.config(text=f"{len(loss)} epochs — final loss {loss[-1]:.4f}")
            if self.canvas_plot:
                self.ax.clear()
                self.ax.set_facecolor('#0d0d1a')
                self.ax.plot(loss, color='#2196f3', label='train loss')
                if len(val): self.ax.plot(val, color='#ff9800', label='val loss')
                self.ax.legend(facecolor='#1a1a2e', labelcolor='#e0e0f0')
                self.ax.set_xlabel('Epoch', color='#888aaa')
                self.ax.set_ylabel('Loss', color='#888aaa')
                self.canvas_plot.draw()
        except Exception as e:
            messagebox.showerror('Error', str(e))


if __name__ == '__main__':
    app = TrainingApp()
    app.mainloop()
