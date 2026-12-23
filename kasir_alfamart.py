import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime

DB_NAME = "kasir_minimarket.db"
NAMA_TOKO = "MINIMARKET CERIA"
WARNA_MERAH = "#d71920"
WARNA_KUNING = "#ffd500"
WARNA_GELAP = "#242424"
WARNA_LATAR = "#f3f4f6"

def rupiah(angka):
    return "Rp " + f"{int(angka):,}".replace(",", ".")

def koneksi_db():
    return sqlite3.connect(DB_NAME)

def siapkan_database():
    with koneksi_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS produk (
                kode TEXT PRIMARY KEY,
                nama TEXT NOT NULL,
                harga INTEGER NOT NULL,
                stok INTEGER NOT NULL DEFAULT 0
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS transaksi (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tanggal TEXT NOT NULL,
                total INTEGER NOT NULL,
                bayar INTEGER NOT NULL,
                kembalian INTEGER NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS detail_transaksi (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaksi_id INTEGER NOT NULL,
                kode_produk TEXT NOT NULL,
                nama_produk TEXT NOT NULL,
                harga INTEGER NOT NULL,
                jumlah INTEGER NOT NULL,
                subtotal INTEGER NOT NULL
            )
        """)
        jumlah = db.execute("SELECT COUNT(*) FROM produk").fetchone()[0]
        if jumlah == 0:
            contoh = [
                ("899100210001", "Air Mineral 600 ml", 4000, 40),
                ("899100210002", "Mi Instan Goreng", 3500, 50),
                ("899100210003", "Susu UHT 250 ml", 6000, 30),
                ("899100210004", "Roti Cokelat", 7000, 20),
                ("899100210005", "Biskuit", 8500, 25),
                ("899100210006", "Kopi Sachet", 2000, 60),
                ("899100210007", "Teh Botol", 5000, 35),
                ("899100210008", "Gula 1 kg", 17000, 15),
            ]
            db.executemany(
                "INSERT INTO produk(kode,nama,harga,stok) VALUES(?,?,?,?)",
                contoh
            )

class AplikasiKasir:
    def __init__(self, root):
        self.root = root
        self.root.title("Aplikasi Kasir - " + NAMA_TOKO)
        self.root.geometry("1120x720")
        self.root.minsize(950, 620)
        self.root.configure(bg=WARNA_LATAR)
        self.keranjang = {}
        self.produk_aktif = None
        self.buat_tampilan()
        self.tampilkan_produk()
        self.perbarui_jam()

    def buat_tampilan(self):
        header = tk.Frame(self.root, bg=WARNA_MERAH, height=76)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="KASIR", bg=WARNA_MERAH, fg="white",
                 font=("Arial", 25, "bold")).pack(side="left", padx=22)
        tk.Label(header, text=NAMA_TOKO, bg=WARNA_MERAH, fg=WARNA_KUNING,
                 font=("Arial", 19, "bold")).pack(side="left", padx=12)
        self.label_jam = tk.Label(header, text="", bg=WARNA_MERAH, fg="white",
                                  font=("Arial", 10, "bold"))
        self.label_jam.pack(side="right", padx=22)

        bar = tk.Frame(self.root, bg=WARNA_KUNING, height=8)
        bar.pack(fill="x")

        konten = tk.Frame(self.root, bg=WARNA_LATAR, padx=16, pady=14)
        konten.pack(fill="both", expand=True)

        kiri = tk.Frame(konten, bg="white", padx=12, pady=12)
        kiri.pack(side="left", fill="both", expand=True, padx=(0, 10))
        kanan = tk.Frame(konten, bg="white", padx=12, pady=12, width=365)
        kanan.pack(side="right", fill="y")
        kanan.pack_propagate(False)

        tk.Label(kiri, text="DAFTAR PRODUK", bg="white", fg=WARNA_GELAP,
                 font=("Arial", 15, "bold")).pack(anchor="w", pady=(0, 10))

        cari_frame = tk.Frame(kiri, bg="white")
        cari_frame.pack(fill="x", pady=(0, 10))
        tk.Label(cari_frame, text="Cari kode/nama:", bg="white",
                 font=("Arial", 10)).pack(side="left")
        self.cari_var = tk.StringVar()
        self.cari_var.trace_add("write", lambda *_: self.tampilkan_produk())
        tk.Entry(cari_frame, textvariable=self.cari_var, font=("Arial", 10),
                 relief="solid", bd=1).pack(side="left", fill="x", expand=True, padx=8, ipady=5)

        kolom = ("kode", "nama", "harga", "stok")
        self.tabel_produk = ttk.Treeview(kiri, columns=kolom, show="headings", height=12)
        for col, judul, lebar in [
            ("kode", "KODE", 145), ("nama", "NAMA PRODUK", 230),
            ("harga", "HARGA", 115), ("stok", "STOK", 65)
        ]:
            self.tabel_produk.heading(col, text=judul)
            self.tabel_produk.column(col, width=lebar, anchor="w" if col == "nama" else "center")
        self.tabel_produk.pack(fill="both", expand=True)
        self.tabel_produk.bind("<<TreeviewSelect>>", self.pilih_produk)

        tambah = tk.Frame(kiri, bg="white")
        tambah.pack(fill="x", pady=12)
        tk.Label(tambah, text="Jumlah:", bg="white").pack(side="left")
        self.jumlah_var = tk.StringVar(value="1")
        tk.Spinbox(tambah, from_=1, to=99, width=5, textvariable=self.jumlah_var,
                   font=("Arial", 11)).pack(side="left", padx=8, ipady=3)
        tk.Button(tambah, text="＋ TAMBAH KE KERANJANG", command=self.tambah_keranjang,
                  bg=WARNA_MERAH, fg="white", activebackground="#b9151b",
                  font=("Arial", 10, "bold"), relief="flat", padx=12, pady=9).pack(side="left")

        tk.Label(kanan, text="KERANJANG BELANJA", bg="white", fg=WARNA_GELAP,
                 font=("Arial", 15, "bold")).pack(anchor="w", pady=(0, 10))
        self.tabel_keranjang = ttk.Treeview(
            kanan, columns=("nama", "jumlah", "subtotal"), show="headings", height=11
        )
        for col, judul, lebar in [
            ("nama", "PRODUK", 150), ("jumlah", "QTY", 42), ("subtotal", "SUBTOTAL", 125)
        ]:
            self.tabel_keranjang.heading(col, text=judul)
            self.tabel_keranjang.column(col, width=lebar, anchor="w" if col == "nama" else "center")
        self.tabel_keranjang.pack(fill="x")

        tk.Button(kanan, text="HAPUS BARANG TERPILIH", command=self.hapus_item,
                  bg="#666666", fg="white", relief="flat", pady=7).pack(fill="x", pady=8)

        garis = tk.Frame(kanan, bg="#dddddd", height=1)
        garis.pack(fill="x", pady=8)
        self.label_total = tk.Label(kanan, text="TOTAL: Rp 0", bg="white", fg=WARNA_MERAH,
                                    font=("Arial", 19, "bold"))
        self.label_total.pack(anchor="w", pady=5)

        tk.Label(kanan, text="Uang pembayaran (Rp)", bg="white",
                 font=("Arial", 10, "bold")).pack(anchor="w", pady=(10, 3))
        self.bayar_var = tk.StringVar()
        self.entry_bayar = tk.Entry(kanan, textvariable=self.bayar_var,
                                    font=("Arial", 13), relief="solid", bd=1)
        self.entry_bayar.pack(fill="x", ipady=7)
        self.label_kembalian = tk.Label(kanan, text="Kembalian: Rp 0", bg="white",
                                        fg="#16803c", font=("Arial", 12, "bold"))
        self.label_kembalian.pack(anchor="w", pady=10)

        tombol = tk.Frame(kanan, bg="white")
        tombol.pack(fill="x", side="bottom")
        tk.Button(tombol, text="HITUNG KEMBALIAN", command=self.hitung_kembalian,
                  bg=WARNA_KUNING, fg=WARNA_GELAP, font=("Arial", 10, "bold"),
                  relief="flat", pady=10).pack(fill="x", pady=3)
        tk.Button(tombol, text="PROSES & CETAK STRUK", command=self.proses_transaksi,
                  bg=WARNA_MERAH, fg="white", font=("Arial", 11, "bold"),
                  relief="flat", pady=12).pack(fill="x", pady=3)
        tk.Button(tombol, text="KOSONGKAN KERANJANG", command=self.kosongkan,
                  bg="#333333", fg="white", relief="flat", pady=8).pack(fill="x", pady=3)

        footer = tk.Label(self.root, text="Aplikasi latihan kasir Python • Data tersimpan di SQLite",
                          bg=WARNA_GELAP, fg="white", font=("Arial", 9), pady=7)
        footer.pack(fill="x", side="bottom")

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview.Heading", font=("Arial", 9, "bold"),
                        background=WARNA_KUNING, foreground=WARNA_GELAP)
        style.configure("Treeview", rowheight=28, font=("Arial", 9))

    def perbarui_jam(self):
        self.label_jam.config(text=datetime.now().strftime("%d-%m-%Y  %H:%M:%S"))
        self.root.after(1000, self.perbarui_jam)

    def tampilkan_produk(self):
        for item in self.tabel_produk.get_children():
            self.tabel_produk.delete(item)
        kata = f"%{self.cari_var.get()}%"
        with koneksi_db() as db:
            data = db.execute(
                "SELECT kode,nama,harga,stok FROM produk WHERE kode LIKE ? OR nama LIKE ? ORDER BY nama",
                (kata, kata)
            ).fetchall()
        for kode, nama, harga, stok in data:
            self.tabel_produk.insert("", "end", values=(kode, nama, rupiah(harga), stok))

    def pilih_produk(self, _event=None):
        pilihan = self.tabel_produk.selection()
        if pilihan:
            self.produk_aktif = self.tabel_produk.item(pilihan[0], "values")

    def tambah_keranjang(self):
        if not self.produk_aktif:
            messagebox.showwarning("Pilih produk", "Pilih produk dari daftar terlebih dahulu.")
            return
        try:
            jumlah = int(self.jumlah_var.get())
            if jumlah < 1:
                raise ValueError
        except ValueError:
            messagebox.showerror("Jumlah tidak valid", "Jumlah harus berupa angka minimal 1.")
            return

        kode, nama, harga_teks, stok_teks = self.produk_aktif
        harga = int(harga_teks.replace("Rp ", "").replace(".", ""))
        stok = int(stok_teks)
        jumlah_lama = self.keranjang.get(kode, {}).get("jumlah", 0)
        if jumlah_lama + jumlah > stok:
            messagebox.showwarning("Stok tidak cukup", f"Stok {nama} hanya {stok}.")
            return
        if kode not in self.keranjang:
            self.keranjang[kode] = {"nama": nama, "harga": harga, "jumlah": 0}
        self.keranjang[kode]["jumlah"] += jumlah
        self.perbarui_keranjang()

    def total_belanja(self):
        return sum(x["harga"] * x["jumlah"] for x in self.keranjang.values())

    def perbarui_keranjang(self):
        for item in self.tabel_keranjang.get_children():
            self.tabel_keranjang.delete(item)
        for kode, item in self.keranjang.items():
            subtotal = item["harga"] * item["jumlah"]
            self.tabel_keranjang.insert("", "end", iid=kode,
                values=(item["nama"], item["jumlah"], rupiah(subtotal)))
        self.label_total.config(text="TOTAL: " + rupiah(self.total_belanja()))
        self.label_kembalian.config(text="Kembalian: Rp 0")

    def hapus_item(self):
        pilihan = self.tabel_keranjang.selection()
        if not pilihan:
            messagebox.showinfo("Informasi", "Pilih barang di keranjang yang ingin dihapus.")
            return
        for kode in pilihan:
            self.keranjang.pop(kode, None)
        self.perbarui_keranjang()

    def hitung_kembalian(self):
        if not self.keranjang:
            messagebox.showwarning("Keranjang kosong", "Tambahkan barang terlebih dahulu.")
            return
        try:
            bayar = int(self.bayar_var.get().replace(".", "").replace(",", "").strip())
            if bayar < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Pembayaran tidak valid", "Masukkan pembayaran berupa angka.")
            return
        total = self.total_belanja()
        if bayar < total:
            self.label_kembalian.config(text="Uang kurang: " + rupiah(total - bayar), fg=WARNA_MERAH)
        else:
            self.label_kembalian.config(text="Kembalian: " + rupiah(bayar - total), fg="#16803c")

    def proses_transaksi(self):
        if not self.keranjang:
            messagebox.showwarning("Keranjang kosong", "Belum ada barang untuk dibayar.")
            return
        try:
            bayar = int(self.bayar_var.get().replace(".", "").replace(",", "").strip())
        except ValueError:
            messagebox.showerror("Pembayaran tidak valid", "Masukkan jumlah pembayaran berupa angka.")
            return
        total = self.total_belanja()
        if bayar < total:
            messagebox.showwarning("Pembayaran kurang", "Uang pembayaran belum mencukupi.")
            return

        kembalian = bayar - total
        tanggal = datetime.now()
        with koneksi_db() as db:
            for kode, item in self.keranjang.items():
                stok = db.execute("SELECT stok FROM produk WHERE kode=?", (kode,)).fetchone()
                if not stok or stok[0] < item["jumlah"]:
                    messagebox.showerror("Stok berubah", f"Stok {item['nama']} tidak mencukupi.")
                    return
            cur = db.execute(
                "INSERT INTO transaksi(tanggal,total,bayar,kembalian) VALUES(?,?,?,?)",
                (tanggal.strftime("%Y-%m-%d %H:%M:%S"), total, bayar, kembalian)
            )
            transaksi_id = cur.lastrowid
            for kode, item in self.keranjang.items():
                subtotal = item["harga"] * item["jumlah"]
                db.execute(
                    """INSERT INTO detail_transaksi
                    (transaksi_id,kode_produk,nama_produk,harga,jumlah,subtotal)
                    VALUES(?,?,?,?,?,?)""",
                    (transaksi_id, kode, item["nama"], item["harga"], item["jumlah"], subtotal)
                )
                db.execute("UPDATE produk SET stok=stok-? WHERE kode=?", (item["jumlah"], kode))

        self.simpan_struk(transaksi_id, tanggal, total, bayar, kembalian)
        messagebox.showinfo("Transaksi berhasil",
                            f"Transaksi #{transaksi_id} berhasil.\nKembalian: {rupiah(kembalian)}\nStruk disimpan.")
        self.keranjang.clear()
        self.bayar_var.set("")
        self.perbarui_keranjang()
        self.tampilkan_produk()

    def simpan_struk(self, transaksi_id, tanggal, total, bayar, kembalian):
        baris = [
            "=" * 38, f"       {NAMA_TOKO}", "       STRUK PEMBELIAN",
            "=" * 38, f"No. Transaksi : {transaksi_id}",
            f"Tanggal      : {tanggal.strftime('%d-%m-%Y %H:%M:%S')}",
            "-" * 38
        ]
        for item in self.keranjang.values():
            baris.append(item["nama"][:22])
            baris.append(f"  {item['jumlah']} x {rupiah(item['harga'])} = {rupiah(item['harga'] * item['jumlah'])}")
        baris += [
            "-" * 38, f"TOTAL       : {rupiah(total)}",
            f"TUNAI       : {rupiah(bayar)}",
            f"KEMBALIAN   : {rupiah(kembalian)}",
            "=" * 38, "   Terima kasih telah berbelanja!",
            "       Simpan struk ini.", "=" * 38
        ]
        nama_file = f"struk_{transaksi_id}.txt"
        with open(nama_file, "w", encoding="utf-8") as file:
            file.write("\n".join(baris))

    def kosongkan(self):
        if self.keranjang and not messagebox.askyesno("Konfirmasi", "Kosongkan semua barang di keranjang?"):
            return
        self.keranjang.clear()
        self.bayar_var.set("")
        self.perbarui_keranjang()

if __name__ == "__main__":
    siapkan_database()
    root = tk.Tk()
    app = AplikasiKasir(root)
    root.mainloop()
