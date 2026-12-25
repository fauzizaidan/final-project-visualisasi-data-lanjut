"""Harga bahan pokok Jawa Timur. Jalankan: streamlit run app.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
import plotly.express as px
import streamlit as st

from src.data import (AMBANG, JUMLAH_MINGGU, dua_komoditas, indeks, kenaikan_30_hari, muat,
                      naik_tiga_minggu)
from src.format import desimal, persen, rupiah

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


def kosong(penyebab, saran):
    st.warning(f"{penyebab} {saran}")


def tambah_sumber(fig, kondisi, nama_berkas):
    fig.add_annotation(
        text=f"Sumber: Siskaperbapo Jawa Timur · data sampai {akhir:%d-%m-%Y} · {kondisi}",
        xref="paper", yref="paper", x=0, y=-0.16, xanchor="left", yanchor="top",
        showarrow=False, font=dict(size=10, color="#8a8f94"))
    fig.update_layout(separators=",.", margin=dict(t=40, b=80))
    return {"toImageButtonOptions": {"format": "png", "filename": nama_berkas}}


def batang(df, x, y, terpilih, judul_x, hovertemplate, customdata, garis=(), label=None):
    fig = px.bar(df, x=x, y=y, orientation="h", labels={x: judul_x, y: ""})
    fig.update_traces(marker_color=[BIRU if n == terpilih else ABU for n in df[y]],
                      customdata=customdata, hovertemplate=hovertemplate)
    if label is not None:
        fig.update_traces(text=label, textposition="outside", cliponaxis=False)
        lo, hi = min(0, df[x].min()), max(0, df[x].max())
        rentang = max(hi - lo, 1)
        fig.update_xaxes(range=[lo - rentang * 0.12, hi + rentang * 0.18])
    for nilai, teks in garis:
        fig.add_vline(x=nilai, line_dash="dash", line_color="#8a8f94",
                      annotation_text=teks, annotation_position="top")
    fig.update_yaxes(autorange="reversed", dtick=1)
    fig.update_layout(height=max(360, 22 * len(df)), margin=dict(l=0, r=0, t=40, b=0),
                      hovermode="closest")
    return fig


def grafik_pilih(fig, nama, kunci_state, config=None):
    kunci = f"{nama}_{s.versi}"
    st.plotly_chart(fig, key=kunci, selection_mode="points", config=config,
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
    st.subheader(f"{teratas['komoditas']} berubah {persen(teratas['persen'])} dalam 30 hari")
    fig = batang(
        naik, "persen", "komoditas", s.komoditas,
        "Perubahan harga provinsi resmi 30 hari (%)",
        "%{y}<br>Perubahan: %{x:+,.2f}%<br>Harga 30 hari lalu: Rp%{customdata[0]:,.0f}"
        "<br>Harga kini: Rp%{customdata[1]:,.0f}<extra></extra>",
        naik[["sebelum", "kini"]].to_numpy(), garis=[(0, "0%")],
        label=[persen(v) for v in naik["persen"]])
    config = tambah_sumber(fig, f"komoditas terpilih {s.komoditas}",
                           f"perubahan_30_hari_{s.komoditas.replace(' ', '_')}")
    grafik_pilih(fig, "g_komoditas", "komoditas", config)
with kanan:
    daerah_naik = naik_tiga_minggu(harian, TELUR)
    st.subheader(f"{len(daerah_naik)} kabupaten/kota: {TELUR} naik berturut-turut")
    kunci_telur = f"g_telur_{s.versi}_{s.daerah}"
    st.dataframe(
        pd.DataFrame({"Kabupaten/kota": daerah_naik}), hide_index=True, height=360,
        on_select=lambda: pilih_baris(kunci_telur, daerah_naik),
        selection_mode="single-row", key=kunci_telur)
    mulai_blok = akhir - pd.DateOffset(days=7 * JUMLAH_MINGGU - 1)
    st.caption(f"Naik berturut-turut: median mingguan naik dari blok ke blok, {JUMLAH_MINGGU} blok "
               f"tujuh hari, {mulai_blok:%d-%m-%Y} sampai {akhir:%d-%m-%Y}. "
               "Klik satu kabupaten/kota untuk menjadikannya kabupaten/kota terpilih.")

# ---------- Perbandingan (P2) ----------
kiri, kanan = st.columns([1, 2])
with kiri:
    st.subheader("Peringkat kabupaten/kota")
    if kini.empty:
        kosong(f"Tidak ada data {s.komoditas} pada tanggal terakhir {akhir:%d-%m-%Y}.",
               "Pilih komoditas lain pada sidebar.")
    else:
        with st.container(height=430):
            fig = batang(
                kini, "indeks", "kabkota", s.daerah,
                f"Indeks terhadap {median_label} (median = 100)",
                "%{y}<br>Indeks: %{x:,.2f}<br>Harga: Rp%{customdata[1]:,.0f}"
                "<br>Median: Rp%{customdata[2]:,.0f}"
                "<br>Jumlah pasar pelapor: %{customdata[3]:,.0f}<extra></extra>",
                kini[["kabkota", "harga", "median", "n_pasar"]].to_numpy(),
                garis=[(100, "median"), (AMBANG, f"{AMBANG}%")])
            config = tambah_sumber(
                fig, f"{s.komoditas} · {s.daerah}",
                f"peringkat_{s.komoditas.replace(' ', '_')}_{s.daerah.replace(' ', '_')}")
            grafik_pilih(fig, "g_daerah", "daerah", config)
    st.caption(f"{len(kini)} dari {len(daftar_daerah)} kabupaten/kota punya data pada tanggal ini.")

with kanan:
    milik = data_k[data_k["kabkota"] == s.daerah]
    hari_ini = milik[milik["tanggal"] == akhir]
    if milik.empty:
        kosong(f"{s.komoditas} tidak tercatat di {s.daerah}.",
               "Pilih kabupaten/kota atau komoditas lain pada sidebar.")
    else:
        if hari_ini.empty:
            kosong(f"Tidak ada data {s.komoditas} di {s.daerah} pada tanggal terakhir "
                   f"{akhir:%d-%m-%Y}.", "Pilih kabupaten/kota atau komoditas lain pada sidebar.")
        else:
            b = hari_ini.iloc[0]
            st.subheader(f"{rupiah(b['harga'])} · {persen(b['indeks'] - 100)} dari median "
                         f"{rupiah(b['median'])}")
            st.caption(f"Jumlah pasar pelapor: {int(b['n_pasar'])} · median dari {n_daerah} kabupaten/kota")
        deret = (milik.set_index("tanggal")[["harga", "median"]].asfreq("D")
                 .rename(columns={"harga": s.daerah,
                                  "median": f"Median {n_daerah} kabupaten/kota"}))
        deret["Ambang 120% median"] = deret.iloc[:, 1] * AMBANG / 100
        fig = px.line(deret, labels={"value": "Harga (Rp)", "tanggal": "", "variable": ""},
                      color_discrete_sequence=[BIRU, "#8a8f94", "#d97706"])
        fig.update_traces(line=dict(dash="dash"), selector=dict(name="Ambang 120% median"))
        for jejak in fig.data:
            jejak.hovertemplate = ("%{x|%d-%m-%Y}<br>" + jejak.name +
                                   ": Rp%{y:,.0f}<extra></extra>")
        awal_jendela = akhir - pd.DateOffset(days=90)
        terlihat = deret.loc[awal_jendela:akhir]
        lo, hi = terlihat.min().min(), terlihat.max().max()
        if pd.notna(lo) and pd.notna(hi) and hi > lo:
            fig.update_yaxes(range=[lo - (hi - lo) * 0.08, hi + (hi - lo) * 0.08])
        fig.update_xaxes(range=[awal_jendela, akhir], rangeslider_visible=True,
                         tickformat="%d-%m-%Y", hoverformat="%d-%m-%Y",
                         rangeslider=dict(bgcolor="rgba(128,128,128,0.15)", thickness=0.08))
        fig.update_layout(height=340, margin=dict(l=0, r=0, t=40, b=0), hovermode="x unified")
        config = tambah_sumber(fig, f"{s.komoditas} · {s.daerah}",
                               f"tren_{s.komoditas.replace(' ', '_')}_{s.daerah.replace(' ', '_')}")
        st.plotly_chart(fig, use_container_width=True, config=config)

# ---------- Rincian (P5) ----------
st.subheader(f"Tanggal di atas {AMBANG}% {median_label}, 30 hari terakhir")
rinci = milik[(milik["tanggal"] >= akhir - pd.DateOffset(days=29)) & (milik["indeks"] > AMBANG)]
if rinci.empty:
    kosong(f"Tidak ada tanggal {s.komoditas} di {s.daerah} di atas ambang {AMBANG}% "
           f"{median_label} pada 30 hari terakhir.",
           "Pilih kabupaten/kota atau komoditas lain pada sidebar.")
else:
    tabel = pd.DataFrame({
        "Tanggal": [t.strftime("%d-%m-%Y") for t in rinci["tanggal"]],
        "Harga (Rp)": [desimal(v, 0) for v in rinci["harga"]],
        "Median (Rp)": [desimal(v, 0) for v in rinci["median"]],
        "Indeks": [desimal(v) for v in rinci["indeks"]]})
    st.dataframe(tabel, hide_index=True)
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
    kelompok = []
    for (harga_beras, harga_minyak), anggota in titik.groupby([BERAS, MINYAK], sort=False):
        nama = sorted(anggota["kabkota"])
        label = ", ".join(nama[:3]) + (f", +{len(nama) - 3} lainnya" if len(nama) > 3 else "")
        kelompok.append({BERAS: harga_beras, MINYAK: harga_minyak, "jumlah": len(nama),
                         "label": label,
                         "tujuan": s.daerah if s.daerah in nama else nama[0],
                         "terpilih": s.daerah in nama})
    kelompok = pd.DataFrame(kelompok)
    fig = px.scatter(kelompok, x=BERAS, y=MINYAK,
                     labels={BERAS: f"{BERAS} (Rp/kg)", MINYAK: f"{MINYAK} (Rp/kg)"})
    fig.add_vline(x=tabel_dua[BERAS].median(), line_dash="dash",
                  line_color="#8a8f94", annotation_text="median beras",
                  annotation_position="top")
    fig.add_hline(y=tabel_dua[MINYAK].median(), line_dash="dash",
                  line_color="#8a8f94", annotation_text="median minyak",
                  annotation_position="top right")
    fig.update_traces(
        marker=dict(size=[9 + 3 * (n - 1) for n in kelompok["jumlah"]],
                    color=[BIRU if t else ABU for t in kelompok["terpilih"]]),
        customdata=kelompok[["tujuan", "label", "jumlah"]].to_numpy(),
        hovertemplate=("%{customdata[1]}<br>Jumlah kabupaten/kota: %{customdata[2]:,.0f}"
                       "<br>Harga beras medium: Rp%{x:,.0f}/kg"
                       "<br>Harga minyak goreng curah: Rp%{y:,.0f}/kg<extra></extra>"))
    fig.update_layout(height=380, margin=dict(l=0, r=0, t=40, b=0), hovermode="closest")
    config = tambah_sumber(fig, f"{BERAS} dan {MINYAK} · {s.daerah}",
                           f"hubungan_beras_minyak_{s.daerah.replace(' ', '_')}")
    kunci = f"g_hubungan_{s.versi}"
    st.plotly_chart(fig, key=kunci, selection_mode="points", config=config,
                    on_select=lambda: pilih_titik(kunci), use_container_width=True)
    st.caption("Klik satu titik untuk menjadikannya kabupaten/kota terpilih. Titik yang lebih "
               "besar memuat beberapa kabupaten/kota berharga sama; klik titik kelompok memilih "
               "kabupaten/kota terpilih bila ia anggotanya, selain itu anggota pertama menurut "
               "abjad. Garis putus-putus adalah median kabupaten/kota tiap komoditas.")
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
        "Indeks adalah harga kabupaten/kota dibagi median kabupaten/kota yang melapor pada hari yang sama, "
        "dikalikan 100; jumlah kabupaten/kota pembagi tertera di keterangan aktif. Cabe Merah "
        "Keriting tidak tercatat di 8 kabupaten/kota dan Minyak Goreng Curah tidak tercatat "
        "di Kota Batu, jadi panel kabupaten/kota itu kosong untuk komoditas tersebut."
    )
