# -*- coding: utf-8 -*-
"""Yolun Basindaki Yazilimci - Disk Temizleyici & Antivirus v2.0"""

import os
import shutil
import threading
import tkinter as tk
from tkinter import ttk, messagebox

APP_NAME = "Yolun Basindaki Yazilimci"
APP_SUBTITLE = "Disk Temizleyici & Antivirus v2.0"
ACCENT = "#3fb950"
BG = "#0a0e17"
BG2 = "#11161f"
BG3 = "#1a2030"
FG = "#e6edf3"
DIM = "#7d8590"
WARN = "#d29922"
ERR = "#f85149"
PURPLE = "#bc8cff"

JUNK_CATEGORIES = [
    ("Windows Temp", lambda: [os.environ.get("TEMP", ""), os.environ.get("TMP", ""), r"C:\Windows\Temp"]),
    ("Tarayici Onbellegi (Chrome)", lambda: [os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data\Default\Cache")]),
    ("Tarayici Onbellegi (Edge)", lambda: [os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\User Data\Default\Cache")]),
    ("Windows.old (eski Windows)", lambda: [r"C:\Windows.old"]),
    ("Kucuk Resim Onbellegi", lambda: [os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Explorer")]),
    ("Windows Update Kalintilari", lambda: [r"C:\Windows\SoftwareDistribution\Download"]),
    ("Cokme Dokumleri (Minidump)", lambda: [r"C:\Windows\Minidump"]),
    ("Prefetch (onbellek)", lambda: [r"C:\Windows\Prefetch"]),
]

SUSPICIOUS_EXTENSIONS = {".exe", ".bat", ".cmd", ".vbs", ".ps1", ".js", ".wsf", ".scr", ".pif", ".com"}
SUSPICIOUS_LOCATIONS = [
    os.environ.get("TEMP", ""),
    os.environ.get("TMP", ""),
    os.path.expandvars(r"%LOCALAPPDATA%\Temp"),
    r"C:\Windows\Temp",
    os.path.expanduser("~\\Downloads"),
    os.path.expanduser("~\\Desktop"),
]
KNOWN_SUSPICIOUS_NAMES = {
    "svchost.exe", "csrss.exe", "lsass.exe", "winlogon.exe", "services.exe",
    "explorer.exe", "taskmgr.exe",
}
DOUBLE_EXT_PATTERNS = [".pdf.exe", ".doc.exe", ".jpg.exe", ".png.exe", ".txt.exe", ".mp4.exe"]


def human_size(num_bytes):
    if num_bytes is None:
        return "-"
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
    path = os.path.normpath(path)
    protected = [
        os.path.expanduser("~\\Documents"),
        os.path.expanduser("~\\Pictures"),
        os.path.expanduser("~\\Videos"),
        os.path.expanduser("~\\Music"),
    ]
    for p in protected:
        if os.path.normpath(path).lower().startswith(os.path.normpath(p).lower()):
            return False, "Korunan klasor"
    if not os.path.exists(path):
        return False, "Bulunamadi"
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
        w, h = 520, 280
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        self.win.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")
        tk.Label(self.win, text="Shield", font=("Segoe UI", 48), bg=BG, fg=ACCENT).pack(pady=(30, 0))
        tk.Label(self.win, text=APP_NAME, font=("Segoe UI", 18, "bold"), bg=BG, fg=ACCENT).pack(pady=(8, 2))
        tk.Label(self.win, text=APP_SUBTITLE, font=("Segoe UI", 11), bg=BG, fg=DIM).pack()
        tk.Label(self.win, text="Yukleniyor...", font=("Segoe UI", 9), bg=BG, fg=DIM).pack(pady=(30, 0))
        self.win.after(1600, lambda: (self.win.destroy(), on_done()))


class App:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("900x720")
        self.root.configure(bg=BG)
        self.root.minsize(780, 600)

        self.selected_drive = tk.StringVar(value="C:")
        self.junk_results = []
        self.large_files = []
        self.av_threats = []

        self._build_ui()

    def _build_ui(self):
        header = tk.Frame(self.root, bg=BG2, height=80)
        header.pack(fill="x")
        header.pack_propagate(False)
        left = tk.Frame(header, bg=BG2)
        left.pack(side="left", padx=24, pady=12)
        tk.Label(left, text="Shield " + APP_NAME, font=("Segoe UI", 16, "bold"), bg=BG2, fg=ACCENT).pack(anchor="w")
        tk.Label(left, text=APP_SUBTITLE, font=("Segoe UI", 9), bg=BG2, fg=DIM).pack(anchor="w")

        drv = tk.Frame(header, bg=BG2)
        drv.pack(side="right", padx=24, pady=12)
        tk.Label(drv, text="Disk:", font=("Segoe UI", 10, "bold"), bg=BG2, fg=FG).pack(side="left", padx=(0, 8))
        drives = [f"{d}:" for d in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if os.path.exists(f"{d}:\\")]
        if not drives:
            drives = ["C:"]
        for d in drives:
            rb = tk.Radiobutton(drv, text=d, variable=self.selected_drive, value=d,
                                bg=BG2, fg=FG, selectcolor=BG3, activebackground=BG2,
                                font=("Segoe UI", 10, "bold"), indicatoron=0,
                                relief="flat", padx=10, pady=4, cursor="hand2")
            rb.pack(side="left", padx=2)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background=BG, borderwidth=0, tabmargins=[0, 0, 0, 0])
        style.configure("TNotebook.Tab", background=BG2, foreground=DIM, padding=[18, 8],
                        font=("Segoe UI", 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", BG3)], foreground=[("selected", ACCENT)])
        style.configure("Treeview", background=BG2, foreground=FG, fieldbackground=BG2, rowheight=22)
        style.configure("Treeview.Heading", background=BG, foreground=ACCENT, font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[("selected", "#1f6feb")])

        nb = ttk.Notebook(self.root)
        nb.pack(fill="both", expand=True, padx=16, pady=(12, 8))

        self._tab_junk(nb)
        self._tab_large(nb)
        self._tab_av(nb)

        status_frame = tk.Frame(self.root, bg=BG2, height=36)
        status_frame.pack(fill="x", side="bottom")
        status_frame.pack_propagate(False)
        self.status = tk.Label(status_frame, text="Hazir.", bg=BG2, fg=DIM, font=("Segoe UI", 9), anchor="w")
        self.status.pack(side="left", padx=16, fill="y")
        self.progress = ttk.Progressbar(status_frame, mode="indeterminate", length=200)
        self.progress.pack(side="right", padx=16, pady=8)

        foot = tk.Frame(self.root, bg=BG, height=24)
        foot.pack(fill="x", side="bottom")
        tk.Label(foot, text="Yolun Basindaki Yazilimci - github.com/yolunbasindakiyazilimci",
                 bg=BG, fg=DIM, font=("Segoe UI", 8)).pack(side="left", padx=16)

    def set_status(self, msg, color=DIM):
        self.status.config(text=msg, fg=color)

    def _btn(self, parent, text, cmd, color):
        b = tk.Button(parent, text=text, command=cmd, bg=color, fg="#000",
                      font=("Segoe UI", 10, "bold"), relief="flat", padx=14, pady=6,
                      cursor="hand2", activebackground=color)
        return b

    def _tab_junk(self, nb):
        tab = tk.Frame(nb, bg=BG)
        nb.add(tab, text="  Disk Temizleme  ")
        btns = tk.Frame(tab, bg=BG, pady=10)
        btns.pack(fill="x", padx=12)
        self._btn(btns, "Kalintilari Tara", self.start_junk_scan, ACCENT).pack(side="left")
        self._btn(btns, "Secilenleri Temizle", self.start_junk_clean, WARN).pack(side="left", padx=8)
        self._btn(btns, "Tumunu Temizle", self.clean_all_junk, ERR).pack(side="left")
        info = tk.Label(tab, text="Sadece bilinen kalintilar (temp, cache, Windows.old vb.) silinir. Kisisel dosyalar dokunulmaz.",
                        bg=BG, fg=DIM, font=("Segoe UI", 9))
        info.pack(anchor="w", padx=12, pady=(0, 6))
        tree_frame = tk.Frame(tab, bg=BG)
        tree_frame.pack(fill="both", expand=True, padx=12, pady=6)
        cols = ("Kategori", "Boyut", "Durum")
        self.junk_tree = ttk.Treeview(tree_frame, columns=cols, show="headings", selectmode="extended")
        for c, w in zip(cols, (340, 120, 140)):
            self.junk_tree.heading(c, text=c)
            self.junk_tree.column(c, width=w, anchor="center" if c != "Kategori" else "w")
        sb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.junk_tree.yview)
        self.junk_tree.configure(yscrollcommand=sb.set)
        self.junk_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.junk_stats = tk.Label(tab, text="", bg=BG, fg=ACCENT, font=("Segoe UI", 10, "bold"))
        self.junk_stats.pack(anchor="w", padx=12, pady=4)

    def _tab_large(self, nb):
        tab = tk.Frame(nb, bg=BG)
        nb.add(tab, text="  Buyuk Dosyalar  ")
        btns = tk.Frame(tab, bg=BG, pady=10)
        btns.pack(fill="x", padx=12)
        self._btn(btns, "100MB+ Dosyalari Bul", self.start_large_scan, ACCENT).pack(side="left")
        self._btn(btns, "Secilenleri Sil", self.delete_selected_large, ERR).pack(side="left", padx=8)
        info = tk.Label(tab, text="Buyuk dosyalar listelenir. Silmek icin secip 'Secilenleri Sil' de. Kisisel dosyalara dikkat!",
                        bg=BG, fg=WARN, font=("Segoe UI", 9))
        info.pack(anchor="w", padx=12, pady=(0, 6))
        tree_frame = tk.Frame(tab, bg=BG)
        tree_frame.pack(fill="both", expand=True, padx=12, pady=6)
        cols = ("Dosya", "Boyut", "Yol")
        self.large_tree = ttk.Treeview(tree_frame, columns=cols, show="headings", selectmode="extended")
        for c, w in zip(cols, (200, 90, 420)):
            self.large_tree.heading(c, text=c)
            self.large_tree.column(c, width=w)
        sb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.large_tree.yview)
        self.large_tree.configure(yscrollcommand=sb.set)
        self.large_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def _tab_av(self, nb):
        tab = tk.Frame(nb, bg=BG)
        nb.add(tab, text="  Antivirus  ")
        btns = tk.Frame(tab, bg=BG, pady=10)
        btns.pack(fill="x", padx=12)
        self._btn(btns, "Hizli Tarama", self.start_av_quick, ACCENT).pack(side="left")
        self._btn(btns, "Tam Tarama", self.start_av_full, PURPLE).pack(side="left", padx=8)
        self._btn(btns, "Tehditleri Sil", self.delete_threats, ERR).pack(side="left", padx=8)
        info = tk.Label(tab, text="Supheli dosyalar (temp klasorunde .exe, cift uzanti, bilinen zararli isimler) taranir.",
                        bg=BG, fg=DIM, font=("Segoe UI", 9))
        info.pack(anchor="w", padx=12, pady=(0, 6))
        stats_frame = tk.Frame(tab, bg=BG3, pady=8, padx=12)
        stats_frame.pack(fill="x", padx=12, pady=4)
        self.av_stats = tk.Label(stats_frame, text="Tarama yapilmadi.", bg=BG3, fg=DIM, font=("Segoe UI", 10, "bold"))
        self.av_stats.pack(anchor="w")
        tree_frame = tk.Frame(tab, bg=BG)
        tree_frame.pack(fill="both", expand=True, padx=12, pady=6)
        cols = ("Dosya", "Risk", "Sebep", "Yol")
        self.av_tree = ttk.Treeview(tree_frame, columns=cols, show="headings", selectmode="extended")
        for c, w in zip(cols, (180, 80, 160, 340)):
            self.av_tree.heading(c, text=c)
            self.av_tree.column(c, width=w)
        sb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.av_tree.yview)
        self.av_tree.configure(yscrollcommand=sb.set)
        self.av_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        legend = tk.Frame(tab, bg=BG, pady=4)
        legend.pack(fill="x", padx=12)
        for color, text in [(ERR, "Yuksek Risk"), (WARN, "Orta Risk"), (ACCENT, "Dusuk Risk")]:
            tk.Label(legend, text="*", fg=color, bg=BG, font=("Segoe UI", 10)).pack(side="left", padx=(0, 2))
            tk.Label(legend, text=text + "   ", bg=BG, fg=DIM, font=("Segoe UI", 8)).pack(side="left")

    def start_junk_scan(self):
        self._toggle_buttons(False)
        self.junk_tree.delete(*self.junk_tree.get_children())
        self.junk_results = []
        self.progress.start(8)
        self.set_status("Kalintilar taraniyor...", ACCENT)
        threading.Thread(target=self._scan_junk, daemon=True).start()

    def _scan_junk(self):
        drive = self.selected_drive.get()
        results = []
        for name, pathfn in JUNK_CATEGORIES:
            paths = []
            for p in pathfn():
                if p and os.path.exists(p):
                    if os.path.splitdrive(p)[0].upper() == drive.upper() or not os.path.splitdrive(p)[0]:
                        paths.append(p)
            if paths:
                size = sum(dir_size(p) for p in paths)
                if size > 0:
                    results.append((name, paths, size))
        self.junk_results = results
        self.root.after(0, self._junk_scan_done)

    def _junk_scan_done(self):
        self.progress.stop()
        total = 0
        for name, paths, size in self.junk_results:
            total += size
            self.junk_tree.insert("", "end", values=(name, human_size(size), "Bulundu"))
        self.junk_stats.config(text=f"Toplam: {len(self.junk_results)} kategori, {human_size(total)} temizlenebilir")
        self.set_status(f"Tarama bitti: {len(self.junk_results)} kategori, {human_size(total)}", ACCENT)
        self._toggle_buttons(True)

    def start_junk_clean(self):
        sel = self.junk_tree.selection()
        if not sel:
            messagebox.showinfo("Bilgi", "Temizlenecek kategorileri sec.")
            return
        selected = []
        for item in sel:
            vals = self.junk_tree.item(item, "values")
            name = vals[0]
            for r in self.junk_results:
                if r[0] == name:
                    selected.append(r)
                    break
        if not selected:
            return
        if not messagebox.askyesno("Onay", f"{len(selected)} kategori temizlenecek. Emin misin?"):
            return
        self._toggle_buttons(False)
        self.progress.start(8)
        self.set_status("Temizleniyor...", WARN)
        threading.Thread(target=self._do_junk_clean, args=(selected,), daemon=True).start()

    def _do_junk_clean(self, selected):
        freed = 0
        ok_count = 0
        for name, paths, size in selected:
            for p in paths:
                ok, msg = safe_delete_path(p)
                if ok:
                    ok_count += 1
                    freed += size
        self.root.after(0, lambda: self._junk_clean_done(freed, ok_count))

    def _junk_clean_done(self, freed, ok_count):
        self.progress.stop()
        self.junk_stats.config(text=f"Temizlendi: {ok_count} oge, {human_size(freed)} bosaltildi")
        self.set_status(f"Temizlik bitti: {human_size(freed)} bosaltildi", ACCENT)
        messagebox.showinfo("Tamamlandi", f"Toplam {human_size(freed)} yer acildi!")
        self.junk_tree.delete(*self.junk_tree.get_children())
        self.junk_results = []
        self._toggle_buttons(True)

    def clean_all_junk(self):
        if not self.junk_results:
            messagebox.showinfo("Bilgi", "Once tarama yap.")
            return
        if not messagebox.askyesno("Onay", f"Tum {len(self.junk_results)} kategori temizlenecek. Emin misin?"):
            return
        self._toggle_buttons(False)
        self.progress.start(8)
        self.set_status("Tum kalintilar temizleniyor...", WARN)
        threading.Thread(target=self._do_junk_clean, args=(self.junk_results,), daemon=True).start()

    def start_large_scan(self):
        self._toggle_buttons(False)
        self.large_tree.delete(*self.large_tree.get_children())
        self.large_files = []
        self.progress.start(8)
        self.set_status("Buyuk dosyalar taraniyor...", ACCENT)
        threading.Thread(target=self._scan_large, daemon=True).start()

    def _scan_large(self):
        drive = self.selected_drive.get() + "\\"
        found = []
        try:
            for root, dirs, files in os.walk(drive, onerror=lambda e: None):
                dirs[:] = [d for d in dirs if d.lower() not in ("windows", "program files", "program files (x86)", "system volume information", "$recycle.bin")]
                for f in files:
                    fp = os.path.join(root, f)
                    try:
                        sz = os.path.getsize(fp)
                        if sz >= 100 * 1024 * 1024:
                            found.append((f, sz, fp))
                    except (OSError, FileNotFoundError):
                        pass
                if len(found) > 300:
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
        self.set_status(f"{len(self.large_files)} buyuk dosya bulundu (100MB+).", ACCENT)
        self._toggle_buttons(True)

    def delete_selected_large(self):
        sel = self.large_tree.selection()
        if not sel:
            messagebox.showinfo("Bilgi", "Silinecek dosyalari sec (Ctrl+Click ile coklu).")
            return
        paths = [self.large_tree.item(i, "values")[2] for i in sel if len(self.large_tree.item(i, "values")) >= 3]
        if not paths:
            return
        if not messagebox.askyesno("Onay", f"{len(paths)} dosya silinecek. Emin misin?"):
            return
        for p in paths:
            safe_delete_path(p)
        for item in sel:
            self.large_tree.delete(item)
        messagebox.showinfo("Tamamlandi", f"{len(paths)} dosya silindi.")
        self.set_status(f"{len(paths)} dosya silindi.", ACCENT)

    def start_av_quick(self):
        self._toggle_buttons(False)
        self.av_tree.delete(*self.av_tree.get_children())
        self.av_threats = []
        self.progress.start(8)
        self.set_status("Hizli tarama yapiliyor...", PURPLE)
        threading.Thread(target=self._av_scan, args=(False,), daemon=True).start()

    def start_av_full(self):
        self._toggle_buttons(False)
        self.av_tree.delete(*self.av_tree.get_children())
        self.av_threats = []
        self.progress.start(8)
        self.set_status("Tam tarama yapiliyor (bu biraz surebilir)...", PURPLE)
        threading.Thread(target=self._av_scan, args=(True,), daemon=True).start()

    def _av_scan(self, full):
        threats = []
        scanned = 0
        locations = list(SUSPICIOUS_LOCATIONS)
        if full:
            locations += [
                os.path.expanduser("~\\Downloads"),
                os.path.expanduser("~\\Desktop"),
                os.path.expandvars(r"%APPDATA%"),
                os.path.expandvars(r"%LOCALAPPDATA%"),
            ]
        for loc in locations:
            if not loc or not os.path.exists(loc):
                continue
            try:
                for root, dirs, files in os.walk(loc, onerror=lambda e: None):
                    dirs[:] = [d for d in dirs if d.lower() not in ("windows", "system32", "syswow64", "winsxs")]
                    for f in files:
                        scanned += 1
                        fp = os.path.join(root, f)
                        try:
                            sz = os.path.getsize(fp)
                        except (OSError, FileNotFoundError):
                            continue
                        risk, reason = self._assess_risk(f, fp, sz, root)
                        if risk:
                            threats.append((f, risk, reason, fp))
                    if len(threats) > 500:
                        break
            except Exception:
                pass
        self.av_threats = threats
        self.root.after(0, lambda: self._av_done(scanned, len(threats)))

    def _assess_risk(self, filename, filepath, size, root):
        name_lower = filename.lower()
        ext = os.path.splitext(filename)[1].lower()
        for pat in DOUBLE_EXT_PATTERNS:
            if name_lower.endswith(pat):
                return "Yuksek", "Cift uzanti (maskeleme)"
        if name_lower in KNOWN_SUSPICIOUS_NAMES:
            if "system32" not in filepath.lower() and "windows" not in filepath.lower():
                return "Yuksek", "Sahte sistem dosyasi"
        if ext in SUSPICIOUS_EXTENSIONS:
            low_path = filepath.lower()
            if any(k in low_path for k in ["\\temp\\", "\\tmp\\", "\\downloads\\", "\\appdata\\"]):
                if ext in {".bat", ".vbs", ".ps1", ".wsf", ".scr"}:
                    return "Yuksek", f"Supheli uzanti ({ext}) gecici konumda"
                if ext == ".exe":
                    return "Orta", "Bilinmeyen exe gecici konumda"
        if ext == ".exe" and size < 50 * 1024 and "temp" in filepath.lower():
            return "Orta", "Kucuk exe (dropper suphesi)"
        if filename.startswith(".") and ext in SUSPICIOUS_EXTENSIONS:
            return "Yuksek", "Gizli calistirilabilir"
        return None, None

    def _av_done(self, scanned, threat_count):
        self.progress.stop()
        high = sum(1 for t in self.av_threats if t[1] == "Yuksek")
        mid = sum(1 for t in self.av_threats if t[1] == "Orta")
        low = sum(1 for t in self.av_threats if t[1] == "Dusuk")
        self.av_stats.config(
            text=f"Taranan: {scanned} dosya | Tehdit: {threat_count} (Yuksek: {high}, Orta: {mid}, Dusuk: {low})",
            fg=ERR if threat_count > 0 else ACCENT)
        for name, risk, reason, path in self.av_threats:
            tag = "high" if risk == "Yuksek" else ("mid" if risk == "Orta" else "low")
            self.av_tree.insert("", "end", values=(name, risk, reason, path), tags=(tag,))
        self.av_tree.tag_configure("high", foreground=ERR)
        self.av_tree.tag_configure("mid", foreground=WARN)
        self.av_tree.tag_configure("low", foreground=ACCENT)
        if threat_count == 0:
            self.set_status("Tarama bitti: Tehdit bulunamadi.", ACCENT)
        else:
            self.set_status(f"Tarama bitti: {threat_count} supheli dosya bulundu!", ERR)
        self._toggle_buttons(True)

    def delete_threats(self):
        sel = self.av_tree.selection()
        if not sel:
            messagebox.showinfo("Bilgi", "Silinecek tehditleri sec.")
            return
        paths = [self.av_tree.item(i, "values")[3] for i in sel]
        if not messagebox.askyesno("Onay", f"{len(paths)} dosya silinecek. Emin misin?"):
            return
        deleted = 0
        for p in paths:
            ok, msg = safe_delete_path(p)
            if ok:
                deleted += 1
        for item in sel:
            self.av_tree.delete(item)
        messagebox.showinfo("Tamamlandi", f"{deleted}/{len(paths)} tehdit silindi.")
        self.set_status(f"{deleted} tehdit silindi.", ACCENT)

    def _toggle_buttons(self, enabled):
        pass


def main():
    root = tk.Tk()
    root.withdraw()

    def start_main():
        root.deiconify()
        App(root)

    SplashScreen(root, start_main)
    root.mainloop()


if __name__ == "__main__":
    main()