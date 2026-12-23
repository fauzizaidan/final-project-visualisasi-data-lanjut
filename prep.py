"""Siapkan parquet aplikasi dari agregat kabupaten/kota Siskaperbapo.

Dua jalur masukan, satu kontrak keluaran:
1. Path relatif: siskaperbapo_kabkota_harian.csv atau
   hasil_olahan_siskaperbapo.zip di folder proyek.
2. Google Drive: zip yang sama dari folder
   "Dataset Final Project/Data/data" di Drive pengguna.

Contoh:
    python prep.py                    # auto: lokal dulu, lalu Drive
    python prep.py --source relative  # paksa berkas lokal
    python prep.py --source drive     # paksa unduh dari Drive

Keluaran: data/harian.parquet dan data/provinsi.parquet.
"""
import argparse
import io
import os
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

NAMA_CSV = "siskaperbapo_kabkota_harian.csv"
NAMA_ZIP = "hasil_olahan_siskaperbapo.zip"
# Berkas yang diunduh dari Drive:
# Dataset Final Project/Data/data/hasil_olahan_siskaperbapo.zip
DRIVE_FILE_ID = os.environ.get(
    "DRIVE_FILE_ID", "1PnykeZ-X262KA4n4q9lySW9A8P1Vv81m"
)


def baca_zip(sumber) -> pd.DataFrame:
    with zipfile.ZipFile(sumber) as z:
        anggota = [n for n in z.namelist() if n.endswith(NAMA_CSV)]
        if not anggota:
            raise ValueError("Zip tidak memuat agregat kabupaten/kota.")
        with z.open(anggota[0]) as f:
            return pd.read_csv(f, parse_dates=["tanggal"])


def unduh_drive(file_id: str, timeout: int = 60) -> bytes:
    url = (f"https://drive.usercontent.google.com/download?id={file_id}"
           "&export=download&confirm=t")
    with urllib.request.urlopen(url, timeout=timeout) as respons:
        isi = respons.read()
    if isi.lstrip().startswith(b"<"):
        raise ValueError("Unduhan Drive berupa HTML, bukan berkas yang diminta.")
    return isi


def baca_lokal() -> pd.DataFrame:
    if Path(NAMA_CSV).exists():
        return pd.read_csv(NAMA_CSV, parse_dates=["tanggal"])
    if Path(NAMA_ZIP).exists():
        return baca_zip(NAMA_ZIP)
    raise FileNotFoundError(
        f"Tidak ada {NAMA_CSV} atau {NAMA_ZIP} di folder proyek."
    )


def baca_drive() -> pd.DataFrame:
    print(f"Mengunduh {NAMA_ZIP} dari Google Drive...")
    return baca_zip(io.BytesIO(unduh_drive(DRIVE_FILE_ID)))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source", choices=["auto", "relative", "drive"], default="auto",
        help="jalur pengambilan data (bawaan: auto)",
    )
    args = parser.parse_args()

    if args.source == "relative":
        agregat, asal = baca_lokal(), "path relatif"
    elif args.source == "drive":
        agregat, asal = baca_drive(), "Google Drive"
    else:
        try:
            agregat, asal = baca_lokal(), "path relatif"
        except FileNotFoundError:
            agregat, asal = baca_drive(), "Google Drive"

    Path("data").mkdir(exist_ok=True)
    harian = agregat.rename(
        columns={
            "kabupaten_kota": "kabkota",
            "harga_median_pasar": "harga",
            "jumlah_pasar_pelapor": "n_pasar",
        }
    )[["tanggal", "kabkota", "komoditas", "satuan", "harga", "n_pasar"]].copy()
    harian = harian.dropna(subset=["harga"])
    harian.to_parquet("data/harian.parquet", index=False)

    provinsi = (
        agregat[["tanggal", "komoditas", "harga_provinsi_resmi"]]
        .drop_duplicates()
        .rename(columns={"harga_provinsi_resmi": "harga"})
        .dropna(subset=["harga"])
        .sort_values(["komoditas", "tanggal"])
    )
    provinsi.to_parquet("data/provinsi.parquet", index=False)

    print(f"Sumber: {asal}")
    print(f"{len(agregat):,} baris agregat -> {len(harian):,} baris kab/kota-harian, "
          f"{len(provinsi):,} baris provinsi")
    print(f"Rentang {harian['tanggal'].min():%Y-%m-%d} s.d. "
          f"{harian['tanggal'].max():%Y-%m-%d}; "
          f"{harian['komoditas'].nunique()} komoditas; "
          f"{harian['kabkota'].nunique()} kabupaten/kota")


if __name__ == "__main__":
    main()
