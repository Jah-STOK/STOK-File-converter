"""STOK File Converter - local desktop UI (Windows/macOS)."""
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from converter import INPUT_EXT, TARGETS, convert

BG = '#F4F6F9'
NAVY = '#162A42'

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('STOK File Converter')
        self.geometry('860x660')
        self.minsize(700, 530)
        self.configure(bg=BG)
        self.files = []
        self.messages = queue.Queue()
        self.running = False
        self.target = tk.StringVar(value='JPG')
        self.destination = tk.StringVar(value=str(Path.home() / 'Documents' / 'STOK Converted'))
        self.quality = tk.IntVar(value=92)
        self.dpi = tk.IntVar(value=150)
        self._build()
        self.after(100, self._poll)

    def _build(self):
        head = tk.Frame(self, bg=NAVY, padx=24, pady=18)
        head.pack(fill='x')
        tk.Label(head, text='STOK  |  FILE CONVERTER', bg=NAVY, fg='white', font=('Arial', 20, 'bold')).pack(anchor='w')
        tk.Label(head, text='Offline konvertering  •  Originalfiler bevares  •  Windows + Mac', bg=NAVY, fg='#C8D6E5').pack(anchor='w', pady=(5,0))
        main = tk.Frame(self, bg=BG, padx=24, pady=18)
        main.pack(fill='both', expand=True)
        row = tk.Frame(main, bg=BG)
        row.pack(fill='x')
        ttk.Button(row, text='+ Tilføj filer', command=self.add_files).pack(side='left')
        ttk.Button(row, text='Tilføj mappe', command=self.add_folder).pack(side='left', padx=8)
        ttk.Button(row, text='Fjern valgte', command=self.remove_selected).pack(side='left')
        ttk.Button(row, text='Ryd liste', command=self.clear).pack(side='left', padx=8)
        self.count_label = tk.Label(row, text='0 filer', bg=BG, fg=NAVY)
        self.count_label.pack(side='right')
        area = tk.Frame(main)
        area.pack(fill='both', expand=True, pady=(12,14))
        self.listbox = tk.Listbox(area, selectmode='extended', font=('Arial', 10), borderwidth=0, highlightthickness=1, highlightbackground='#CBD5E1')
        self.listbox.pack(side='left', fill='both', expand=True)
        sb = ttk.Scrollbar(area, command=self.listbox.yview)
        sb.pack(side='right', fill='y')
        self.listbox.configure(yscrollcommand=sb.set)
        settings = tk.Frame(main, bg=BG)
        settings.pack(fill='x')
        tk.Label(settings, text='Konvertér til:', bg=BG).grid(row=0, column=0, sticky='w')
        ttk.Combobox(settings, textvariable=self.target, values=TARGETS, state='readonly', width=12).grid(row=0, column=1, padx=8, sticky='w')
        tk.Label(settings, text='JPG/WebP kvalitet:', bg=BG).grid(row=0, column=2, padx=(20, 5))
        ttk.Spinbox(settings, from_=1, to=100, textvariable=self.quality, width=5).grid(row=0, column=3)
        tk.Label(settings, text='PDF/SVG DPI:', bg=BG).grid(row=0, column=4, padx=(20,5))
        ttk.Combobox(settings, textvariable=self.dpi, values=(72, 150, 200, 300), state='readonly', width=5).grid(row=0, column=5)
        tk.Label(main, text='Gem nye filer i:', bg=BG).pack(anchor='w', pady=(14,4))
        folder = tk.Frame(main, bg=BG)
        folder.pack(fill='x')
        ttk.Entry(folder, textvariable=self.destination).pack(side='left', fill='x', expand=True)
        ttk.Button(folder, text='Vælg mappe', command=self.choose_folder).pack(side='left', padx=(8,0))
        self.progress = ttk.Progressbar(main, mode='determinate')
        self.progress.pack(fill='x', pady=(16,8))
        bottom = tk.Frame(main, bg=BG)
        bottom.pack(fill='x')
        self.status = tk.Label(bottom, text='Klar til konvertering', bg=BG, fg=NAVY, anchor='w')
        self.status.pack(side='left', fill='x', expand=True)
        self.go = ttk.Button(bottom, text='Konvertér filer', command=self.start)
        self.go.pack(side='right')
        self.log = tk.Text(main, height=5, font=('Arial', 9), state='disabled', bg='#FFFFFF')
        self.log.pack(fill='x', pady=(12,0))

    def _append(self, text):
        self.log.configure(state='normal')
        self.log.insert('end', text + '\n')
        self.log.see('end')
        self.log.configure(state='disabled')

    def _add(self, paths):
        seen = set(self.files)
        for item in paths:
            p = Path(item).resolve()
            if p.is_file() and p.suffix.lower() in INPUT_EXT and p not in seen:
                self.files.append(p)
                self.listbox.insert('end', str(p))
                seen.add(p)
        self.count_label.configure(text=f'{len(self.files)} filer')

    def add_files(self):
        self._add(filedialog.askopenfilenames(title='Vælg filer'))

    def add_folder(self):
        folder = filedialog.askdirectory(title='Vælg mappe')
        if folder:
            self._add(p for p in Path(folder).iterdir() if p.is_file())

    def remove_selected(self):
        selected = set(self.listbox.curselection())
        self.files = [p for i,p in enumerate(self.files) if i not in selected]
        self.listbox.delete(0, 'end')
        for p in self.files:
            self.listbox.insert('end', str(p))
        self.count_label.configure(text=f'{len(self.files)} filer')

    def clear(self):
        self.files.clear()
        self.listbox.delete(0, 'end')
        self.count_label.configure(text='0 filer')

    def choose_folder(self):
        path = filedialog.askdirectory(title='Vælg outputmappe')
        if path:
            self.destination.set(path)

    def start(self):
        if self.running or not self.files:
            messagebox.showinfo('STOK', 'Tilføj mindst én fil.') if not self.files else None
            return
        try:
            quality = int(self.quality.get())
            dpi = int(self.dpi.get())
            if not 1 <= quality <= 100 or not 72 <= dpi <= 600:
                raise ValueError()
            dest = Path(self.destination.get()).expanduser()
            dest.mkdir(parents=True, exist_ok=True)
        except (ValueError, OSError):
            messagebox.showerror('Indstillinger', 'Kontrollér outputmappe, kvalitet (1-100) og DPI (72-600).')
            return
        self.running = True
        self.go.configure(state='disabled')
        self.progress.configure(maximum=len(self.files), value=0)
        files = self.files.copy()
        target = self.target.get()
        threading.Thread(target=self._worker, args=(files, target, dest, quality, dpi), daemon=True).start()

    def _worker(self, files, target, dest, quality, dpi):
        ok = 0
        for index, src in enumerate(files, 1):
            try:
                outputs = convert(src, target, dest, quality, dpi)
                ok += 1
                self.messages.put(('log', f'✓ {src.name} → {len(outputs)} fil(er)'))
            except Exception as e:
                self.messages.put(('log', f'✗ {src.name}: {e}'))
            self.messages.put(('progress', index, len(files)))
        self.messages.put(('done', ok, len(files)))

    def _poll(self):
        try:
            while True:
                msg = self.messages.get_nowait()
                if msg[0] == 'log':
                    self._append(msg[1])
                elif msg[0] == 'progress':
                    self.progress.configure(value=msg[1])
                    self.status.configure(text=f'Behandler {msg[1]} af {msg[2]}...')
                elif msg[0] == 'done':
                    self.running = False
                    self.go.configure(state='normal')
                    self.status.configure(text=f'Færdig: {msg[1]} af {msg[2]} filer konverteret')
        except queue.Empty:
            pass
        self.after(100, self._poll)

if __name__ == '__main__':
    App().mainloop()
