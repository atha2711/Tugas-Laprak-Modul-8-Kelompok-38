import subprocess
import sys
import tkinter as tk
from tkinter import ttk, messagebox
from collections import deque
from datetime import date, datetime, timedelta

WATERMARK = "Kelompok38 Shift6"
FORMAT_TANGGAL = "%d-%m-%Y"
BATAS_MENDESAK = 2  # tugas dengan sisa waktu <= 2 hari dianggap mendesak

# Palet warna untuk dua tema
PALET = {
    "terang": {
        "latar": "#f2f4f8", "teks": "#222222",
        "header": "#1f3a5f", "header_teks": "#ffffff", "header_sub": "#cfd8e6",
        "kolom": "#ffffff", "kolom_teks": "#000000",
        "tabel": "#ffffff", "tabel_teks": "#000000", "judul_kolom": "#dfe5ee",
        "pilih": "#2f5d9e", "tombol": "#e4e8ef", "tombol_aktif": "#d3d9e3",
        "ringkas": "#1f3a5f", "info": "#444444", "marka": "#666666",
        "terlambat": "#f8c9c9", "hariini": "#fcd9b6", "mendesak": "#fff2b3", "aman": "#d5f0d5",
        "teks_baris": "#000000",
    },
    "gelap": {
        "latar": "#2b2d31", "teks": "#e6e6e6",
        "header": "#16283f", "header_teks": "#ffffff", "header_sub": "#aab6c8",
        "kolom": "#3a3d42", "kolom_teks": "#f0f0f0",
        "tabel": "#1e1f22", "tabel_teks": "#e6e6e6", "judul_kolom": "#3a3d42",
        "pilih": "#3d6db5", "tombol": "#3f4248", "tombol_aktif": "#50545b",
        "ringkas": "#8ab4f8", "info": "#c4c4c4", "marka": "#9a9a9a",
        "terlambat": "#7a2f2f", "hariini": "#8a5a2b", "mendesak": "#7a6a1f", "aman": "#2f6b3a",
        "teks_baris": "#f5f5f5",
    },
}


# ---------------------------------------------------------------------------
# FUNCTION
# ---------------------------------------------------------------------------
def parse_tanggal(teks):
    """Mengubah teks 'dd-mm-yyyy' menjadi objek date. Mengembalikan None jika salah format."""
    try:
        return datetime.strptime(teks.strip(), FORMAT_TANGGAL).date()
    except ValueError:
        return None


def deteksi_tema():
    """Mengembalikan 'gelap' jika sistem memakai mode gelap, selain itu 'terang'."""
    try:
        if sys.platform == "darwin":                      # macOS
            hasil = subprocess.run(["defaults", "read", "-g", "AppleInterfaceStyle"],
                                   capture_output=True, text=True)
            return "gelap" if "Dark" in hasil.stdout else "terang"
        elif sys.platform.startswith("win"):              # Windows
            import winreg
            kunci = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
            nilai, _ = winreg.QueryValueEx(kunci, "AppsUseLightTheme")
            return "terang" if nilai == 1 else "gelap"
        else:                                             # Linux (GNOME)
            hasil = subprocess.run(["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
                                   capture_output=True, text=True)
            return "gelap" if "dark" in hasil.stdout.lower() else "terang"
    except Exception:
        return "terang"  # jika gagal mendeteksi, pakai tema terang


# ---------------------------------------------------------------------------
# CLASS DATA: satu tugas
# ---------------------------------------------------------------------------
class Tugas:
    """Menyimpan data satu tugas kuliah."""

    def __init__(self, nama, matkul, deadline):
        self.nama = nama
        self.matkul = matkul
        self.deadline = deadline  # objek date

    def sisa_hari(self):
        """Jumlah hari menuju deadline (negatif jika sudah lewat)."""
        return (self.deadline - date.today()).days

    def status(self):
        """Menentukan status tugas berdasarkan sisa hari (pengkondisian)."""
        sisa = self.sisa_hari()
        if sisa < 0:
            return "Terlambat"
        elif sisa == 0:
            return "Hari ini"
        elif sisa <= BATAS_MENDESAK:
            return "Mendesak"
        else:
            return "Aman"


# ---------------------------------------------------------------------------
# CLASS LOGIKA: antrean (queue) dan riwayat (stack)
# ---------------------------------------------------------------------------
class ManajerTugas:
    """Mengelola antrean tugas aktif (queue) dan riwayat tugas selesai (stack)."""

    def __init__(self):
        self.antrean = deque()  # QUEUE: masuk dari belakang, keluar dari depan
        self.riwayat = []       # STACK: masuk dan keluar dari ujung yang sama

    def tambah(self, tugas):
        """Menambah tugas. Mengembalikan 'prioritas' jika naik ke depan, 'biasa' jika tidak."""
        if tugas.status() == "Aman":
            self.antrean.append(tugas)  # enqueue di belakang
            return "biasa"

        # Tugas mendesak: sisipkan di antara tugas mendesak lain, deadline terdekat paling depan
        posisi = 0
        for item in self.antrean:       # perulangan mencari posisi sisip
            if item.status() == "Aman" or item.sisa_hari() > tugas.sisa_hari():
                break
            posisi += 1
        self.antrean.insert(posisi, tugas)
        return "prioritas"

    def selesaikan(self):
        """Mengerjakan tugas paling depan: dequeue dari antrean, push ke riwayat."""
        if not self.antrean:
            return None
        tugas = self.antrean.popleft()  # dequeue
        self.riwayat.append(tugas)      # push
        return tugas

    def kembalikan(self):
        """Mengembalikan tugas terakhir yang selesai: pop dari riwayat, taruh di depan antrean."""
        if not self.riwayat:
            return None
        tugas = self.riwayat.pop()      # pop
        self.antrean.appendleft(tugas)
        return tugas

    def hitung_status(self):
        """Menghitung jumlah tugas pada tiap status."""
        hitung = {"Terlambat": 0, "Hari ini": 0, "Mendesak": 0, "Aman": 0}
        for tugas in self.antrean:      # perulangan
            hitung[tugas.status()] += 1
        return hitung


# ---------------------------------------------------------------------------
# CLASS GUI
# ---------------------------------------------------------------------------
class AplikasiTugas:
    """Tampilan GUI Manajer Tugas Kuliah."""

    TAG_STATUS = {
        "Terlambat": "terlambat",
        "Hari ini": "hariini",
        "Mendesak": "mendesak",
        "Aman": "aman",
    }

    def __init__(self, root):
        self.root = root
        self.manajer = ManajerTugas()
        self.tema = deteksi_tema()  # ikuti tema sistem saat program dibuka

        root.title(f"Manajer Tugas Kuliah - {WATERMARK}")
        root.geometry("1000x600")
        root.minsize(900, 560)

        self.var_nama = tk.StringVar()
        self.var_matkul = tk.StringVar()
        self.var_deadline = tk.StringVar(value=self.deadline_default())
        self.var_info = tk.StringVar(value="Selamat datang! Tambahkan tugas pertamamu.")
        self.var_ringkas = tk.StringVar()

        ttk.Style().theme_use("clam")  # tema dasar yang warnanya bisa diatur penuh

        self.buat_header()
        self.buat_form()
        self.buat_konten()
        self.buat_tombol()
        self.buat_footer()
        self.terapkan_tema()
        self.refresh()

    # ----- tema -----
    def terapkan_tema(self):
        """Menerapkan palet warna sesuai self.tema ke semua komponen."""
        w = PALET[self.tema]
        style = ttk.Style()

        style.configure(".", background=w["latar"], foreground=w["teks"])
        style.configure("TFrame", background=w["latar"])
        style.configure("TLabelframe", background=w["latar"], bordercolor=w["marka"])
        style.configure("TLabelframe.Label", background=w["latar"], foreground=w["teks"])
        style.configure("TLabel", background=w["latar"], foreground=w["teks"])

        style.configure("Header.TFrame", background=w["header"])
        style.configure("Judul.TLabel", background=w["header"], foreground=w["header_teks"],
                        font=("Segoe UI", 18, "bold"))
        style.configure("Sub.TLabel", background=w["header"], foreground=w["header_sub"],
                        font=("Segoe UI", 10))
        style.configure("Ringkas.TLabel", foreground=w["ringkas"], font=("Segoe UI", 10, "bold"))
        style.configure("Info.TLabel", foreground=w["info"], font=("Segoe UI", 10))
        style.configure("Marka.TLabel", foreground=w["marka"], font=("Segoe UI", 9, "italic"))

        style.configure("TEntry", fieldbackground=w["kolom"], foreground=w["kolom_teks"],
                        insertcolor=w["kolom_teks"], bordercolor=w["marka"])
        style.configure("TButton", background=w["tombol"], foreground=w["teks"],
                        bordercolor=w["marka"], padding=6)
        style.map("TButton", background=[("active", w["tombol_aktif"])])

        style.configure("Treeview", background=w["tabel"], fieldbackground=w["tabel"],
                        foreground=w["tabel_teks"], rowheight=26, bordercolor=w["marka"])
        style.configure("Treeview.Heading", background=w["judul_kolom"], foreground=w["teks"],
                        font=("Segoe UI", 10, "bold"), bordercolor=w["marka"])
        style.map("Treeview", background=[("selected", w["pilih"])],
                  foreground=[("selected", "#ffffff")])
        style.configure("Vertical.TScrollbar", background=w["tombol"], troughcolor=w["latar"],
                        bordercolor=w["latar"], arrowcolor=w["teks"])

        # Warna baris tabel per status (tulisan ikut diatur agar selalu terbaca)
        for status, tag in self.TAG_STATUS.items():       # perulangan
            self.tabel.tag_configure(tag, background=w[tag], foreground=w["teks_baris"])

        # Komponen tk biasa (bukan ttk) diatur langsung
        self.root.configure(bg=w["latar"])
        self.list_riwayat.configure(bg=w["tabel"], fg=w["tabel_teks"],
                                    selectbackground=w["pilih"], selectforeground="#ffffff")

    def ganti_tema(self):
        """Berpindah antara tema terang dan gelap."""
        if self.tema == "terang":
            self.tema = "gelap"
        else:
            self.tema = "terang"
        self.terapkan_tema()
        self.set_info(f"Tema diganti ke mode {self.tema}.")

    # ----- pembuatan tampilan -----
    def buat_header(self):
        header = ttk.Frame(self.root, style="Header.TFrame")
        header.pack(fill="x")
        ttk.Label(header, text="Manajer Tugas Kuliah", style="Judul.TLabel").pack(
            anchor="w", padx=16, pady=(10, 0))
        ttk.Label(header, text="Antrean tugas (queue) dan riwayat selesai (stack)",
                  style="Sub.TLabel").pack(anchor="w", padx=16, pady=(0, 10))

    def buat_form(self):
        form = ttk.LabelFrame(self.root, text="Tambah Tugas")
        form.pack(fill="x", padx=12, pady=(10, 4))
        form.columnconfigure(1, weight=3)
        form.columnconfigure(3, weight=2)

        ttk.Label(form, text="Nama tugas:").grid(row=0, column=0, padx=(10, 4), pady=8, sticky="e")
        entry_nama = ttk.Entry(form, textvariable=self.var_nama)
        entry_nama.grid(row=0, column=1, padx=4, pady=8, sticky="ew")

        ttk.Label(form, text="Mata kuliah:").grid(row=0, column=2, padx=(10, 4), pady=8, sticky="e")
        entry_matkul = ttk.Entry(form, textvariable=self.var_matkul)
        entry_matkul.grid(row=0, column=3, padx=4, pady=8, sticky="ew")

        ttk.Label(form, text="Deadline (dd-mm-yyyy):").grid(row=0, column=4, padx=(10, 4), pady=8, sticky="e")
        entry_deadline = ttk.Entry(form, textvariable=self.var_deadline, width=12)
        entry_deadline.grid(row=0, column=5, padx=4, pady=8)

        ttk.Button(form, text="Tambah", command=self.tambah_tugas).grid(row=0, column=6, padx=10, pady=8)

        # Tekan Enter di kolom isian = klik tombol Tambah
        for entry in (entry_nama, entry_matkul, entry_deadline):
            entry.bind("<Return>", lambda event: self.tambah_tugas())
        entry_nama.focus()

    def buat_konten(self):
        konten = ttk.Frame(self.root)
        konten.pack(fill="both", expand=True, padx=12, pady=4)
        konten.columnconfigure(0, weight=5)
        konten.columnconfigure(1, weight=3)
        konten.rowconfigure(0, weight=1)

        # Kiri: tabel antrean (queue)
        kiri = ttk.LabelFrame(konten, text="Antrean Tugas (Queue - paling atas dikerjakan dulu)")
        kiri.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        kiri.rowconfigure(0, weight=1)
        kiri.columnconfigure(0, weight=1)

        kolom = ("no", "nama", "matkul", "deadline", "status")
        self.tabel = ttk.Treeview(kiri, columns=kolom, show="headings", height=10)
        judul = {"no": "No", "nama": "Tugas", "matkul": "Mata Kuliah",
                 "deadline": "Deadline", "status": "Status"}
        lebar = {"no": 36, "nama": 210, "matkul": 160, "deadline": 90, "status": 85}
        for k in kolom:                 # perulangan membuat kolom
            self.tabel.heading(k, text=judul[k])
            self.tabel.column(k, width=lebar[k], stretch=k in ("nama", "matkul"),
                              anchor="center" if k in ("no", "deadline", "status") else "w")

        scroll = ttk.Scrollbar(kiri, orient="vertical", command=self.tabel.yview)
        self.tabel.configure(yscrollcommand=scroll.set)
        self.tabel.grid(row=0, column=0, sticky="nsew", padx=(6, 0), pady=6)
        scroll.grid(row=0, column=1, sticky="ns", pady=6, padx=(0, 6))

        # Kanan: daftar riwayat (stack)
        kanan = ttk.LabelFrame(konten, text="Riwayat Selesai (Stack - terakhir selesai di atas)")
        kanan.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        kanan.rowconfigure(0, weight=1)
        kanan.columnconfigure(0, weight=1)

        self.list_riwayat = tk.Listbox(kanan, height=10, font=("Segoe UI", 10), activestyle="none",
                                       highlightthickness=0, relief="flat")
        scroll2 = ttk.Scrollbar(kanan, orient="vertical", command=self.list_riwayat.yview)
        self.list_riwayat.configure(yscrollcommand=scroll2.set)
        self.list_riwayat.grid(row=0, column=0, sticky="nsew", padx=(6, 0), pady=6)
        scroll2.grid(row=0, column=1, sticky="ns", pady=6, padx=(0, 6))

    def buat_tombol(self):
        bar = ttk.Frame(self.root)
        bar.pack(fill="x", padx=12, pady=(4, 2))
        ttk.Button(bar, text="Selesaikan Tugas Terdepan", command=self.selesaikan_tugas).pack(side="left", padx=(0, 8))
        ttk.Button(bar, text="Kembalikan Tugas Terakhir", command=self.kembalikan_tugas).pack(side="left", padx=(0, 8))
        ttk.Button(bar, text="Ganti Tema", command=self.ganti_tema).pack(side="left")
        ttk.Label(bar, textvariable=self.var_ringkas, style="Ringkas.TLabel").pack(side="right")

    def buat_footer(self):
        footer = ttk.Frame(self.root)
        footer.pack(fill="x", padx=12, pady=(2, 8))
        ttk.Label(footer, textvariable=self.var_info, anchor="w", style="Info.TLabel").pack(side="left")
        ttk.Label(footer, text=WATERMARK, style="Marka.TLabel").pack(side="right")

    # ----- fungsi bantu -----
    @staticmethod
    def deadline_default():
        """Deadline awal di form: 7 hari dari hari ini."""
        return (date.today() + timedelta(days=7)).strftime(FORMAT_TANGGAL)

    def set_info(self, pesan):
        self.var_info.set(pesan)

    # ----- aksi tombol -----
    def tambah_tugas(self):
        nama = self.var_nama.get().strip()
        matkul = self.var_matkul.get().strip()
        deadline = parse_tanggal(self.var_deadline.get())

        # Pengkondisian: validasi input
        if nama == "" or matkul == "":
            messagebox.showwarning("Input belum lengkap", "Nama tugas dan mata kuliah wajib diisi.")
            return
        if deadline is None:
            messagebox.showerror("Format deadline salah",
                                 "Tulis deadline dengan format dd-mm-yyyy, misalnya 05-12-2026.")
            return

        hasil = self.manajer.tambah(Tugas(nama, matkul, deadline))

        # Pengkondisian: pesan berbeda untuk tugas biasa dan tugas mendesak
        if hasil == "prioritas":
            self.set_info(f"'{nama}' mendesak, jadi naik ke depan antrean.")
        else:
            self.set_info(f"'{nama}' masuk di belakang antrean.")

        self.var_nama.set("")
        self.var_matkul.set("")
        self.var_deadline.set(self.deadline_default())
        self.refresh()

    def selesaikan_tugas(self):
        tugas = self.manajer.selesaikan()
        if tugas is None:
            messagebox.showinfo("Antrean kosong", "Tidak ada tugas yang bisa diselesaikan.")
            return
        self.set_info(f"'{tugas.nama}' selesai dan masuk ke riwayat.")
        self.refresh()

    def kembalikan_tugas(self):
        tugas = self.manajer.kembalikan()
        if tugas is None:
            messagebox.showinfo("Riwayat kosong", "Belum ada tugas selesai yang bisa dikembalikan.")
            return
        self.set_info(f"'{tugas.nama}' dikembalikan ke depan antrean.")
        self.refresh()

    # ----- memperbarui tampilan -----
    def refresh(self):
        # Kosongkan tabel, lalu isi ulang dari antrean (perulangan)
        for baris in self.tabel.get_children():
            self.tabel.delete(baris)
        nomor = 1
        for tugas in self.manajer.antrean:
            status = tugas.status()
            self.tabel.insert("", "end",
                              values=(nomor, tugas.nama, tugas.matkul,
                                      tugas.deadline.strftime(FORMAT_TANGGAL), status),
                              tags=(self.TAG_STATUS[status],))
            nomor += 1

        # Isi riwayat dari yang paling baru selesai (puncak stack)
        self.list_riwayat.delete(0, tk.END)
        for urutan, tugas in enumerate(reversed(self.manajer.riwayat)):
            teks = f"{tugas.nama} ({tugas.matkul})"
            if urutan == 0:
                teks = "[teratas] " + teks
            self.list_riwayat.insert(tk.END, teks)

        # Ringkasan jumlah tugas
        hitung = self.manajer.hitung_status()
        self.var_ringkas.set(
            f"Antrean: {len(self.manajer.antrean)}  |  Selesai: {len(self.manajer.riwayat)}  |  "
            f"Terlambat: {hitung['Terlambat']}  |  Mendesak: {hitung['Hari ini'] + hitung['Mendesak']}"
        )


def main():
    root = tk.Tk()
    AplikasiTugas(root)
    root.mainloop()


if __name__ == "__main__":
    main()