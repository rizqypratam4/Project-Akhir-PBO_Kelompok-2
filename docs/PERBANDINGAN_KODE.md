# Perbandingan Kode Milestone 3: Sebelum dan Sesudah Revisi

Dokumen ini membandingkan kode Milestone 3 **saat ini** (commit `422320d`, cabang `main`) dengan kode **revisi** (cabang `Revisi-Final`).

## 0. Ringkasan perubahan

| # | Perubahan | Berkas | Prinsip |
|---|---|---|---|
| 1 | Jabatan dibatasi lima jabatan IT; jabatan umum (petani, peternak, dll.) ditolak | `karyawan.py`, `main.py` | Karyawan menjaga aturan datanya sendiri (SRP, enkapsulasi) |
| 2 | Status presensi di GUI diketik, bukan dropdown; divalidasi oleh aturan Presensi | `index.html` | SRP: aturan kehadiran satu tempat; GUI meniru `Presensi.validasi()` |
| 3 | Validasi GUI disamakan dengan Python (jabatan, nilai negatif); perbaikan bug dan keamanan | `index.html` | Konsistensi perilaku GUI dan kode |
| 4 | Workflow GitHub Actions: cek sinkron GUI-Python dan publikasi GUI | `.github/` | - |

Daftar jabatan yang diterima: **Software Engineer, UI/UX Designer, Cybersecurity Analyst, Data Analyst, IT Support** (ejaan "analys" pada permintaan ditulis "Analyst").

## 1. Kode Milestone 3 saat ini (sebelum revisi)

Sumber: `git show 422320d:<berkas>`. Kode ini sudah memuat refactoring SRP/DIP (Presensi memvalidasi sendiri, pembuat slip disuntikkan, `Karyawan.normalisasi_id`).

### 1.1 `karyawan.py`

```python
from abc import ABC, abstractmethod

from presensi import HARI_KERJA  # aturan hari kerja satu sumber: presensi.py


class Karyawan(ABC):
    """Kontrak karyawan: subclass hanya perlu mengisi dua method abstrak (OCP)."""

    def __init__(self, id_karyawan, nama, jabatan, tanggal_masuk):
        id_bersih = self.normalisasi_id(id_karyawan or "")
        if not id_bersih or not nama or not nama.strip():
            raise ValueError("ID dan nama tidak boleh kosong.")
        self._id_karyawan = id_bersih
        self._nama = nama
        self._jabatan = jabatan
        self._tanggal_masuk = tanggal_masuk
        self._aktif = True

    @staticmethod
    def normalisasi_id(teks):
        """Satu-satunya tempat normalisasi ID (dipakai konstruktor dan manajer)."""
        return teks.replace(".", "").replace(" ", "").upper()

    @property
    def id_karyawan(self):
        return self._id_karyawan

    @property
    def nama(self):
        return self._nama

    @property
    def jabatan(self):
        return self._jabatan

    @property
    def tanggal_masuk(self):
        return self._tanggal_masuk

    @property
    def aktif(self):
        return self._aktif

    def nonaktifkan(self):
        self._aktif = False

    @abstractmethod
    def hitung_gaji_kotor(self, presensi):
        pass

    @abstractmethod
    def get_jenis(self):
        pass


class KaryawanTetap(Karyawan):
    TARIF_LEMBUR = 20000

    def __init__(self, id_karyawan, nama, jabatan, tanggal_masuk, gaji_pokok, tunjangan):
        super().__init__(id_karyawan, nama, jabatan, tanggal_masuk)
        if gaji_pokok < 0 or tunjangan < 0:
            raise ValueError("Gaji pokok dan tunjangan tidak boleh negatif.")
        self._gaji_pokok = gaji_pokok
        self._tunjangan = tunjangan

    def get_jenis(self):
        return "Tetap"

    def hitung_gaji_kotor(self, presensi):
        lembur = presensi.jam_lembur * self.TARIF_LEMBUR
        potongan_alpha = self._gaji_pokok / HARI_KERJA * presensi.hari_alpha
        total = self._gaji_pokok + self._tunjangan + lembur - potongan_alpha
        return max(0, round(total))


class KaryawanHarian(Karyawan):
    TARIF_LEMBUR = 15000

    def __init__(self, id_karyawan, nama, jabatan, tanggal_masuk, upah_harian):
        super().__init__(id_karyawan, nama, jabatan, tanggal_masuk)
        if upah_harian < 0:
            raise ValueError("Upah harian tidak boleh negatif.")
        self._upah_harian = upah_harian

    def get_jenis(self):
        return "Harian"

    def hitung_gaji_kotor(self, presensi):
        upah = presensi.hari_hadir * self._upah_harian
        lembur = presensi.jam_lembur * self.TARIF_LEMBUR
        return round(upah + lembur)
```

### 1.2 `presensi.py`

```python
# Aturan kehadiran dipusatkan di sini (satu sumber kebenaran, SRP).
HARI_KERJA = 24                         # batas hari presensi per bulan
BATAS_LEMBUR = 72                       # jam lembur maksimal per bulan
STATUS_VALID = ("hadir", "izin", "alpha")


class Presensi:
    """Rekap presensi satu karyawan untuk satu bulan."""

    def __init__(self, id_karyawan, bulan, tahun):
        self.id_karyawan = id_karyawan
        self.bulan = bulan
        self.tahun = tahun
        self._catatan = {}  # tanggal -> (status, jam_lembur)

    @staticmethod
    def normalisasi_status(teks):
        return teks.replace(".", "").replace(" ", "").lower()

    def validasi(self, tanggal, status, jam_lembur):
        """Periksa semua aturan kehadiran; ValueError bila ada yang dilanggar."""
        if status not in STATUS_VALID:
            raise ValueError("Status harus 'hadir', 'izin', atau 'alpha'.")
        if jam_lembur < 0:
            raise ValueError("Jam lembur tidak boleh negatif.")
        if status != "hadir" and jam_lembur > 0:
            raise ValueError("Lembur hanya boleh untuk status hadir.")
        if self.total_hari >= HARI_KERJA:
            raise ValueError(f"Total hari presensi sudah mencapai {HARI_KERJA} hari.")
        if self.jam_lembur + jam_lembur > BATAS_LEMBUR:
            raise ValueError(f"Total lembur melebihi {BATAS_LEMBUR} jam per bulan.")
        if tanggal in self._catatan:
            raise ValueError(f"Presensi tanggal {tanggal} sudah tercatat.")

    def catat(self, tanggal, status, jam_lembur=0.0):
        status = self.normalisasi_status(status)
        self.validasi(tanggal, status, jam_lembur)  # aturan ada di Presensi
        self._catatan[tanggal] = (status, jam_lembur)

    def _hitung(self, status):
        return sum(1 for s, _ in self._catatan.values() if s == status)

    @property
    def hari_hadir(self):
        return self._hitung("hadir")

    @property
    def hari_izin(self):
        return self._hitung("izin")

    @property
    def hari_alpha(self):
        return self._hitung("alpha")

    @property
    def jam_lembur(self):
        return sum(lembur for _, lembur in self._catatan.values())

    @property
    def total_hari(self):
        return len(self._catatan)

    def __str__(self):
        return (f"Presensi {self.id_karyawan} ({self.bulan:02d}/{self.tahun}): "
                f"Hadir={self.hari_hadir}, Izin={self.hari_izin}, "
                f"Alpha={self.hari_alpha}, Lembur={self.jam_lembur} jam")
```

### 1.3 `slip_gaji.py`

```python
TARIF_BPJS_PERSEN = 3

NAMA_BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni",
              "Juli", "Agustus", "September", "Oktober", "November", "Desember"]


def format_rupiah(nilai):
    return "Rp" + f"{nilai:,}".replace(",", ".")


class SlipGaji:
    def __init__(self, kode, karyawan, presensi, bulan, tahun):
        self._kode = kode
        self._karyawan = karyawan
        self._presensi = presensi
        self._bulan = bulan
        self._tahun = tahun

        self._gaji_kotor = karyawan.hitung_gaji_kotor(presensi)
        # pembulatan setengah ke atas, dihitung dengan bilangan bulat
        self._potongan_bpjs = (self._gaji_kotor * TARIF_BPJS_PERSEN + 50) // 100
        self._gaji_bersih = self._gaji_kotor - self._potongan_bpjs

    @property
    def kode(self):
        return self._kode

    @property
    def karyawan(self):
        return self._karyawan

    @property
    def gaji_kotor(self):
        return self._gaji_kotor

    @property
    def potongan_bpjs(self):
        return self._potongan_bpjs

    @property
    def gaji_bersih(self):
        return self._gaji_bersih

    def cetak_slip(self):
        k, p = self._karyawan, self._presensi
        garis = "=" * 45
        print(garis)
        print("SLIP GAJI KARYAWAN".center(45))
        print(garis)
        print(f"Kode Slip   : {self._kode}")
        print(f"Periode     : {NAMA_BULAN[self._bulan - 1]} {self._tahun}")
        print(f"ID Karyawan : {k.id_karyawan}")
        print(f"Nama        : {k.nama}")
        print(f"Jabatan     : {k.jabatan}")
        print(f"Jenis       : {k.get_jenis()}")
        print("-" * 45)
        print(f"Hari Hadir  : {p.hari_hadir} hari")
        print(f"Hari Izin   : {p.hari_izin} hari")
        print(f"Hari Alpha  : {p.hari_alpha} hari")
        print(f"Jam Lembur  : {p.jam_lembur} jam")
        print("-" * 45)
        print(f"Gaji Kotor  : {format_rupiah(self._gaji_kotor)}")
        print(f"Pot. BPJS   : {format_rupiah(self._potongan_bpjs)}")
        print("-" * 45)
        print(f"Gaji Bersih : {format_rupiah(self._gaji_bersih)}")
        print(garis)
```

### 1.4 `manajer.py`

```python
from datetime import datetime

from karyawan import Karyawan
from presensi import Presensi
from slip_gaji import SlipGaji, format_rupiah


def cek_periode(bulan, tahun):
    if not 1 <= bulan <= 12:
        raise ValueError("Bulan harus 1 sampai 12.")
    if tahun < 2000:
        raise ValueError("Tahun tidak valid.")


class ManajerPenggajian:
    def __init__(self, pembuat_slip=SlipGaji):
        # DIP: pembuat slip disuntikkan, manajer tidak terikat satu class slip konkret
        self._pembuat_slip = pembuat_slip
        self._karyawan = {}  # id -> Karyawan
        self._presensi = {}  # (id, bulan, tahun) -> Presensi
        self._slip = {}      # (id, bulan, tahun) -> SlipGaji

    # ---------- karyawan ----------
    def _get_karyawan(self, id_karyawan):
        id_bersih = Karyawan.normalisasi_id(id_karyawan)
        karyawan = self._karyawan.get(id_bersih)
        if karyawan is None:
            raise ValueError(f"Karyawan {id_bersih} tidak ditemukan.")
        return karyawan

    def tambah_karyawan(self, karyawan):
        if not isinstance(karyawan, Karyawan):
            raise TypeError("Objek harus turunan dari Karyawan.")
        id_bersih = karyawan.id_karyawan  # sudah dinormalisasi di konstruktor
        if id_bersih in self._karyawan:
            raise ValueError(f"ID {id_bersih} sudah dipakai.")
        self._karyawan[id_bersih] = karyawan

    def nonaktifkan_karyawan(self, id_karyawan):
        self._get_karyawan(id_karyawan).nonaktifkan()

    def tampilkan_karyawan(self):
        if not self._karyawan:
            print("Belum ada data karyawan.")
            return
        print(f"{'ID':<9}{'Nama':<20}{'Jabatan':<20}{'Jenis':<8}Status")
        print("-" * 64)
        for k in self._karyawan.values():
            status = "Aktif" if k.aktif else "Nonaktif"
            print(f"{k.id_karyawan:<9}{k.nama:<20}{k.jabatan:<20}{k.get_jenis():<8}{status}")

    # ---------- presensi ----------
    def catat_presensi(self, id_karyawan, tanggal, status, jam_lembur=0.0):
        karyawan = self._get_karyawan(id_karyawan)
        id_bersih = karyawan.id_karyawan
        if not karyawan.aktif:
            raise ValueError(f"Karyawan {id_bersih} sudah nonaktif.")

        tanggal_bersih = tanggal.replace(".", "").strip()
        try:
            tgl = datetime.strptime(tanggal_bersih, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Format tanggal harus YYYY-MM-DD.")

        kunci = (id_bersih, tgl.month, tgl.year)
        if kunci in self._slip:
            raise ValueError("Slip periode ini sudah dibuat, presensi tidak bisa diubah.")

        presensi = self._presensi.get(kunci)
        if presensi is None:
            presensi = Presensi(id_bersih, tgl.month, tgl.year)

        # aturan kehadiran dikerjakan Presensi (SRP)
        presensi.catat(tanggal_bersih, status, jam_lembur)
        self._presensi[kunci] = presensi

    def lihat_presensi(self, id_karyawan, bulan, tahun):
        cek_periode(bulan, tahun)
        return self._presensi.get((Karyawan.normalisasi_id(id_karyawan), bulan, tahun))

    # ---------- penggajian ----------
    def proses_gaji(self, bulan, tahun):
        cek_periode(bulan, tahun)
        hasil = {"dibuat": [], "sudah_ada": [], "tanpa_presensi": []}

        for k in self._karyawan.values():
            if not k.aktif:
                continue
            kunci = (k.id_karyawan, bulan, tahun)
            presensi = self._presensi.get(kunci)

            if kunci in self._slip:
                hasil["sudah_ada"].append(k.id_karyawan)
            elif presensi is None:
                hasil["tanpa_presensi"].append(k.id_karyawan)
            else:
                kode = f"SLP-{tahun}{bulan:02d}-{k.id_karyawan}"
                slip = self._pembuat_slip(kode, k, presensi, bulan, tahun)
                self._slip[kunci] = slip
                hasil["dibuat"].append(slip)
        return hasil

    def cetak_hasil_proses(self, hasil):
        print(f"Slip dibuat            : {len(hasil['dibuat'])}")
        print(f"Dilewati (sudah ada)   : {len(hasil['sudah_ada'])}")
        print(f"Belum ada presensi     : {len(hasil['tanpa_presensi'])}")
        for id_k in hasil["tanpa_presensi"]:
            print(f"  - {id_k} ({self._karyawan[id_k].nama})")

    def cetak_slip(self, id_karyawan, bulan, tahun):
        id_bersih = Karyawan.normalisasi_id(id_karyawan)
        slip = self._slip.get((id_bersih, bulan, tahun))
        if slip is None:
            raise ValueError(f"Slip {id_bersih} periode {bulan:02d}/{tahun} belum dibuat.")
        slip.cetak_slip()

    def cetak_laporan_periode(self, bulan, tahun):
        cek_periode(bulan, tahun)
        daftar = sorted(
            (s for (_, b, t), s in self._slip.items() if (b, t) == (bulan, tahun)),
            key=lambda s: s.karyawan.id_karyawan,
        )

        print("=" * 78)
        print(f"LAPORAN PENGGAJIAN {bulan:02d}/{tahun}")
        print("=" * 78)
        if not daftar:
            print("Belum ada slip gaji pada periode ini.")
            return

        print(f"{'ID':<9}{'Nama':<20}{'Jenis':<8}{'Gaji Kotor':>14}{'BPJS':>12}{'Gaji Bersih':>14}")
        print("-" * 78)
        for s in daftar:
            k = s.karyawan
            print(f"{k.id_karyawan:<9}{k.nama:<20}{k.get_jenis():<8}"
                  f"{format_rupiah(s.gaji_kotor):>14}"
                  f"{format_rupiah(s.potongan_bpjs):>12}"
                  f"{format_rupiah(s.gaji_bersih):>14}")
        print("-" * 78)
        print(f"Jumlah slip         : {len(daftar)}")
        print(f"Total gaji kotor    : {format_rupiah(sum(s.gaji_kotor for s in daftar))}")
        print(f"Total potongan BPJS : {format_rupiah(sum(s.potongan_bpjs for s in daftar))}")
        print(f"Total gaji bersih   : {format_rupiah(sum(s.gaji_bersih for s in daftar))}")
```

### 1.5 `main.py`

```python
import sys

from karyawan import KaryawanTetap, KaryawanHarian
from manajer import ManajerPenggajian


def isi_data_contoh(manajer):
    manajer.tambah_karyawan(KaryawanTetap("EMP-001", "Ahmad Rian", "Software Engineer", "2023-01-15", 7000000, 1000000))
    manajer.tambah_karyawan(KaryawanTetap("EMP-002", "Siti Aisyah", "Product Manager", "2022-05-10", 9000000, 1500000))
    manajer.tambah_karyawan(KaryawanHarian("EMP-003", "Budi Santoso", "UI/UX Designer", "2024-02-01", 200000))

    # EMP-001: 20 hari hadir (lembur 2 jam di dua hari pertama), 2 hari alpha
    for i in range(1, 21):
        lembur = 2.0 if i <= 2 else 0.0
        manajer.catat_presensi("EMP-001", f"2026-05-{i:02d}", "hadir", lembur)
    manajer.catat_presensi("EMP-001", "2026-05-21", "alpha")
    manajer.catat_presensi("EMP-001", "2026-05-22", "alpha")

    # EMP-002: 23 hari hadir
    for i in range(1, 24):
        manajer.catat_presensi("EMP-002", f"2026-05-{i:02d}", "hadir")


def input_periode():
    bulan = int(input("Bulan (1-12): "))
    tahun = int(input("Tahun       : "))
    return bulan, tahun


def menu_karyawan(manajer):
    while True:
        print("\n--- KELOLA KARYAWAN ---")
        print("1. Lihat semua karyawan")
        print("2. Tambah karyawan tetap")
        print("3. Tambah karyawan harian")
        print("4. Nonaktifkan karyawan")
        print("0. Kembali")
        pilihan = input("Pilih: ").strip()

        try:
            if pilihan == "1":
                manajer.tampilkan_karyawan()
            elif pilihan in ("2", "3"):
                id_k = input("ID Karyawan          : ")  # dinormalisasi oleh Karyawan
                nama = " ".join(input("Nama                 : ").replace(".", "").split()).title()
                jabatan = " ".join(input("Jabatan              : ").split()).title()
                tgl = input("Tgl masuk (YYYY-MM-DD): ").replace(".", "").strip()
                if pilihan == "2":
                    gaji = float(input("Gaji pokok           : "))
                    tunj = float(input("Tunjangan jabatan    : "))
                    manajer.tambah_karyawan(KaryawanTetap(id_k, nama, jabatan, tgl, gaji, tunj))
                else:
                    upah = float(input("Upah harian          : "))
                    manajer.tambah_karyawan(KaryawanHarian(id_k, nama, jabatan, tgl, upah))
                print(">> Karyawan berhasil ditambahkan.")
            elif pilihan == "4":
                manajer.nonaktifkan_karyawan(input("ID karyawan: ").strip())
                print(">> Karyawan dinonaktifkan.")
            elif pilihan == "0":
                return
            else:
                print(">> Pilihan tidak valid.")
        except ValueError as e:
            print(f">> Gagal: {e}")


def menu_presensi(manajer):
    while True:
        print("\n--- PRESENSI ---")
        print("1. Catat presensi harian")
        print("2. Lihat rekap presensi bulanan")
        print("0. Kembali")
        pilihan = input("Pilih: ").strip()

        try:
            if pilihan == "1":
                id_k = input("ID karyawan             : ").strip()
                tgl = input("Tanggal (YYYY-MM-DD)    : ").strip()
                status = input("Status (hadir/izin/alpha): ").strip()
                lembur = 0.0
                status_cek = status.replace(".", "").replace(" ", "").lower()
                if status_cek == "hadir":
                    lembur = float(input("Jam lembur (0 jika tidak ada): ") or 0)
                manajer.catat_presensi(id_k, tgl, status, lembur)
                print(">> Presensi dicatat.")
            elif pilihan == "2":
                id_k = input("ID karyawan: ").strip()
                bulan, tahun = input_periode()
                presensi = manajer.lihat_presensi(id_k, bulan, tahun)
                print(f">> {presensi}" if presensi else ">> Data presensi tidak ditemukan.")
            elif pilihan == "0":
                return
            else:
                print(">> Pilihan tidak valid.")
        except ValueError as e:
            print(f">> Gagal: {e}")


def menu_penggajian(manajer):
    while True:
        print("\n--- PENGGAJIAN ---")
        print("1. Proses gaji bulanan")
        print("2. Cetak slip gaji")
        print("3. Cetak laporan periode")
        print("0. Kembali")
        pilihan = input("Pilih: ").strip()

        try:
            if pilihan == "1":
                bulan, tahun = input_periode()
                print()
                manajer.cetak_hasil_proses(manajer.proses_gaji(bulan, tahun))
            elif pilihan == "2":
                id_k = input("ID karyawan: ").strip()
                bulan, tahun = input_periode()
                print()
                manajer.cetak_slip(id_k, bulan, tahun)
            elif pilihan == "3":
                bulan, tahun = input_periode()
                print()
                manajer.cetak_laporan_periode(bulan, tahun)
            elif pilihan == "0":
                return
            else:
                print(">> Pilihan tidak valid.")
        except ValueError as e:
            print(f">> Gagal: {e}")


def main():
    manajer = ManajerPenggajian()
    isi_data_contoh(manajer)

    while True:
        print("\n=== SISTEM PENGGAJIAN KARYAWAN ===")
        print("1. Kelola data karyawan")
        print("2. Kelola presensi")
        print("3. Penggajian & slip")
        print("0. Keluar")
        pilihan = input("Pilih: ").strip()

        if pilihan == "1":
            menu_karyawan(manajer)
        elif pilihan == "2":
            menu_presensi(manajer)
        elif pilihan == "3":
            menu_penggajian(manajer)
        elif pilihan == "0":
            print("Program selesai.")
            sys.exit(0)
        else:
            print("Pilihan tidak valid.")


if __name__ == "__main__":
    main()
```

### 1.6 `index.html` (GUI) - bagian yang relevan

Field jabatan dan status kehadiran (HTML):

```html
            <div class="form-group">
              <label>Jabatan</label>
              <input type="text" id="jabatanKaryawan" placeholder="Contoh: Data Analyst" required />
            </div>
...
            <div class="form-group">
              <label>Status Kehadiran</label>
              <select id="presensiStatus" onchange="toggleLembur()">
                <option value="hadir">Hadir</option>
                <option value="izin">Izin</option>
                <option value="alpha">Alpha</option>
              </select>
            </div>
```

Logika presensi di JavaScript (tidak memvalidasi status karena sebelumnya dropdown):

```javascript
    function catatPresensiLogic(idInput, tanggal, status, jamLembur) {
      const id = bersihkanId(idInput);
      const karyawan = daftarKaryawan[id];
      if (!karyawan) throw new Error(`Karyawan ${id} tidak ditemukan.`);
      if (!karyawan.aktif) throw new Error(`Karyawan ${id} sudah nonaktif.`);
      if (!tanggal) throw new Error("Tanggal wajib diisi.");

      const [tahunStr, bulanStr] = tanggal.split("-");
      const tahun = parseInt(tahunStr, 10);
      const bulan = parseInt(bulanStr, 10);
      const kunci = `${id}|${bulan}|${tahun}`;

      if (daftarSlip[kunci]) {
        throw new Error("Slip periode ini sudah dibuat, presensi tidak bisa diubah.");
      }

      if (status !== "hadir" && jamLembur > 0) {
        throw new Error("Lembur hanya boleh untuk status hadir.");
      }

      if (!daftarPresensi[kunci]) {
        daftarPresensi[kunci] = { id, bulan, tahun, catatan: {} };
      }

      const pres = daftarPresensi[kunci];
      if (pres.catatan[tanggal]) {
        throw new Error(`Presensi tanggal ${tanggal} sudah tercatat.`);
      }

      const rekapSaatIni = hitungRekapPresensi(pres);
      if (rekapSaatIni.totalHari >= HARI_KERJA) {
        throw new Error(`Total hari presensi sudah mencapai ${HARI_KERJA} hari.`);
      }
      if (rekapSaatIni.jamLembur + jamLembur > BATAS_LEMBUR) {
        throw new Error(`Total lembur melebihi ${BATAS_LEMBUR} jam per bulan.`);
      }

      pres.catatan[tanggal] = { status, lembur: jamLembur };
    }
```

## 2. Kode revisi

### 2.1 `karyawan.py` (lengkap)

```python
from abc import ABC, abstractmethod

from presensi import HARI_KERJA  # aturan hari kerja satu sumber: presensi.py

# Jabatan yang diterima sistem. Karyawan dengan jabatan lain (mis. petani,
# peternak) ditolak oleh konstruktor.
JABATAN_VALID = (
    "Software Engineer",
    "UI/UX Designer",
    "Cybersecurity Analyst",
    "Data Analyst",
    "IT Support",
)


class Karyawan(ABC):
    """Kontrak karyawan: subclass hanya perlu mengisi dua method abstrak (OCP)."""

    def __init__(self, id_karyawan, nama, jabatan, tanggal_masuk):
        id_bersih = self.normalisasi_id(id_karyawan or "")
        if not id_bersih or not nama or not nama.strip():
            raise ValueError("ID dan nama tidak boleh kosong.")
        self._id_karyawan = id_bersih
        self._nama = nama
        self._jabatan = self.normalisasi_jabatan(jabatan)
        self._tanggal_masuk = tanggal_masuk
        self._aktif = True

    @staticmethod
    def normalisasi_id(teks):
        """Satu-satunya tempat normalisasi ID (dipakai konstruktor dan manajer)."""
        return teks.replace(".", "").replace(" ", "").upper()

    @staticmethod
    def normalisasi_jabatan(teks):
        """Kembalikan penulisan baku jabatan; ValueError bila bukan jabatan yang diterima."""
        kunci = " ".join((teks or "").split()).lower()
        for jabatan in JABATAN_VALID:
            if jabatan.lower() == kunci:
                return jabatan
        raise ValueError("Jabatan tidak valid. Pilih salah satu: " + ", ".join(JABATAN_VALID) + ".")

    @property
    def id_karyawan(self):
        return self._id_karyawan

    @property
    def nama(self):
        return self._nama

    @property
    def jabatan(self):
        return self._jabatan

    @property
    def tanggal_masuk(self):
        return self._tanggal_masuk

    @property
    def aktif(self):
        return self._aktif

    def nonaktifkan(self):
        self._aktif = False

    @abstractmethod
    def hitung_gaji_kotor(self, presensi):
        pass

    @abstractmethod
    def get_jenis(self):
        pass


class KaryawanTetap(Karyawan):
    TARIF_LEMBUR = 20000

    def __init__(self, id_karyawan, nama, jabatan, tanggal_masuk, gaji_pokok, tunjangan):
        super().__init__(id_karyawan, nama, jabatan, tanggal_masuk)
        if gaji_pokok < 0 or tunjangan < 0:
            raise ValueError("Gaji pokok dan tunjangan tidak boleh negatif.")
        self._gaji_pokok = gaji_pokok
        self._tunjangan = tunjangan

    def get_jenis(self):
        return "Tetap"

    def hitung_gaji_kotor(self, presensi):
        lembur = presensi.jam_lembur * self.TARIF_LEMBUR
        potongan_alpha = self._gaji_pokok / HARI_KERJA * presensi.hari_alpha
        total = self._gaji_pokok + self._tunjangan + lembur - potongan_alpha
        return max(0, round(total))


class KaryawanHarian(Karyawan):
    TARIF_LEMBUR = 15000

    def __init__(self, id_karyawan, nama, jabatan, tanggal_masuk, upah_harian):
        super().__init__(id_karyawan, nama, jabatan, tanggal_masuk)
        if upah_harian < 0:
            raise ValueError("Upah harian tidak boleh negatif.")
        self._upah_harian = upah_harian

    def get_jenis(self):
        return "Harian"

    def hitung_gaji_kotor(self, presensi):
        upah = presensi.hari_hadir * self._upah_harian
        lembur = presensi.jam_lembur * self.TARIF_LEMBUR
        return round(upah + lembur)
```

### 2.2 GUI: status diketik dan validasi (`index.html`)

```html
              <label for="presensiStatus">Status Kehadiran</label>
              <input type="text" id="presensiStatus" placeholder="Ketik: hadir, izin, atau alpha"
                     autocomplete="off" oninput="toggleLembur()" required />
              <p class="hint">Diketik bebas (huruf besar/kecil, spasi, dan titik diabaikan). Isian lain ditolak.</p>
            </div>
```

```javascript

    // Padanan Presensi.validasi() di presensi.py: aturan kehadiran satu tempat (SRP),
    // urutan pemeriksaan sama dengan versi Python.
    function validasiPresensi(pres, tanggal, status, jamLembur) {
      if (!STATUS_VALID.includes(status)) {
        throw new Error("Status harus 'hadir', 'izin', atau 'alpha'.");
      }
      if (jamLembur < 0) throw new Error("Jam lembur tidak boleh negatif.");
      if (status !== "hadir" && jamLembur > 0) {
        throw new Error("Lembur hanya boleh untuk status hadir.");
      }
      const rekap = hitungRekapPresensi(pres);
      if (rekap.totalHari >= HARI_KERJA) {
        throw new Error(`Total hari presensi sudah mencapai ${HARI_KERJA} hari.`);
      }
      if (rekap.jamLembur + jamLembur > BATAS_LEMBUR) {
        throw new Error(`Total lembur melebihi ${BATAS_LEMBUR} jam per bulan.`);
      }
      if (pres.catatan[tanggal]) {
        throw new Error(`Presensi tanggal ${tanggal} sudah tercatat.`);
      }
    }

    let timerAlert = null;

    function tampilkanAlert(pesan, tipe = "success") {
      const box = document.getElementById("alertBox");
      box.textContent = pesan;
      box.className = `alert ${tipe === "error" ? "alert-error" : "alert-success"}`;
      box.style.display = "block";
      clearTimeout(timerAlert); // pesan baru tidak boleh dihapus oleh timer pesan lama
      timerAlert = setTimeout(() => { box.style.display = "none"; }, 4000);
    }
```

## 3. Perbandingan sebelum dan sesudah

### 3.1 Perilaku (hasil eksekusi nyata)

| Masukan jabatan | Sebelum | Sesudah |
|---|---|---|
| `Petani` | diterima | **ditolak** (ValueError) |
| `Peternak` | diterima | **ditolak** |
| `Product Manager` | diterima | **ditolak** (tidak ada dalam daftar) |
| `it support` | diterima apa adanya (`it support`) | diterima sebagai `IT Support` |
| `ui/ux DESIGNER` | `ui/ux DESIGNER` (di CLI jadi `Ui/Ux Designer` karena `.title()`) | `UI/UX Designer` |

| Status presensi di GUI | Sebelum | Sesudah |
|---|---|---|
| Cara isi | dropdown Hadir/Izin/Alpha | ketik bebas (`H.A.D.I.R`, `Izin`, `alpha`) |
| Status `sakit`/`cuti` | tidak bisa dimasukkan (dropdown), tetapi JS tidak memvalidasi | ditolak: `Status harus 'hadir', 'izin', atau 'alpha'.` |
| Presensi gagal di periode baru | pada kasus tertentu (mis. lembur > 72 jam di presensi pertama periode) meninggalkan catatan kosong sehingga Proses Gaji membuat slip dengan 0 hari | tidak ada catatan tersimpan |
| Nama berisi HTML | dieksekusi (XSS) lewat `innerHTML` | ditampilkan sebagai teks |

### 3.2 Cek sinkron GUI dan Python

`.github/scripts/cek_sinkron_gui.py` membandingkan konstanta di `index.html` (hari kerja, batas lembur, BPJS, tarif lembur, status, jabatan) dengan kode Python; semuanya sama pada revisi. Pengujian fungsional dilakukan sendiri oleh tim.

### 3.3 Diff Python (`git diff 422320d..Revisi-Final`)

```diff
diff --git a/karyawan.py b/karyawan.py
index 8e570e0..da9c53c 100644
--- a/karyawan.py
+++ b/karyawan.py
@@ -2,6 +2,16 @@ from abc import ABC, abstractmethod
 
 from presensi import HARI_KERJA  # aturan hari kerja satu sumber: presensi.py
 
+# Jabatan yang diterima sistem. Karyawan dengan jabatan lain (mis. petani,
+# peternak) ditolak oleh konstruktor.
+JABATAN_VALID = (
+    "Software Engineer",
+    "UI/UX Designer",
+    "Cybersecurity Analyst",
+    "Data Analyst",
+    "IT Support",
+)
+
 
 class Karyawan(ABC):
     """Kontrak karyawan: subclass hanya perlu mengisi dua method abstrak (OCP)."""
@@ -12,7 +22,7 @@ class Karyawan(ABC):
             raise ValueError("ID dan nama tidak boleh kosong.")
         self._id_karyawan = id_bersih
         self._nama = nama
-        self._jabatan = jabatan
+        self._jabatan = self.normalisasi_jabatan(jabatan)
         self._tanggal_masuk = tanggal_masuk
         self._aktif = True
 
@@ -21,6 +31,15 @@ class Karyawan(ABC):
         """Satu-satunya tempat normalisasi ID (dipakai konstruktor dan manajer)."""
         return teks.replace(".", "").replace(" ", "").upper()
 
+    @staticmethod
+    def normalisasi_jabatan(teks):
+        """Kembalikan penulisan baku jabatan; ValueError bila bukan jabatan yang diterima."""
+        kunci = " ".join((teks or "").split()).lower()
+        for jabatan in JABATAN_VALID:
+            if jabatan.lower() == kunci:
+                return jabatan
+        raise ValueError("Jabatan tidak valid. Pilih salah satu: " + ", ".join(JABATAN_VALID) + ".")
+
     @property
     def id_karyawan(self):
         return self._id_karyawan
```

```diff
diff --git a/main.py b/main.py
index 8fa808a..715a334 100644
--- a/main.py
+++ b/main.py
@@ -1,12 +1,13 @@
 import sys
 
-from karyawan import KaryawanTetap, KaryawanHarian
+from karyawan import KaryawanTetap, KaryawanHarian, JABATAN_VALID
 from manajer import ManajerPenggajian
+from presensi import Presensi
 
 
 def isi_data_contoh(manajer):
     manajer.tambah_karyawan(KaryawanTetap("EMP-001", "Ahmad Rian", "Software Engineer", "2023-01-15", 7000000, 1000000))
-    manajer.tambah_karyawan(KaryawanTetap("EMP-002", "Siti Aisyah", "Product Manager", "2022-05-10", 9000000, 1500000))
+    manajer.tambah_karyawan(KaryawanTetap("EMP-002", "Siti Aisyah", "Data Analyst", "2022-05-10", 9000000, 1500000))
     manajer.tambah_karyawan(KaryawanHarian("EMP-003", "Budi Santoso", "UI/UX Designer", "2024-02-01", 200000))
 
     # EMP-001: 20 hari hadir (lembur 2 jam di dua hari pertama), 2 hari alpha
@@ -43,7 +44,8 @@ def menu_karyawan(manajer):
             elif pilihan in ("2", "3"):
                 id_k = input("ID Karyawan          : ")  # dinormalisasi oleh Karyawan
                 nama = " ".join(input("Nama                 : ").replace(".", "").split()).title()
-                jabatan = " ".join(input("Jabatan              : ").split()).title()
+                print("Jabatan yang diterima: " + ", ".join(JABATAN_VALID))
+                jabatan = input("Jabatan              : ")  # divalidasi oleh Karyawan
                 tgl = input("Tgl masuk (YYYY-MM-DD): ").replace(".", "").strip()
                 if pilihan == "2":
                     gaji = float(input("Gaji pokok           : "))
@@ -78,7 +80,7 @@ def menu_presensi(manajer):
                 tgl = input("Tanggal (YYYY-MM-DD)    : ").strip()
                 status = input("Status (hadir/izin/alpha): ").strip()
                 lembur = 0.0
-                status_cek = status.replace(".", "").replace(" ", "").lower()
+                status_cek = Presensi.normalisasi_status(status)
                 if status_cek == "hadir":
                     lembur = float(input("Jam lembur (0 jika tidak ada): ") or 0)
                 manajer.catat_presensi(id_k, tgl, status, lembur)
```

`presensi.py`, `manajer.py`, dan `slip_gaji.py` tidak berubah.

### 3.4 Diff ringkas GUI

```
 index.html | 159 +++++++++++++++++++++++++++++++++++++++++++------------------
 1 file changed, 113 insertions(+), 46 deletions(-)
```

Diff lengkap: `git diff 422320d..Revisi-Final -- index.html`.

## 4. Riwayat commit revisi

```
589de36 chore: abaikan __pycache__ dan *.pyc
2abaa26 ci: cek sinkron GUI-Python dan publikasi index.html ke GitHub Pages
c714f24 feat(gui): validasi jabatan, aturan input setara Python, dan perbaikan keamanan
9b198ba feat(gui): status presensi diketik, bukan dropdown
2793a89 fix(main): jabatan divalidasi Karyawan dan data contoh memakai jabatan sah
37ec9de feat(karyawan): batasi jabatan ke lima jabatan IT
```
