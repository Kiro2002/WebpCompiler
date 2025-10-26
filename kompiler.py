"""
Prosty GUI (Tkinter) do konwersji plików .webp na PNG i JPG.
Zależności:
  pip install pillow
Uruchomienie:
  python webp_to_png_jpg.py
"""
import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image


class ConverterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("WEBP → PNG / JPG konwerter")
        self.geometry("560x360")
        self.resizable(False, False)

        self.selected_files = []
        self.output_dir = os.getcwd()

        self._build_ui()

    def _build_ui(self):
        pad = 10
        frm = ttk.Frame(self, padding=pad)
        frm.pack(fill=tk.BOTH, expand=True)

        # File selection
        file_row = ttk.Frame(frm)
        file_row.pack(fill=tk.X, pady=(0, 8))

        self.files_label = ttk.Label(file_row, text="Pliki: (brak)")
        self.files_label.pack(side=tk.LEFT, padx=(0, 8))

        btn_select = ttk.Button(file_row, text="Wybierz pliki", command=self.select_files)
        btn_select.pack(side=tk.RIGHT)

        # Output dir
        out_row = ttk.Frame(frm)
        out_row.pack(fill=tk.X, pady=(0, 8))

        self.out_label = ttk.Label(out_row, text=f"Folder wyjściowy: {self.output_dir}")
        self.out_label.pack(side=tk.LEFT, padx=(0, 8))

        btn_out = ttk.Button(out_row, text="Wybierz folder", command=self.select_output)
        btn_out.pack(side=tk.RIGHT)

        # Format options
        opt_row = ttk.LabelFrame(frm, text="Formaty wyjściowe")
        opt_row.pack(fill=tk.X, pady=(0, 8))

        self.save_png = tk.BooleanVar(value=True)
        self.save_jpg = tk.BooleanVar(value=True)

        chk_png = ttk.Checkbutton(opt_row, text="PNG", variable=self.save_png)
        chk_png.pack(side=tk.LEFT, padx=8, pady=6)
        chk_jpg = ttk.Checkbutton(opt_row, text="JPG (JPEG)", variable=self.save_jpg)
        chk_jpg.pack(side=tk.LEFT, padx=8, pady=6)

        # JPG quality
        qual_row = ttk.Frame(opt_row)
        qual_row.pack(fill=tk.X, padx=8, pady=(0,6))
        ttk.Label(qual_row, text="JPG jakość:").pack(side=tk.LEFT)
        self.quality = tk.IntVar(value=85)
        qual_scale = ttk.Scale(qual_row, from_=10, to=100, variable=self.quality, orient=tk.HORIZONTAL)
        qual_scale.pack(fill=tk.X, expand=True, side=tk.LEFT, padx=8)
        self.quality_label = ttk.Label(qual_row, textvariable=self.quality, width=3)
        self.quality_label.pack(side=tk.RIGHT)

        # Progress and convert
        prog_row = ttk.Frame(frm)
        prog_row.pack(fill=tk.X, pady=(8, 0))

        self.progress = ttk.Progressbar(prog_row, orient=tk.HORIZONTAL, mode='determinate')
        self.progress.pack(fill=tk.X, expand=True, side=tk.LEFT, padx=(0,8))

        btn_convert = ttk.Button(prog_row, text="Konwertuj", command=self.start_conversion)
        btn_convert.pack(side=tk.RIGHT)

        # Log box
        log_frame = ttk.LabelFrame(frm, text="Log")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(8,0))
        self.log = tk.Text(log_frame, height=6, wrap='word', state='disabled')
        self.log.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

    def select_files(self):
        files = filedialog.askopenfilenames(title='Wybierz pliki .webp', filetypes=[('WEBP files', '*.webp'), ('Wszystkie pliki','*.*')])
        if files:
            self.selected_files = list(files)
            display = f"{len(self.selected_files)} plik(ów)"
            self.files_label.config(text=f"Pliki: {display}")
            self._log(f"Wybrano {display}")

    def select_output(self):
        d = filedialog.askdirectory(title='Wybierz folder wyjściowy')
        if d:
            self.output_dir = d
            self.out_label.config(text=f"Folder wyjściowy: {self.output_dir}")
            self._log(f"Folder wyjściowy ustawiony: {self.output_dir}")

    def start_conversion(self):
        if not self.selected_files:
            messagebox.showwarning("Brak plików", "Najpierw wybierz pliki .webp do konwersji.")
            return
        if not (self.save_png.get() or self.save_jpg.get()):
            messagebox.showwarning("Brak formatu", "Zaznacz co najmniej jeden format wyjściowy (PNG lub JPG).")
            return

        # Run in a thread so UI stays responsive
        thread = threading.Thread(target=self._convert_all, daemon=True)
        thread.start()

    def _convert_all(self):
        total = len(self.selected_files)
        self.progress['maximum'] = total
        self.progress['value'] = 0

        for i, path in enumerate(self.selected_files, start=1):
            basename = os.path.basename(path)
            name, _ = os.path.splitext(basename)
            try:
                img = Image.open(path)
                # Convert to RGBA or RGB as needed
                mode = img.mode
                if mode in ('RGBA', 'LA') or (mode == 'P' and 'transparency' in img.info):
                    img = img.convert('RGBA')
                else:
                    img = img.convert('RGB')

                if self.save_png.get():
                    out_png = os.path.join(self.output_dir, f"{name}.png")
                    img.save(out_png, format='PNG')
                    self._log(f"Zapisano: {out_png}")

                if self.save_jpg.get():
                    # If image has alpha we need to remove or composite on white
                    jpg_img = img
                    if jpg_img.mode == 'RGBA':
                        # Composite onto white background
                        background = Image.new('RGB', jpg_img.size, (255, 255, 255))
                        background.paste(jpg_img, mask=jpg_img.split()[3])
                        jpg_img = background

                    out_jpg = os.path.join(self.output_dir, f"{name}.jpg")
                    jpg_img.save(out_jpg, format='JPEG', quality=int(self.quality.get()), optimize=True)
                    self._log(f"Zapisano: {out_jpg}")

            except Exception as e:
                self._log(f"Błąd przy konwersji {basename}: {e}")

            # update progress bar
            self.progress['value'] = i

        messagebox.showinfo("Gotowe", "Konwersja zakończona.")

    def _log(self, text):
        self.log.configure(state='normal')
        self.log.insert('end', text + '\n')
        self.log.see('end')
        self.log.configure(state='disabled')


if __name__ == '__main__':
    app = ConverterApp()
    app.mainloop()
