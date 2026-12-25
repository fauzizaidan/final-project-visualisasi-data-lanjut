"""Verifikasi kelima jawaban terdaftar terhadap data parquet proyek."""
import logging
import os
os.environ["STREAMLIT_LOGGER_LEVEL"] = "error"
logging.getLogger("streamlit").setLevel(logging.ERROR)
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
import streamlit  # noqa: F401  (impor dulu agar level logger bisa diturunkan)
from streamlit import config as _st_config
from streamlit import logger as _st_logger

# Skrip uji berjalan di luar runtime Streamlit; warning bare mode bukan galat.
_st_config.set_option("logger.level", "error")
_st_config.set_option("global.showWarningOnDirectExecution", False)
_st_logger.set_log_level("error")
logging.getLogger("streamlit").setLevel(logging.ERROR)

from src.data import AMBANG, dua_komoditas, indeks, kenaikan_30_hari, muat, naik_tiga_minggu


def main():
    t0 = time.perf_counter(); harian, provinsi = muat(); t1 = time.perf_counter()
    muat(); t2 = time.perf_counter()
    print(f"Muat pertama {t1 - t0:.2f} dtk, muat kedua {t2 - t1:.3f} dtk")
    akhir = harian["tanggal"].max()

    p1 = kenaikan_30_hari(provinsi)
    assert p1.index[0] == "Cabe Merah Keriting" and round(p1.iloc[0]["persen"], 2) == 37.07, \
        f"P1 ditemukan {p1.index[0]} {p1.iloc[0]['persen']:.2f}%"
    assert p1.iloc[0]["sebelum"] == 46995 and p1.iloc[0]["kini"] == 64418, \
        f"P1 harga ditemukan {p1.iloc[0]['sebelum']} menjadi {p1.iloc[0]['kini']}"

    cabai = indeks(harian, "Cabe Rawit Merah")
    sby = cabai[(cabai.tanggal == akhir) & (cabai.kabkota == "Kota Surabaya")].iloc[0]
    assert sby["harga"] == 62500 and sby["median"] == 70000 and round(sby["indeks"] - 100, 2) == -10.71, \
        f"P2 ditemukan harga {sby['harga']}, median {sby['median']}, selisih {sby['indeks'] - 100:.2f}%"

    naik = naik_tiga_minggu(harian, "Telur Ayam Ras")
    assert len(naik) == 22, f"P3 ditemukan {len(naik)} daerah"

    silang, kurang, tabel = dua_komoditas(harian, "Beras Medium", "Minyak Goreng Curah")
    assert silang.values.tolist() == [[3, 15], [3, 16]] and kurang == 1, \
        f"P4 ditemukan {silang.values.tolist()}, tidak lengkap {kurang}"
    assert tabel["Beras Medium"].median() == 13225 and tabel["Minyak Goreng Curah"].median() == 21000, \
        f"P4 median ditemukan beras {tabel['Beras Medium'].median()}, minyak {tabel['Minyak Goreng Curah'].median()}"

    def di_atas(daerah):
        d = cabai[(cabai.kabkota == daerah) & (cabai.tanggal >= akhir - pd.DateOffset(days=29))
                  & (cabai.indeks > AMBANG)]
        return [t.strftime("%Y-%m-%d") for t in d.tanggal]
    assert di_atas("Kabupaten Lumajang") == ["2026-11-26", "2026-11-27", "2026-11-28",
                                              "2026-11-29", "2026-11-30", "2026-12-01"], \
        f"P5 Lumajang ditemukan {di_atas('Kabupaten Lumajang')}"
    jendela_sby = cabai[(cabai.kabkota == "Kota Surabaya")
                        & (cabai.tanggal >= akhir - pd.DateOffset(days=29))]
    assert di_atas("Kota Surabaya") == [] and round(jendela_sby["indeks"].max(), 2) == 103.73, \
        f"P5 Surabaya ditemukan indeks tertinggi {jendela_sby['indeks'].max():.2f}"
    print("Kelima jawaban cocok dengan isian pendaftaran.")


if __name__ == "__main__":
    main()
