# -*- coding: utf-8 -*-
"""
Yolun Başındaki Yazılımcı — Disk Temizleyici
Güvenli disk temizleme aracı. Sadece bilinen kalıntıları (temp, cache, vb.)
siler; kişisel dosyalara dokunmaz.

GitHub: https://github.com/yolunbasindakiyazilimci
"""

import os
import sys
import shutil
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path

APP_NAME = "Yolun Başındaki Yazılımcı"
APP_SUBTITLE = "Disk Temizleyici v1.0"
ACCENT = "#3fb950"
BG = "#0d1117"
BG2 = "#161b22"
FG = "#e6edf3"
DIM = "#8b949e"
WARN = "#d29922"
ERR = "#f85149"

# Bilinen kalıntı kategorileri (güvenli, sistem junk)
JUNK_CATEGORIES = [
    ("Windows Temp", lambda: [os.environ.get("TEMP", ""), os.environ.get("TMP", ""), r"C:\Windows\Temp"]),
    ("Tarayıcı Önbelleği (Chrome)", lambda: [os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data\Default\Cache")]),
    ("Tarayıcı Önbelleği (Edge)", lambda: [os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\User Data\Default\Cache")]),
    ("Windows.old (eski Windows)", lambda: [r"C:\Windows.old"]),
    ("Küçük Resim Önbelleği", lambda: [os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Explorer")]),
    ("Windows Update Kalıntıları", lambda: [r"C:\Windows\SoftwareDistribution\Download"]),
    ("Çökme Dökümleri (Minidump)", lambda: [r"C:\Windows\Minidump"]),
    ("Prefetch (önbellek)", lambda: [r"C:\Windows\Prefetch"]),
]


def human_size(num_bytes):
    if num_bytes is None:
        return "—"
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if abs(num_bytes) < 1024.0:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024.0
    return f"{num_bytes:.1f} PB"


def dir_size(path):
    total = 0
    try:
        for root, _, files in os.walk(path, onerror=lambda e: None):
            for f in files:
                fp = os.path.join(root, f)
                try:
                    total += os.path.getsize(fp)
                except (OSError, FileNotFoundError):
                    pass
    except (OSError, FileNotFoundError):
        pass
    return total


def safe_delete_path(path):
    """Sadece bilinen junk klasörlerini sil. Kişisel dosyalara dokunma."""
    path = os.path.normpath(path)
    # Güvenlik: hiçbir zaman kullanıcı profil klasörlerini silme
    protected = [
        os.path.expanduser("~\\Documents"),
        os.path.expanduser("~\\Desktop"),
        os.path.expanduser("~\\Pictures"),
        os.path.expanduser("~\\Videos"),
        os.path.expanduser("~\\Music"),
        os.path.expanduser("~\\Downloads"),
    ]
    for p in protected:
        if os.path.normpath(path).lower().startswith(os.path.normpath(p).lower()):
            return False, "Korunan klasör"
    if not os.path.exists(path):
        return False, "Bulunamadı"
    try:
        if os.path.isfile(path) or os.path.islink(path):
            os.remove(path)
        elif os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
        return True, "Silindi"
    except Exception as e:
        return False, str(e)


class SplashScreen:
    def __init__(self, root, on_done):
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.configure(bg=BG)
        w, h = 480, 260
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        self.win.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")
        tk.Label(self.win, text=APP_NAME, font=("Segoe UI", 18, "bold"),
                 bg=BG, fg=ACCENT).pack(pady=(50, 4))
        tk.Label(self.win, text=APP_SUBTITLE, font=("Segoe UI", 11),
                 bg=BG, fg=DIM).pack()
        tk.Label(self.win, text="Hazırlanıyor...", font=("Segoe UI", 9),
                 bg=BG, fg=DIM).pack(pady=(40, 0))
        self.win.after(1800, lambda: (self.win.destroy(), on_done()))


class DiskCleanerApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"{APP_NAME} — Disk Temizleyici")
        self.root.geometry("760x620")
        self.root.configure(bg=BG)
        self.root.minsize(640, 520)

        self.selected_drive = tk.StringVar(value="C:")
        self.scan_results = []  # list of (name, paths, size)
        self.large_files = []

        self._build_ui()

    def _build_ui(self):
        # Header
        header = tk.Frame(self.root, bg=BG2, height=70)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=APP_NAME, font=("Segoe UI", 15, "bold"),
                 bg=BG2, fg=ACCENT).pack(anchor="w", padx=20, pady=(12, 0))
        tk.Label(header, text=APP_SUBTITLE, font=("Segoe UI", 9),
                 bg=BG2, fg=DIM).pack(anchor="w", padx=20)

        # Drive selector
        drive_frame = tk.Frame(self.root, bg=BG, pady=12)
        drive_frame.pack(fill="x", padx=20)
        tk.Label(drive_frame, text="Hangi diskte yer açılacak?", font=("Segoe UI", 11, "bold"),
                 bg=BG, fg=FG).pack(anchor="w")
        sel = tk.Frame(drive_frame, bg=BG)
        sel.pack(anchor="w", pady=6)
        drives = [f"{d}:" for d in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if os.path.exists(f"{d}:\\")]
        if not drives:
            drives = ["C:"]
        for d in drives:
            rb = tk.Radiobutton(sel, text=d, variable=self.selected_drive, value=d,
                                bg=BG, fg=FG, selectcolor=BG2, activebackground=BG,
                                font=("Segoe UI", 10))
            rb.pack(side="left", padx=6)

        # Buttons
        btn_frame = tk.Frame(self.root, bg=BG, pady=6)
        btn_frame.pack(fill="x", padx=20)
        self.scan_btn = tk.Button(btn_frame, text="🔍 Kalıntıları Tara", command=self.start_scan,
                                  bg=ACCENT, fg="#000", font=("Segoe UI", 10, "bold"),
                                  relief="flat", padx=14, pady=6, cursor="hand2")
        self.scan_btn.pack(side="left")
        self.clean_btn = tk.Button(btn_frame, text="🧹 Seçilenleri Temizle", command=self.start_clean,
                                   bg=WARN, fg="#000", font=("Segoe UI", 10, "bold"),
                                   relief="flat", padx=14, pady=6, cursor="hand2", state="disabled")
        self.clean_btn.pack(side="left", padx=8)
        self.large_btn = tk.Button(btn_frame, text="📁 Büyük Dosyaları Bul", command=self.start_large_scan,
                                    bg=BG2, fg=FG, font=("Segoe UI", 10, "bold"),
                                    relief="flat", padx=14, pady=6, cursor="hand2")
        self.large_btn.pack(side="left")

        # Status
        self.status = tk.Label(self.root, text="Hazır. Tarama başlatmak için butona tıkla.",
                               bg=BG, fg=DIM, font=("Segoe UI", 9))
        self.status.pack(anchor="w", padx=20, pady=(4, 0))

        # Progress
        self.progress = ttk.Progressbar(self.root, mode="indeterminate")
        self.progress.pack(fill="x", padx=20, pady=4)

        # Notebook (tabs)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", background=BG2, foreground=FG, padding=[10, 4])
        style.map("TNotebook.Tab", background=[("selected", BG)], foreground=[("selected", ACCENT)])

        nb = ttk.Notebook(self.root)
        nb.pack(fill="both", expand=True, padx=20, pady=8)

        # Tab 1: Junk results
        junk_tab = tk.Frame(nb, bg=BG)
        nb.add(junk_tab, text="Kalıntılar")
        cols = ("Seç", "Kategori", "Boyut", "Durum")
        self.junk_tree = ttk.Treeview(junk_tab, columns=cols, show="headings", height=12)
        for c, w in zip(cols, (50, 260, 100, 120)):
            self.junk_tree.heading(c, text=c)
            self.junk_tree.column(c, width=w, anchor="center" if c in ("Seç", "Boyut") else "w")
        self.junk_tree.pack(fill="both", expand=True, padx=4, pady=4)
        # checkbox column handled via tags
        self.junk_vars = {}

        # Tab 2: Large files
        large_tab = tk.Frame(nb, bg=BG)
        nb.add(large_tab, text="Büyük Dosyalar")
        cols2 = ("Dosya", "Boyut", "Yol")
        self.large_tree = ttk.Treeview(large_tab, columns=cols2, show="headings", height=12)
        for c, w in zip(cols2, (220, 90, 380)):
            self.large_tree.heading(c, text=c)
            self.large_tree.column(c, width=w)
        self.large_tree.pack(fill="both", expand=True, padx=4, pady=4)
        tk.Label(large_tab, text="Büyük dosyaları seçip 'Seçilenleri Sil' ile silebilirsin. Kişisel dosyalara dikkat!",
                 bg=BG, fg=WARN, font=("Segoe UI", 9)).pack(anchor="w", padx=4)
        del_large_btn = tk.Button(large_tab, text="🗑️ Seçilenleri Sil", command=self.delete_selected_large,
                                  bg=ERR, fg="#fff", font=("Segoe UI", 9, "bold"),
                                  relief="flat", padx=10, pady=4, cursor="hand2")
        del_large_btn.pack(anchor="w", padx=4, pady=4)

        # Footer
        footer = tk.Frame(self.root, bg=BG2, height=32)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        tk.Label(footer, text="© Yolun Başındaki Yazılımcı — github.com/yolunbasindakiyazilimci",
                 bg=BG2, fg=DIM, font=("Segoe UI", 8)).pack(side="left", padx=12, pady=8)

        # Style treeview
        style.configure("Treeview", background=BG2, foreground=FG, fieldbackground=BG2, rowheight=22)
        style.configure("Treeview.Heading", background=BG, foreground=ACCENT, font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[("selected", "#1f6feb")])

    def set_status(self, msg, color=DIM):
        self.status.config(text=msg, fg=color)

    def start_scan(self):
        self.scan_btn.config(state="disabled")
        self.clean_btn.config(state="disabled")
        self.junk_tree.delete(*self.junk_tree.get_children())
        self.scan_results = []
        self.progress.start(8)
        self.set_status("Taranıyor...", ACCENT)
        threading.Thread(target=self._scan_junk, daemon=True).start()

    def _scan_junk(self):
        drive = self.selected_drive.get()
        results = []
        for name, pathfn in JUNK_CATEGORIES:
            paths = []
            for p in pathfn():
                if p and os.path.exists(p):
                    # Sadece seçilen diskteki yolları al
                    if os.path.splitdrive(p)[0].upper() == drive.upper() or not os.path.splitdrive(p)[0]:
                        paths.append(p)
            if paths:
                size = sum(dir_size(p) for p in paths)
                if size > 0:
                    results.append((name, paths, size))
        self.scan_results = results
        self.root.after(0, self._scan_done)

    def _scan_done(self):
        self.progress.stop()
        total = 0
        for name, paths, size in self.scan_results:
            total += size
            self.junk_tree.insert("", "end", values=("☑", name, human_size(size), "Bulundu"))
            self.junk_vars[name] = True
        self.set_status(f"Tarama bitti: {len(self.scan_results)} kategori, toplam {human_size(total)}", ACCENT)
        self.scan_btn.config(state="normal")
        if self.scan_results:
            self.clean_btn.config(state="normal")

    def start_clean(self):
        selected = [r for r in self.scan_results]
        if not selected:
            messagebox.showinfo("Bilgi", "Temizlenecek kalıntı yok.")
            return
        if not messagebox.askyesno("Onay", f"{len(selected)} kategori temizlenecek. Emin misin?"):
            return
        self.clean_btn.config(state="disabled")
        self.scan_btn.config(state="disabled")
        self.progress.start(8)
        self.set_status("Temizleniyor...", WARN)
        threading.Thread(target=self._do_clean, args=(selected,), daemon=True).start()

    def _do_clean(self, selected):
        freed = 0
        ok_count = 0
        for name, paths, size in selected:
            for p in paths:
                ok, msg = safe_delete_path(p)
                if ok:
                    ok_count += 1
                    freed += size
        self.root.after(0, lambda: self._clean_done(freed, ok_count))

    def _clean_done(self, freed, ok_count):
        self.progress.stop()
        self.set_status(f"Temizlik bitti: {ok_count} öğe silindi, {human_size(freed)} boşaltıldı", ACCENT)
        messagebox.showinfo("Tamamlandı", f"Toplam {human_size(freed)} yer açıldı!\n\nYolun Başındaki Yazılımcı olarak teşekkürler.")
        self.scan_btn.config(state="normal")
        self.junk_tree.delete(*self.junk_tree.get_children())
        self.scan_results = []

    def start_large_scan(self):
        self.large_btn.config(state="disabled")
        self.large_tree.delete(*self.large_tree.get_children())
        self.large_files = []
        self.progress.start(8)
        self.set_status("Büyük dosyalar taranıyor...", ACCENT)
        threading.Thread(target=self._scan_large, daemon=True).start()

    def _scan_large(self):
        drive = self.selected_drive.get() + "\\"
        found = []
        try:
            for root, dirs, files in os.walk(drive, onerror=lambda e: None):
                # Korunan sistem klasörlerini atla
                dirs[:] = [d for d in dirs if d.lower() not in ("windows", "program files", "program files (x86)", "system volume information", "$recycle.bin")]
                for f in files:
                    fp = os.path.join(root, f)
                    try:
                        sz = os.path.getsize(fp)
                        if sz >= 100 * 1024 * 1024:  # 100 MB+
                            found.append((f, sz, fp))
                    except (OSError, FileNotFoundError):
                        pass
                if len(found) > 200:
                    break
        except Exception:
            pass
        found.sort(key=lambda x: -x[1])
        self.large_files = found[:100]
        self.root.after(0, self._large_done)

    def _large_done(self):
        self.progress.stop()
        for name, size, path in self.large_files:
            self.large_tree.insert("", "end", values=(name, human_size(size), path))
        self.set_status(f"{len(self.large_files)} büyük dosya bulundu (100MB+). Silmek için seç ve 'Seçilenleri Sil'.", ACCENT)
        self.large_btn.config(state="normal")

    def delete_selected_large(self):
        sel = self.large_tree.selection()
        if not sel:
            messagebox.showinfo("Bilgi", "Silinecek dosyaları seç (Ctrl+Click ile çoklu seçim).")
            return
        paths = []
        for item in sel:
            vals = self.large_tree.item(item, "values")
            if vals and len(vals) >= 3:
                paths.append(vals[2])
        if not messagebox.askyesno("Onay", f"{len(paths)} dosya silinecek. Emin misin?"):
            return
        freed = 0
        for p in paths:
            ok, msg = safe_delete_path(p)
            if ok:
                try:
                    freed += os.path.getsize(p) if os.path.exists(p) else 0
                except Exception:
                    pass
        # Ağacı yenile
        for item in sel:
            self.large_tree.delete(item)
        messagebox.showinfo("Tamamlandı", f"{len(paths)} dosya silindi.")
        self.set_status(f"{len(paths)} dosya silindi.", ACCENT)


def main():
    root = tk.Tk()
    root.withdraw()
    app_holder = {}

    def start_main():
        root.deiconify()
        DiskCleanerApp(root)

    SplashScreen(root, start_main)
    root.mainloop()


if __name__ == "__main__":
    main()