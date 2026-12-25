"""Pemuatan data dan perhitungan untuk kelima pertanyaan.

Data dibaca dari path relatif data/harian.parquet dan data/provinsi.parquet.
Buat keduanya dengan `python prep.py`.
"""
from pathlib import Path

import pandas as pd
import streamlit as st

AMBANG = 120      # indeks terhadap median kab/kota (P5)
JUMLAH_MINGGU = 3  # blok tujuh hari untuk P3; 3 blok = 2 kenaikan, 4 blok = 3 kenaikan
DATA_DIR = Path(__file__).resolve().parents[1] / "data"


@st.cache_data(show_spinner="Memuat data harga bahan pokok...")
def muat():
    """Kembalikan (harian, provinsi)."""
    return (pd.read_parquet(DATA_DIR / "harian.parquet"),
            pd.read_parquet(DATA_DIR / "provinsi.parquet"))


@st.cache_data
def kenaikan_30_hari(prov):
    """P1: persen perubahan harga provinsi resmi."""
    tabel = prov.pivot_table(index="tanggal", columns="komoditas", values="harga").sort_index()
    akhir = tabel.index.max()
    # asof: bila tanggal pembanding kosong, pakai harga terakhir sebelumnya
    lama = tabel.ffill().asof(akhir - pd.DateOffset(days=30))
    hasil = pd.DataFrame({"sebelum": lama, "kini": tabel.loc[akhir]})
    hasil["persen"] = (hasil["kini"] / hasil["sebelum"] - 1) * 100
    return hasil.dropna().sort_values("persen", ascending=False)


# Argumen berawalan _ tidak di-hash: data sama selama aplikasi berjalan,
# sehingga cache tidak menghitung ulang hash 265 ribu baris pada tiap klik.
@st.cache_data
def indeks(_harian, komoditas):
    """P2 dan P5: indeks harga terhadap median kab/kota pada hari yang sama.
    n_daerah = jumlah daerah yang melapor pada hari itu (pembagi median)."""
    df = _harian[_harian["komoditas"] == komoditas].copy()
    grup = df.groupby("tanggal")["harga"]
    df["median"] = grup.transform("median")
    df["n_daerah"] = grup.transform("count")
    df["indeks"] = df["harga"] / df["median"] * 100
    return df


@st.cache_data
def naik_tiga_minggu(_harian, komoditas):
    """P3: median mingguan naik berturut-turut pada blok tujuh hari terakhir.
    Satu minggu = 7 hari yang berakhir pada tanggal terakhir dataset."""
    df = _harian[_harian["komoditas"] == komoditas].copy()
    df["minggu"] = (_harian["tanggal"].max() - df["tanggal"]).dt.days // 7
    tabel = df[df["minggu"] < JUMLAH_MINGGU].pivot_table(
        index="kabkota", columns="minggu", values="harga", aggfunc="median")
    tabel = tabel.reindex(columns=list(range(JUMLAH_MINGGU - 1, -1, -1)))  # lama -> baru
    naik = (tabel.diff(axis=1).iloc[:, 1:] > 0).all(axis=1)
    return sorted(tabel.index[naik])


@st.cache_data
def dua_komoditas(_harian, a, b):
    """P4: posisi tiap kab/kota terhadap median untuk dua komoditas."""
    kini = _harian[_harian["tanggal"] == _harian["tanggal"].max()]
    tabel = kini.pivot_table(index="kabkota", columns="komoditas", values="harga")
    tabel = tabel.reindex(index=sorted(_harian["kabkota"].unique()), columns=[a, b])
    lengkap = tabel.dropna()
    posisi = lengkap > tabel.median()
    silang = pd.crosstab(posisi[a], posisi[b]).reindex(
        index=[True, False], columns=[True, False], fill_value=0)
    silang.index = [f"{a}: di atas median", f"{a}: tidak di atas"]
    silang.columns = [f"{b}: di atas median", f"{b}: tidak di atas"]
    return silang, len(tabel) - len(lengkap), tabel
