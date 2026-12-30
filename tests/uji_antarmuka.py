"""Uji antarmuka aplikasi pada data asli dengan AppTest."""
import ast
import json
import logging
import os
import time
from pathlib import Path
from types import SimpleNamespace

os.environ["STREAMLIT_LOGGER_LEVEL"] = "error"
logging.getLogger("streamlit").setLevel(logging.ERROR)
from streamlit import config as _st_config
from streamlit import logger as _st_logger
from streamlit.testing.v1 import AppTest

# AppTest berjalan di luar runtime Streamlit; warning bare mode bukan galat.
_st_config.set_option("logger.level", "error")
_st_config.set_option("global.showWarningOnDirectExecution", False)
_st_logger.set_log_level("error")
logging.getLogger("streamlit").setLevel(logging.ERROR)

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "app.py")
KOMODITAS = ["Bawang Merah", "Bawang Putih", "Beras Medium", "Beras Premium",
             "Cabe Merah Keriting", "Cabe Rawit Merah", "Daging Ayam Ras",
             "Gula Kristal Putih", "Minyak Goreng Curah", "Telur Ayam Ras"]
KABKOTA = ["Kabupaten Lumajang", "Kota Surabaya", "Kota Batu",
           "Kabupaten Bangkalan", "Kabupaten Banyuwangi", "Kota Pasuruan"]


def jalankan(daerah=None, komoditas=None, at=None):
    at = at or AppTest.from_file(APP)
    if daerah:
        at.session_state["daerah"] = daerah
    if komoditas:
        at.session_state["komoditas"] = komoditas
    at.run(timeout=60)
    assert not at.exception, [e.value for e in at.exception]
    return at


def peringatan(at):
    return [w.value for w in at.warning]


def uji_callback():
    pohon = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
    fungsi = [n for n in pohon.body if isinstance(n, ast.FunctionDef)
              and n.name in {"pilih_batang", "pilih_titik", "pilih_baris"}]
    assert len(fungsi) == 3  # pilih_batang, pilih_titik, pilih_baris

    class State(dict):
        __getattr__ = dict.__getitem__
        __setattr__ = dict.__setitem__

    s = State(daerah="Kabupaten Lumajang", komoditas="Cabe Rawit Merah")
    ruang = {"s": s}
    exec(compile(ast.Module(body=fungsi, type_ignores=[]), "app.py", "exec"), ruang)
    s["g"] = SimpleNamespace(selection=SimpleNamespace(points=[{"y": "Beras Medium"}]))
    ruang["pilih_batang"]("g", "komoditas")
    assert s.komoditas == "Beras Medium"
    s["g"] = SimpleNamespace(selection=SimpleNamespace(
        points=[{"customdata": ["Kota Surabaya"]}]))
    ruang["pilih_titik"]("g")
    assert s.daerah == "Kota Surabaya"
    daftar = ["Kabupaten Blitar", "Kota Surabaya"]
    for _ in range(2):  # baris sama diklik lagi sesudah state berubah
        s.daerah = "Kabupaten Lumajang"
        s["g_telur_0_Kabupaten Lumajang"] = SimpleNamespace(
            selection=SimpleNamespace(rows=[1]))
        ruang["pilih_baris"]("g_telur_0_Kabupaten Lumajang", daftar)
        assert s.daerah == "Kota Surabaya"


def main():
    t0 = time.perf_counter()
    at = jalankan()
    dingin = time.perf_counter() - t0
    assert "median 38 kabupaten/kota" in at.info[0].value, at.info[0].value
    assert at.session_state["daerah"] == "Semua"
    assert at.session_state["komoditas"] == "Cabe Rawit Merah"
    assert "Semua" not in at.selectbox[1].options  # komoditas tanpa filter Semua
    assert len(at.selectbox) == 2  # Pilihan di area utama, tanpa sidebar
    assert any(e.label == "Pilihan daerah dan komoditas" for e in at.expander), \
        [e.label for e in at.expander]  # label tetap: expander tidak menutup sendiri
    assert "sidebar" not in (ROOT / "app.py").read_text(encoding="utf-8").lower()
    # Klik nama daerah P3 memilih daerah itu.
    tombol_p3 = [b for b in at.button if b.label.endswith("Kabupaten Kediri")]
    assert tombol_p3, [b.label for b in at.button]
    tombol_p3[0].click().run(timeout=60)
    assert at.session_state["daerah"] == "Kabupaten Kediri"
    at = jalankan()
    # Jawaban P1-P5 terlihat langsung pada keadaan awal, tanpa klik.
    teks = " ".join([e.value for e in at.caption] + [e.value for e in at.subheader])
    for wajib in ["P1 Ikhtisar", "Cabe Merah Keriting", "+37,07%",
                  "P2 Perbandingan", "Jawaban ringkas Semua daerah",
                  "P3 Tren", "14 kabupaten/kota",
                  "P4 Hubungan", "tidak cenderung",
                  "P5 Rincian", "Jawaban ringkas Semua daerah"]:
        assert wajib in teks, wajib

    # Spesifikasi grafik: tooltip bersih, pemisah Indonesia, anotasi sumber.
    mentah = ["sebelum=", "kini=", "harga=", "median=", "n_pasar", "kabkota"]
    grafik = at.get("plotly_chart")
    assert len(grafik) == 8, len(grafik)  # 4 sparkline tile + 4 panel
    for elemen in grafik:
        spec = json.loads(elemen.proto.spec)
        assert spec["layout"]["separators"] == ",.", spec["layout"].get("separators")
        # Judul grafik tidak boleh tanpa teks: Plotly menampilkannya "undefined".
        assert spec["layout"].get("title", {}).get("text", "") == "", spec["layout"].get("title")
        anotasi = [a.get("text", "") for a in spec["layout"].get("annotations", [])]
        assert any("Sumber: Siskaperbapo Jawa Timur" in a for a in anotasi), anotasi
        for jejak in spec["data"]:
            template = jejak.get("hovertemplate", "")
            assert template, jejak.get("name")
            for kata in mentah:
                assert kata not in template, (kata, template)
    assert [len(d.value) for d in at.dataframe] == [14, 14]
    scatter = json.loads(grafik[7].proto.spec)["data"][0]
    assert len(scatter["x"]) == 29, len(scatter["x"])  # 37 titik, 29 posisi unik

    # Batang terpilih P1 berwarna biru dan berbeda dari batang lain.
    p1 = json.loads(at.get("plotly_chart")[4].proto.spec)["data"][0]
    i1 = list(p1["y"]).index("Cabe Rawit Merah")
    assert p1["marker"]["color"][i1] == "#16697a", p1["marker"]["color"][i1]
    assert p1["marker"]["line"]["width"][i1] == 3
    # Anotasi P2 dan sumber terbaca: label garis ada, sumber dua baris.
    spec_p2 = json.loads(at.get("plotly_chart")[5].proto.spec)
    teks_anotasi = [a.get("text", "") for a in spec_p2["layout"].get("annotations", [])]
    assert "median 100" in teks_anotasi and "ambang 120%" in teks_anotasi, teks_anotasi
    assert any("<br>" in a and "Sumber:" in a for a in teks_anotasi), teks_anotasi
    assert spec_p2["layout"]["xaxis"]["range"][0] == 0
    assert spec_p2["layout"]["xaxis"]["range"][1] >= 146
    # Batang terpilih mempertahankan warna gradasi, ditandai outline gelap tebal.
    at_pamekasan = jalankan("Kabupaten Pamekasan", "Cabe Rawit Merah")
    peringkat = json.loads(at_pamekasan.get("plotly_chart")[5].proto.spec)["data"][0]
    i = list(peringkat["y"]).index("Kabupaten Pamekasan")
    assert peringkat["x"][i] > 117 and peringkat["x"][i] < 118, peringkat["x"][i]
    assert peringkat["marker"]["color"][i] != "#16697a", peringkat["marker"]["color"][i]
    assert peringkat["marker"]["line"]["width"][i] == 3
    # Urutan panel P4 sebelum P5 pada teks subheader.
    sub = [e.value for e in at_pamekasan.subheader]
    assert next(i for i, v in enumerate(sub) if v.startswith("P4")) < \
        next(i for i, v in enumerate(sub) if v.startswith("P5")), sub

    # P5: Surabaya kosong, Lumajang enam baris.
    at_sby = jalankan("Kota Surabaya", "Cabe Rawit Merah")
    assert any("di atas ambang 120%" in w for w in peringatan(at_sby)), peringatan(at_sby)
    assert [len(d.value) for d in at_sby.dataframe] == [14]  # bukti P3; P5 kosong
    at_lum = jalankan("Kabupaten Lumajang", "Cabe Rawit Merah")
    assert [len(d.value) for d in at_lum.dataframe] == [14, 6]

    # P5 Semua daerah tidak dipotong: tabel dan CSV memuat seluruh 36 kejadian.
    at_keriting = jalankan("Semua", "Cabe Merah Keriting")
    assert [len(d.value) for d in at_keriting.dataframe] == [14, 36]

    # Pesan kosong tepat pada kombinasi tanpa data.
    for komoditas, daerah in [("Cabe Merah Keriting", "Kabupaten Bangkalan"),
                              ("Cabe Merah Keriting", "Kota Pasuruan"),
                              ("Minyak Goreng Curah", "Kota Batu")]:
        at_kosong = jalankan(daerah, komoditas)
        assert any("tidak tercatat" in w for w in peringatan(at_kosong)), \
            (komoditas, daerah, peringatan(at_kosong))

    # Semua kombinasi komoditas dan kabupaten/kota uji tanpa galat.
    for komoditas in KOMODITAS:
        at = AppTest.from_file(APP)
        for daerah in KABKOTA:
            jalankan(daerah, komoditas, at)

    # Reset mengembalikan keadaan awal.
    at = jalankan("Kota Surabaya", "Beras Medium")
    at.button[0].click().run(timeout=60)
    assert not at.exception
    assert at.session_state["daerah"] == "Semua"
    assert at.session_state["komoditas"] == "Cabe Rawit Merah"
    assert "Semua" not in at.selectbox[1].options  # komoditas tanpa filter Semua
    # Jawaban P1-P5 terlihat langsung pada keadaan awal, tanpa klik.
    teks = " ".join([e.value for e in at.caption] + [e.value for e in at.subheader])
    for wajib in ["P1 Ikhtisar", "Cabe Merah Keriting", "+37,07%",
                  "P2 Perbandingan", "Jawaban ringkas Semua daerah",
                  "P3 Tren", "14 kabupaten/kota",
                  "P4 Hubungan", "tidak cenderung",
                  "P5 Rincian", "Jawaban ringkas Semua daerah"]:
        assert wajib in teks, wajib

    uji_callback()
    t0 = time.perf_counter()
    jalankan(at=at)
    hangat = time.perf_counter() - t0
    print(f"Rerun dingin {dingin:.2f} dtk, rerun hangat {hangat:.2f} dtk")
    print("Uji antarmuka lulus: Cabe Rawit Merah dan Semua daerah, jawaban P1-P5 terlihat, "
          "60 kombinasi spesifik, pesan kosong, P5, "
          "Reset, callback, dan spesifikasi grafik.")


if __name__ == "__main__":
    main()
