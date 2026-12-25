"""Harga bahan pokok Jawa Timur. Jalankan: streamlit run app.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
import streamlit as st
from src import charts
from src.data import AMBANG, JUMLAH_MINGGU, dua_komoditas, indeks, kenaikan_30_hari, muat, naik_tiga_minggu
from src.format import desimal, persen, rupiah, tanggal
from src.konten import BERAS, DEFINISI, METODE, MINYAK, TELUR
from src.state import AWAL_KABKOTA, AWAL_KOMODITAS, State
from src.style import BIRU, ORANYE, config_png

st.set_page_config(page_title="Harga Bahan Pokok Jawa Timur", layout="wide",
                   initial_sidebar_state="expanded")
st.markdown("""<style>
/* Tema terang dikunci juga di .streamlit/config.toml. Warna teks eksplisit
   mencegah teks putih tema gelap tampil di latar terang. */
.stApp{background:#f1f5f9;color:#0f172a}
.block-container{padding-top:.8rem;padding-bottom:1rem;max-width:1500px;color:#0f172a}
.stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp span,.stApp label,.stApp li{color:#0f172a}
h1{font-size:1.75rem!important;margin-bottom:.1rem} h2{font-size:1.12rem!important;margin:.3rem 0}
h3{font-size:1rem!important} [data-testid="stCaptionContainer"]{font-size:.82rem;color:#334155}
[data-testid="stCaptionContainer"] p{color:#334155}
[data-testid="stAlert"]{padding:.5rem .8rem;color:#0f172a}
[data-testid="stAlert"] p,[data-testid="stAlert"] span{color:#0f172a}
[data-testid="stVerticalBlockBorderWrapper"]{background:#ffffff;color:#0f172a}
[data-testid="stSidebar"]{background:#ffffff;color:#0f172a}
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] p,[data-testid="stSidebar"] span,[data-testid="stSidebar"] label{color:#0f172a}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{color:#334155}
[data-baseweb="select"]>div{background:#ffffff;color:#0f172a;border-color:#64748b}
[data-baseweb="select"] span{color:#0f172a}
.stButton button{background:#ffffff;color:#0f172a;border:1px solid #64748b}
.stButton button p{color:#0f172a}
[data-testid="stCode"]{background:#e2e8f0;color:#0f172a}
[data-testid="stCode"] code{color:#0f172a}
button[data-baseweb="tab"]{color:#334155}
button[data-baseweb="tab"][aria-selected="true"]{color:#0b3b47}
[data-testid="stDataFrame"],[data-testid="stTable"]{background:#ffffff;color:#0f172a}
[data-testid="stTable"] th,[data-testid="stTable"] td{color:#0f172a;background:#ffffff}
@media(max-width:700px){h1{font-size:1.4rem!important}.block-container{padding-left:.6rem;padding-right:.6rem}}
</style>""", unsafe_allow_html=True)
try:
    harian, prov = muat()
except Exception as exc:
    st.error(f"Data tidak bisa dimuat ({exc}). Jalankan `python prep.py` untuk membuat folder data/.")
    st.stop()
SEMUA = "Semua"
daftar_daerah = [SEMUA] + sorted(harian["kabkota"].unique())
daftar_komoditas = [SEMUA] + sorted(harian["komoditas"].unique())
akhir = pd.Timestamp(harian["tanggal"].max())
s = st.session_state
for kunci, pilihan, awal in [("daerah", daftar_daerah, SEMUA),
                             ("komoditas", daftar_komoditas, SEMUA)]:
    if kunci not in s:
        dari_url = st.query_params.get(kunci)
        s[kunci] = dari_url if dari_url in pilihan else awal
s.setdefault("versi", 0)

def pilih_batang(kunci_grafik, kunci_state):
    titik = s[kunci_grafik].selection.points
    if titik: s[kunci_state] = titik[0]["y"]
def pilih_titik(kunci_grafik):
    titik = s[kunci_grafik].selection.points
    if titik and titik[0].get("customdata"): s.daerah = titik[0]["customdata"][0]
def pilih_baris(kunci_tabel, daftar):
    baris = s[kunci_tabel].selection.rows
    if baris: s.daerah = daftar[baris[0]]
def reset():
    s.daerah, s.komoditas = SEMUA, SEMUA; s.versi += 1
def kosong(penyebab, saran): st.warning(f"{penyebab} {saran}")
def grafik_pilih(fig, nama, kunci_state, nama_png):
    kunci = f"{nama}_{s.versi}"
    st.plotly_chart(fig, key=kunci, selection_mode="points", config=config_png(nama_png),
                    on_select=lambda: pilih_batang(kunci, kunci_state),
                    use_container_width=True)
def tile(label, nilai, pembanding, seri, warna=BIRU):
    with st.container(border=True):
        st.caption(label); st.subheader(nilai); st.caption(pembanding)
        st.plotly_chart(charts.build_sparkline(seri, warna), use_container_width=True,
                        config=config_png("tile_" + label.lower().replace(" ", "_")))

with st.sidebar:
    st.subheader("Pilihan")
    st.caption(f"Filter aktif: {s.komoditas} · {s.daerah}")
    st.selectbox("Kabupaten/kota", daftar_daerah, key="daerah")
    st.selectbox("Komoditas", daftar_komoditas, key="komoditas")
    st.button("Reset ke keadaan awal", on_click=reset)
    st.caption("Salin tautan kondisi ini:")
    st.code(f"?daerah={s.daerah.replace(' ', '+')}&komoditas={s.komoditas.replace(' ', '+')}",
            language=None)
st.query_params.update(daerah=s.daerah, komoditas=s.komoditas)
state = State(s.komoditas, s.daerah, harian["tanggal"].min(), akhir)
@st.cache_data(show_spinner=False)
def indeks_semua():
    return pd.concat([indeks(harian, k).assign(komoditas=k)
                      for k in sorted(harian["komoditas"].unique())], ignore_index=True)
semua_indeks = indeks_semua()
agregat_semua = (semua_indeks.groupby(["tanggal", "kabkota"], as_index=False)
    .agg(indeks=("indeks", "median"), n_pasar=("n_pasar", "median")))
agregat_semua["harga"] = agregat_semua["indeks"]
agregat_semua["median"] = 100.0
agregat_semua["n_daerah"] = agregat_semua.groupby("tanggal")["kabkota"].transform("nunique")
data_k = agregat_semua if s.komoditas == SEMUA else indeks(harian, s.komoditas)
kini = data_k[data_k["tanggal"] == akhir].sort_values("indeks", ascending=False)
n_daerah = int(kini["n_daerah"].iloc[0]) if not kini.empty else 0
median_label = f"median {n_daerah} kabupaten/kota"
milik = data_k if s.daerah == SEMUA else data_k[data_k["kabkota"] == s.daerah]
hari_ini = milik[milik["tanggal"] == akhir]
naik = kenaikan_30_hari(prov).reset_index(); teratas = naik.iloc[0]
daerah_naik = naik_tiga_minggu(harian, TELUR)
rinci_semua = semua_indeks[(semua_indeks["tanggal"] >= akhir - pd.DateOffset(days=29)) &
                           (semua_indeks["indeks"] > AMBANG)]
if s.komoditas != SEMUA: rinci_semua = rinci_semua[rinci_semua["komoditas"] == s.komoditas]
if s.daerah != SEMUA: rinci_semua = rinci_semua[rinci_semua["kabkota"] == s.daerah]
rinci = rinci_semua.sort_values("indeks", ascending=False)

st.title("Harga Bahan Pokok Jawa Timur")
st.caption("Untuk analis pemantauan harga Dinas Perindustrian dan Perdagangan Jawa Timur "
           "yang menentukan kabupaten/kota prioritas operasi pasar dan sidak harga.")
st.info(f"Filter aktif: {s.komoditas} · {s.daerah} · data sampai {tanggal(akhir)}. "
        f"Ukuran bawaan indeks terhadap {median_label} (median = 100). "
        "Keadaan awal menampilkan semua komoditas dan semua kabupaten/kota. "
        "Pilih filter pada sidebar atau klik batang, baris telur, atau titik scatter untuk fokus; "
        "Reset kembali ke Semua. Oranye berarti perlu perhatian.")

# Tile berpembanding dan sparkline (K3), bukan angka telanjang.
prov_teratas = prov[prov["komoditas"] == teratas["komoditas"]].tail(30)["harga"]
seri_daerah = milik.tail(30)["indeks"] if not milik.empty else [100]
telur_seri = (harian[harian["komoditas"] == TELUR].groupby("tanggal")["harga"].median().tail(21))
p5_seri = milik[milik["tanggal"] >= akhir - pd.DateOffset(days=29)]["indeks"] if not milik.empty else [100]
nilai_p2 = ("38 kabupaten/kota" if s.daerah == SEMUA else
            f"{rupiah(hari_ini.iloc[0]['harga'])} · {persen(hari_ini.iloc[0]['indeks']-100)}"
            if not hari_ini.empty else "Tidak tercatat")
pembanding_p2 = ("semua komoditas, pilih kabupaten/kota untuk rincian" if s.daerah == SEMUA else
                 f"terhadap median {rupiah(hari_ini.iloc[0]['median'])} · {s.daerah}"
                 if not hari_ini.empty else f"di {s.daerah} pada {tanggal(akhir)}")
kolom = st.columns(4)
with kolom[0]: tile("P1 kenaikan terbesar 30 hari", f"{teratas['komoditas']} {persen(teratas['persen'])}",
                    f"{rupiah(teratas['sebelum'])} menjadi {rupiah(teratas['kini'])}", prov_teratas, ORANYE)
with kolom[1]: tile("P2 posisi kabupaten/kota terpilih", nilai_p2, pembanding_p2, seri_daerah)
with kolom[2]: tile("P3 telur naik berturut-turut", f"{len(daerah_naik)} kabupaten/kota",
                    "median mingguan, tiga blok tujuh hari", telur_seri)
with kolom[3]: tile("P5 kejadian di atas ambang", f"{len(rinci)} kejadian",
                    f"di atas {AMBANG}% {median_label}, 30 hari terakhir", p5_seri, ORANYE)

st.caption("P1 IKHTISAR · P3 TREN")
kiri, kanan = st.columns([2, 1])
with kiri:
    with st.container(border=True):
        st.subheader(f"{teratas['komoditas']} berubah {persen(teratas['persen'])} dalam 30 hari")
        grafik_pilih(charts.build_p1(prov, state), "g_komoditas", "komoditas",
                     f"perubahan_30_hari_{s.komoditas.replace(' ', '_')}")
with kanan:
    with st.container(border=True):
        st.subheader(f"{len(daerah_naik)} kabupaten/kota: {TELUR} naik berturut-turut")
        kunci_telur = f"g_telur_{s.versi}_{s.daerah}"
        st.dataframe(pd.DataFrame({"Kabupaten/kota": daerah_naik}), hide_index=True, height=300,
            on_select=lambda: pilih_baris(kunci_telur, daerah_naik),
            selection_mode="single-row", key=kunci_telur)
        mulai_blok = akhir - pd.DateOffset(days=7 * JUMLAH_MINGGU - 1)
        st.caption(f"Median mingguan naik dari blok ke blok, {JUMLAH_MINGGU} blok tujuh hari, "
                   f"{tanggal(mulai_blok)} sampai {tanggal(akhir)}. Klik satu kabupaten/kota.")

st.caption("P2 PERBANDINGAN DAN TREN HARGA")
kiri, kanan = st.columns([1, 2])
with kiri:
    with st.container(border=True):
        st.subheader("Peringkat kabupaten/kota")
        if kini.empty:
            kosong(f"Tidak ada data {s.komoditas} pada tanggal terakhir {tanggal(akhir)}.",
                   "Pilih komoditas lain pada sidebar.")
        else:
            with st.container(height=380):
                fig_rank = (charts.build_peringkat_semua(agregat_semua, state, akhir)
                            if s.komoditas == SEMUA else charts.build_peringkat(harian, state))
                grafik_pilih(fig_rank, "g_daerah", "daerah",
                    f"peringkat_{s.komoditas.replace(' ', '_')}_{s.daerah.replace(' ', '_')}")
        st.caption(f"{len(kini)} dari {len(daftar_daerah)} kabupaten/kota punya data pada tanggal ini.")
with kanan:
    with st.container(border=True):
        if s.daerah == SEMUA or s.komoditas == SEMUA:
            st.subheader("Ikhtisar semua data: median indeks")
            st.caption("Pilih komoditas dan kabupaten/kota pada sidebar, atau klik grafik, "
                       "untuk melihat harga dan tren fokus.")
            sumber = milik if s.daerah != SEMUA else data_k
            deret = sumber.groupby("tanggal")["indeks"].median()
            label = f"{s.komoditas} · {s.daerah}"
            st.plotly_chart(charts.build_tren_semua(deret, label, akhir),
                use_container_width=True, config=config_png("tren_semua"))
        elif milik.empty:
            kosong(f"{s.komoditas} tidak tercatat di {s.daerah}.",
                   "Pilih kabupaten/kota atau komoditas lain pada sidebar.")
        else:
            if hari_ini.empty:
                kosong(f"Tidak ada data {s.komoditas} di {s.daerah} pada tanggal terakhir {tanggal(akhir)}.",
                       "Pilih kabupaten/kota atau komoditas lain pada sidebar.")
            else:
                b = hari_ini.iloc[0]
                st.subheader(f"{rupiah(b['harga'])} · {persen(b['indeks'] - 100)} dari median {rupiah(b['median'])}")
                st.caption(f"Jumlah pasar pelapor: {int(b['n_pasar'])} · median dari {n_daerah} kabupaten/kota")
            st.plotly_chart(charts.build_tren(harian, state), use_container_width=True,
                config=config_png(f"tren_{s.komoditas.replace(' ', '_')}_{s.daerah.replace(' ', '_')}"))

# Rincian atas permintaan dalam tab (K4): jawaban P5 dan P4 tetap terlihat ringkas di tile dan judul tab.
tab_p5, tab_p4 = st.tabs([f"P5 Rincian · {len(rinci)} kejadian di atas {AMBANG}%",
                          f"P4 Hubungan · {BERAS} dan {MINYAK}"])
with tab_p5:
    st.subheader(f"Tanggal di atas {AMBANG}% {median_label}, 30 hari terakhir")
    if rinci.empty:
        kosong(f"Tidak ada tanggal {s.komoditas} di {s.daerah} di atas ambang {AMBANG}% "
               f"{median_label} pada 30 hari terakhir.",
               "Pilih kabupaten/kota atau komoditas lain pada sidebar.")
    else:
        tampil = rinci if s.daerah != SEMUA and s.komoditas != SEMUA else rinci.head(20)
        if len(tampil) < len(rinci):
            st.caption(f"Menampilkan 20 indeks tertinggi dari {len(rinci)} kejadian. "
                       "Pilih komoditas dan kabupaten/kota untuk rincian fokus.")
        tabel = pd.DataFrame({"Tanggal": [tanggal(t) for t in tampil["tanggal"]],
            "Komoditas": list(tampil["komoditas"]),
            "Kabupaten/kota": list(tampil["kabkota"]),
            "Harga (Rp)": [desimal(v, 0) for v in tampil["harga"]],
            "Median (Rp)": [desimal(v, 0) for v in tampil["median"]],
            "Indeks": [desimal(v) for v in tampil["indeks"]]})
        st.dataframe(tabel, hide_index=True)
        st.download_button("Unduh CSV rincian ini", tabel.to_csv(index=False),
            f"{s.daerah.replace(' ', '_')}_{s.komoditas.replace(' ', '_')}_di_atas_{AMBANG}persen.csv",
            "text/csv")
with tab_p4:
    st.subheader(f"{BERAS} dan {MINYAK} pada {tanggal(akhir)}")
    silang, kurang, tabel_dua = dua_komoditas(harian, BERAS, MINYAK)
    kiri, kanan = st.columns([2, 1])
    with kiri:
        kunci = f"g_hubungan_{s.versi}"
        st.plotly_chart(charts.build_scatter(harian, state), key=kunci, selection_mode="points",
            on_select=lambda: pilih_titik(kunci), use_container_width=True,
            config=config_png(f"hubungan_beras_minyak_{s.daerah.replace(' ', '_')}"))
        st.caption("Klik satu titik. Titik lebih besar memuat beberapa kabupaten/kota berharga sama; "
                   "klik titik kelompok memilih kabupaten/kota terpilih bila ia anggotanya, selain itu "
                   "anggota pertama menurut abjad. Garis putus-putus adalah median tiap komoditas.")
    with kanan:
        total = int(silang.values.sum())
        persen_baris = (silang.div(silang.sum(axis=1).replace(0, 1), axis=0) * 100).round(0).astype(int)
        st.table(silang.astype(int).astype(str) + " (" + persen_baris.astype(str) + "% dari baris)")
        st.caption(f"Jumlah kabupaten/kota per kelompok; persen dari jumlah tiap baris. "
                   f"Kabupaten/kota lengkap: {total}. Data tidak lengkap: {kurang}.")

with st.expander("Sumber dan metode"):
    st.markdown(METODE + " " + DEFINISI)
