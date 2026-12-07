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
