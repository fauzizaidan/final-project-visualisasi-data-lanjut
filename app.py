"""Harga bahan pokok Jawa Timur. Jalankan: streamlit run app.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
import plotly.express as px
import streamlit as st

from src.data import (AMBANG, JUMLAH_MINGGU, dua_komoditas, indeks, kenaikan_30_hari, muat,
                      naik_tiga_minggu)

# Samakan dengan penulisan nama di data
CABAI, TELUR = "Cabe Rawit Merah", "Telur Ayam Ras"
BERAS, MINYAK = "Beras Medium", "Minyak Goreng Curah"
DAERAH_AWAL = "Kabupaten Lumajang"  # contoh P5: melewati ambang 120% pada 30 hari terakhir
BIRU, ABU = "#1f6f8b", "#c9ced3"

st.set_page_config(page_title="Harga Bahan Pokok Jawa Timur", layout="wide")

try:
    harian, prov = muat()
except Exception as exc:  # keadaan gagal dirancang, bukan traceback mentah
    st.error(f"Data tidak bisa dimuat ({exc}). Jalankan `python prep.py` untuk membuat folder data/.")
    st.stop()
daftar_daerah = sorted(harian["kabkota"].unique())
daftar_komoditas = sorted(harian["komoditas"].unique())
akhir = pd.Timestamp(harian["tanggal"].max())

# ---------- State: satu sumber untuk semua panel ----------
s = st.session_state
for kunci, pilihan, awal in [("daerah", daftar_daerah, DAERAH_AWAL),
                             ("komoditas", daftar_komoditas, CABAI)]:
    if kunci not in s:
        dari_url = st.query_params.get(kunci)
        s[kunci] = dari_url if dari_url in pilihan else awal
s.setdefault("versi", 0)  # mengosongkan pilihan grafik saat reset


# Semua perubahan state dari grafik lewat callback: Streamlit melarang
# menulis state widget setelah widget itu dibuat dalam run yang sama.
def pilih_batang(kunci_grafik, kunci_state):
    titik = s[kunci_grafik].selection.points
    if titik:
        s[kunci_state] = titik[0]["y"]


def pilih_titik(kunci_grafik):
    titik = s[kunci_grafik].selection.points
    if titik and titik[0].get("customdata"):
        s.daerah = titik[0]["customdata"][0]


def pilih_baris(kunci_tabel, daftar):
    baris = s[kunci_tabel].selection.rows
    if baris:
        s.daerah = daftar[baris[0]]


def reset():
    s.daerah, s.komoditas = DAERAH_AWAL, CABAI
    s.versi += 1


def batang(df, x, y, terpilih, judul_x, hover=None, garis=()):
    fig = px.bar(df, x=x, y=y, orientation="h", labels={x: judul_x, y: ""},
                 hover_data=hover or {x: ":.2f"})
    fig.update_traces(marker_color=[BIRU if n == terpilih else ABU for n in df[y]])
    for nilai, label in garis:
        fig.add_vline(x=nilai, line_dash="dash", line_color="#8a8f94",
                      annotation_text=label, annotation_position="top")
    fig.update_yaxes(autorange="reversed", dtick=1)
    fig.update_layout(height=max(360, 22 * len(df)), margin=dict(l=0, r=0, t=10, b=0),
                      hovermode="closest")
    return fig


def grafik_pilih(fig, nama, kunci_state):
    kunci = f"{nama}_{s.versi}"
    st.plotly_chart(fig, key=kunci, selection_mode="points",
                    on_select=lambda: pilih_batang(kunci, kunci_state))


with st.sidebar:
    st.subheader("Pilihan")
    st.selectbox("Kabupaten/kota", daftar_daerah, key="daerah")
    st.selectbox("Komoditas", daftar_komoditas, key="komoditas")
    st.button("Reset ke keadaan awal", on_click=reset)
st.query_params.update(daerah=s.daerah, komoditas=s.komoditas)

# Data komoditas terpilih; n_daerah = pembagi median pada tanggal terakhir
data_k = indeks(harian, s.komoditas)
kini = data_k[data_k["tanggal"] == akhir].sort_values("indeks", ascending=False)
n_daerah = int(kini["n_daerah"].iloc[0]) if not kini.empty else 0
median_label = f"median {n_daerah} kabupaten/kota"

st.title("Harga Bahan Pokok Jawa Timur")
st.caption(
    "Untuk analis pemantauan harga Dinas Perindustrian dan Perdagangan Jawa Timur "
    "yang menentukan kabupaten/kota prioritas operasi pasar dan sidak harga."
)
# Strip kondisi aktif: state selalu terlihat dalam kata-kata (Week 12).
st.info(
    f"Aktif: {s.komoditas} · {s.daerah} · data sampai {akhir:%d-%m-%Y}. "
    f"Ukuran bawaan: indeks terhadap {median_label} (median = 100); harga rupiah ada di "
    "judul dan tooltip. Klik batang pada grafik peringkat, baris daftar telur, atau titik "
    "scatter untuk mengganti pilihan; panel lain mengikuti."
)

# ---------- Ikhtisar (P1) dan tren kenaikan (P3) ----------
kiri, kanan = st.columns([2, 1])
with kiri:
    naik = kenaikan_30_hari(prov).reset_index()
    teratas = naik.iloc[0]
    st.subheader(f"{teratas['komoditas']} berubah {teratas['persen']:+.2f}% dalam 30 hari")
    grafik_pilih(
        batang(naik, "persen", "komoditas", s.komoditas,
               "Perubahan harga provinsi resmi 30 hari (%)",
               hover={"persen": ":+.2f", "sebelum": ":,.0f", "kini": ":,.0f"},
               garis=[(0, "0%")]),
        "g_komoditas", "komoditas")
with kanan:
    daerah_naik = naik_tiga_minggu(harian, TELUR)
    st.subheader(f"{len(daerah_naik)} daerah: {TELUR} naik berturut-turut")
    kunci_telur = f"g_telur_{s.versi}"
    st.dataframe(
        pd.DataFrame({"Kabupaten/kota": daerah_naik}), hide_index=True, height=360,
        on_select=lambda: pilih_baris(kunci_telur, daerah_naik),
        selection_mode="single-row", key=kunci_telur)
    mulai_blok = akhir - pd.Timedelta(days=7 * JUMLAH_MINGGU - 1)
    st.caption(f"Naik berturut-turut: median mingguan naik dari blok ke blok, {JUMLAH_MINGGU} blok "
               f"tujuh hari, {mulai_blok:%d-%m-%Y} sampai {akhir:%d-%m-%Y}. "
               "Klik satu daerah untuk menjadikannya daerah terpilih.")

# ---------- Perbandingan (P2) ----------
kiri, kanan = st.columns([1, 2])
with kiri:
    st.subheader("Peringkat daerah")
    with st.container(height=430):
        grafik_pilih(
            batang(kini, "indeks", "kabkota", s.daerah,
                   f"Indeks terhadap {median_label} (median = 100)",
                   hover={"indeks": ":.2f", "harga": ":,.0f",
                          "median": ":,.0f", "n_pasar": True},
                   garis=[(100, "median"), (AMBANG, f"{AMBANG}%")]),
            "g_daerah", "daerah")
    st.caption(f"{len(kini)} dari {len(daftar_daerah)} daerah punya data pada tanggal ini.")

with kanan:
    milik = data_k[data_k["kabkota"] == s.daerah]
    hari_ini = milik[milik["tanggal"] == akhir]
    if milik.empty:
        st.warning(f"{s.komoditas} tidak tercatat di {s.daerah}. Pilih komoditas lain.")
    else:
        if hari_ini.empty:
            st.warning("Tidak ada data pada tanggal terakhir.")
        else:
            b = hari_ini.iloc[0]
            st.subheader(f"Rp{b['harga']:,.0f} · {b['indeks'] - 100:+.2f}% dari median "
                         f"Rp{b['median']:,.0f}".replace(",", "."))
            st.caption(f"Jumlah pasar pelapor: {b['n_pasar']} · median dari {n_daerah} kabupaten/kota")
        deret = (milik.set_index("tanggal")[["harga", "median"]].asfreq("D")  # hari kosong = celah
                 .rename(columns={"harga": s.daerah, "median": f"Median {n_daerah} kab/kota"}))
        fig = px.line(deret, labels={"value": "Harga (Rp)", "tanggal": "", "variable": ""},
                      color_discrete_sequence=[BIRU, "#8a8f94"])
        fig.update_xaxes(range=[akhir - pd.Timedelta(days=90), akhir], rangeslider_visible=True)
        fig.update_layout(height=340, margin=dict(l=0, r=0, t=10, b=0), hovermode="x unified")
        st.plotly_chart(fig, use_container_width=True)

# ---------- Rincian (P5) ----------
st.subheader(f"Tanggal di atas {AMBANG}% {median_label}, 30 hari terakhir")
rinci = milik[(milik["tanggal"] >= akhir - pd.Timedelta(days=29)) & (milik["indeks"] > AMBANG)]
if rinci.empty:
    st.write(f"Tidak ada untuk {s.komoditas} di {s.daerah}.")
else:
    tabel = rinci[["tanggal", "harga", "median", "indeks"]].round(2)
    st.dataframe(tabel, hide_index=True, column_config={
        "tanggal": st.column_config.DateColumn("Tanggal", format="DD-MM-YYYY")})
    st.download_button(
        "Unduh CSV rincian ini", tabel.to_csv(index=False),
        f"{s.daerah.replace(' ', '_')}_{s.komoditas.replace(' ', '_')}_di_atas_{AMBANG}persen.csv",
        "text/csv")

# ---------- Hubungan (P4) ----------
st.subheader(f"{BERAS} dan {MINYAK} pada {akhir:%d-%m-%Y}")
silang, kurang, tabel_dua = dua_komoditas(harian, BERAS, MINYAK)
kiri, kanan = st.columns([2, 1])
with kiri:
    titik = tabel_dua.dropna().reset_index()
    fig = px.scatter(
        titik, x=BERAS, y=MINYAK, hover_name="kabkota",
        labels={BERAS: f"{BERAS} (Rp/kg)", MINYAK: f"{MINYAK} (Rp/kg)"})
    fig.add_vline(x=tabel_dua[BERAS].median(), line_dash="dash",
                  line_color="#8a8f94", annotation_text="median beras")
    fig.add_hline(y=tabel_dua[MINYAK].median(), line_dash="dash",
                  line_color="#8a8f94", annotation_text="median minyak")
    fig.update_traces(
        marker=dict(size=9, color=[BIRU if n == s.daerah else ABU for n in titik["kabkota"]]),
        customdata=titik[["kabkota"]].to_numpy())
    fig.update_layout(height=380, margin=dict(l=0, r=0, t=10, b=0), hovermode="closest")
    kunci = f"g_hubungan_{s.versi}"
    st.plotly_chart(fig, key=kunci, selection_mode="points",
                    on_select=lambda: pilih_titik(kunci), use_container_width=True)
    st.caption("Klik satu titik untuk menjadikannya daerah terpilih. "
               "Garis putus-putus adalah median kabupaten/kota tiap komoditas.")
with kanan:
    total = int(silang.values.sum())
    jumlah_baris = silang.sum(axis=1).replace(0, 1)
    persen = (silang.div(jumlah_baris, axis=0) * 100).round(0).astype(int)
    st.table(silang.astype(int).astype(str) + " (" + persen.astype(str) + "% dari baris)")
    st.caption(f"Jumlah kabupaten/kota per kelompok; persen dihitung dari jumlah tiap baris "
               f"(kelompok {BERAS}). Daerah lengkap: {total}. Data tidak lengkap: {kurang}.")

with st.expander("Sumber dan metode"):
    st.markdown(
        "Sumber: Siskaperbapo Jawa Timur, "
        "https://siskaperbapo.jatimprov.go.id/harga-komoditas, diambil 17 Desember 2026 "
        "untuk 1 Januari 2025 sampai 17 Desember 2026. Harga kabupaten/kota adalah median "
        "harga pasar pelapor di wilayah itu, hitungan sendiri, bukan angka resmi per "
        "kabupaten/kota dari situs. Kenaikan 30 hari memakai harga provinsi resmi. "
        "Indeks adalah harga daerah dibagi median daerah yang melapor pada hari yang sama, "
        "dikalikan 100; jumlah daerah pembagi tertera di keterangan aktif. Cabe Merah "
        "Keriting tidak tercatat di 8 kabupaten/kota dan Minyak Goreng Curah tidak tercatat "
        "di Kota Batu, jadi panel daerah itu kosong untuk komoditas tersebut."
    )
