"""Memastikan konstanta di index.html (GUI) sama dengan kode Python.

Dijalankan oleh workflow sebelum GUI dipublikasikan; gagal bila ada yang berbeda.
"""
import re
import sys

sys.path.insert(0, ".")  # dijalankan dari akar repo

from karyawan import JABATAN_VALID, KaryawanHarian, KaryawanTetap
from presensi import BATAS_LEMBUR, HARI_KERJA, STATUS_VALID
from slip_gaji import TARIF_BPJS_PERSEN

html = open("index.html", encoding="utf-8").read()


def angka(nama):
    cocok = re.search(rf"const {nama}\s*=\s*(\d+)\s*;", html)
    return int(cocok.group(1)) if cocok else None


def daftar(nama):
    cocok = re.search(rf"const {nama}\s*=\s*\[(.*?)\]\s*;", html, re.S)
    return re.findall(r'"([^"]+)"', cocok.group(1)) if cocok else None


harapan = {
    "HARI_KERJA": (angka("HARI_KERJA"), HARI_KERJA),
    "BATAS_LEMBUR": (angka("BATAS_LEMBUR"), BATAS_LEMBUR),
    "TARIF_BPJS_PERSEN": (angka("TARIF_BPJS_PERSEN"), TARIF_BPJS_PERSEN),
    "TARIF_LEMBUR_TETAP": (angka("TARIF_LEMBUR_TETAP"), KaryawanTetap.TARIF_LEMBUR),
    "TARIF_LEMBUR_HARIAN": (angka("TARIF_LEMBUR_HARIAN"), KaryawanHarian.TARIF_LEMBUR),
    "STATUS_VALID": (daftar("STATUS_VALID"), list(STATUS_VALID)),
    "JABATAN_VALID": (daftar("JABATAN_VALID"), list(JABATAN_VALID)),
}

gagal = False
for nama, (di_gui, di_python) in harapan.items():
    sama = di_gui == di_python
    print(f"{'OK  ' if sama else 'BEDA'} {nama}: GUI={di_gui} Python={di_python}")
    gagal = gagal or not sama

# Status harus berupa kolom ketik, bukan dropdown
if re.search(r'<select[^>]*id="presensiStatus"', html):
    print("BEDA presensiStatus masih <select> (seharusnya input teks)")
    gagal = True
else:
    print("OK   presensiStatus berupa input teks")

sys.exit(1 if gagal else 0)
