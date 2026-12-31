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

st.set_page_config(page_title="Harga Bahan Pokok Jawa Timur", layout="wide")
st.markdown("""<style>
/* Tema terang dikunci juga di .streamlit/config.toml. Warna teks eksplisit
   mencegah teks putih tema gelap tampil di latar terang. */
.stApp{background:#f1f5f9;color:#0f172a}
[data-testid="stHeader"],[data-testid="stToolbar"]{background:transparent!important}
[data-testid="stAppViewContainer"],[data-testid="stMain"],[data-testid="stMainBlockContainer"]{background:#f1f5f9!important}
.block-container{padding-top:4.4rem;padding-bottom:1rem;max-width:1500px;color:#0f172a;background:transparent!important}
.stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp span,.stApp label,.stApp li{color:#0f172a}
h1{font-size:1.85rem!important;margin:0 0 .15rem;line-height:1.2} h2{font-size:1.12rem!important;margin:.3rem 0}
h3{font-size:1rem!important} [data-testid="stCaptionContainer"]{font-size:.86rem;color:#334155;opacity:1;line-height:1.45}
[data-testid="stCaptionContainer"] p{color:#334155}
[data-testid="stAlert"]{padding:.5rem .8rem;color:#0f172a}
[data-testid="stAlert"] p,[data-testid="stAlert"] span{color:#0f172a}
[data-testid="stVerticalBlockBorderWrapper"]{background:transparent!important;color:#0f172a;border:none!important;border-radius:14px!important;box-shadow:none!important;padding:0!important}
[data-testid="stVerticalBlockBorderWrapper"]>div{background:#ffffff;border:1px solid #dbe3ea;border-radius:14px!important;overflow:hidden;box-shadow:0 1px 3px rgba(15,23,42,.06);padding:.35rem .55rem}
[data-testid="stExpander"] details{background:#ffffff;border:1px solid #dbe3ea;border-radius:14px!important;overflow:hidden;box-shadow:0 1px 3px rgba(15,23,42,.06)}
[data-testid="stExpander"] summary{border-radius:14px!important;min-height:44px}
.stButton button{min-height:44px}
[data-testid="stAlert"]{border-radius:14px!important;overflow:hidden}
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
/* Responsif: panel bertumpuk di layar sempit, tanpa gulir menyamping. */
@media(max-width:900px){
 .block-container{padding:3.6rem .65rem .8rem!important}
 [data-testid="stHorizontalBlock"]{flex-wrap:wrap!important;gap:.65rem!important}
 [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{flex:1 1 100%!important;min-width:0!important;width:100%!important}
 /* Empat tile menjadi dua kali dua, bukan empat baris panjang. */
 [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(4):last-child)>[data-testid="stColumn"]{flex:1 1 calc(50% - .65rem)!important;width:calc(50% - .65rem)!important}
   [data-testid="stDataFrame"],[data-testid="stTable"]{overflow-x:auto!important;max-width:100%!important}
 [data-testid="stPlotlyChart"]{max-width:100%!important;overflow:hidden}
 .modebar{transform:scale(.82);transform-origin:top right}
}
@media(max-width:560px){
 h1{font-size:1.32rem!important} h2{font-size:1.02rem!important;line-height:1.35!important}
 h3{font-size:.96rem!important} .stApp p,.stApp li{font-size:.92rem;line-height:1.45}
 [data-testid="stCaptionContainer"]{font-size:.82rem;line-height:1.42}
 [data-testid="stVerticalBlockBorderWrapper"]>div{padding:.3rem .4rem}
 [data-testid="stAlert"]{padding:.45rem .6rem}
 [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(4):last-child)>[data-testid="stColumn"]{flex:1 1 100%!important;width:100%!important}
 .stButton button,[data-testid="stDownloadButton"] button{min-height:44px;width:100%}
 [data-baseweb="select"]>div{min-height:44px}
}
</style>""", unsafe_allow_html=True)
try:
    harian, prov = muat()
except Exception as exc:
    st.error(f"Data tidak bisa dimuat ({exc}). Jalankan `python prep.py` untuk membuat folder data/.")
    st.stop()
SEMUA = "Semua"
daftar_daerah = [SEMUA] + sorted(harian["kabkota"].unique())
daftar_komoditas = sorted(harian["komoditas"].unique())  # komoditas selalu satu pilihan, tanpa Semua
akhir = pd.Timestamp(harian["tanggal"].max())
s = st.session_state
for kunci, pilihan, awal in [("daerah", daftar_daerah, AWAL_KABKOTA),
                             ("komoditas", daftar_komoditas, AWAL_KOMODITAS)]:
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
def pilih_daerah(nama): s.daerah = nama
def reset():
    s.daerah, s.komoditas = AWAL_KABKOTA, AWAL_KOMODITAS; s.versi += 1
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

st.query_params.update(daerah=s.daerah, komoditas=s.komoditas)
state = State(s.komoditas, s.daerah, harian["tanggal"].min(), akhir)
data_k = indeks(harian, s.komoditas)
kini = data_k[data_k["tanggal"] == akhir].sort_values("indeks", ascending=False)
n_daerah = int(kini["n_daerah"].iloc[0]) if not kini.empty else 0
median_label = f"median {n_daerah} kabupaten/kota"
milik = data_k if s.daerah == SEMUA else data_k[data_k["kabkota"] == s.daerah]
hari_ini = milik[milik["tanggal"] == akhir]
naik = kenaikan_30_hari(prov).reset_index(); teratas = naik.iloc[0]
daerah_naik = naik_tiga_minggu(harian, TELUR)
rinci = milik[(milik["tanggal"] >= akhir - pd.DateOffset(days=29)) &
              (milik["indeks"] > AMBANG)].sort_values("indeks", ascending=False)

with st.container(border=True):
    st.title("Harga Bahan Pokok Jawa Timur")
    st.caption("Untuk analis pemantauan harga Dinas Perindustrian dan Perdagangan Jawa Timur "
               "yang menentukan kabupaten/kota prioritas operasi pasar dan sidak harga.")
    st.info(f"Filter aktif: {s.komoditas} · {s.daerah} · data sampai {tanggal(akhir)}. "
            f"Ukuran bawaan indeks terhadap {median_label} (median = 100). "
            "Keadaan awal Cabe Rawit Merah untuk Semua kabupaten/kota. "
            "Buka Pilihan daerah dan komoditas di bagian atas dashboard atau klik batang, nama daerah pada daftar telur, atau titik scatter untuk fokus; "
            "Reset kembali ke Cabe Rawit Merah dan Semua kabupaten/kota. Oranye berarti perlu perhatian.")

with st.expander("Pilihan daerah dan komoditas", expanded=False):
    kolom_pilihan = st.columns([2, 2, 1])
    with kolom_pilihan[0]: st.selectbox("Kabupaten/kota", daftar_daerah, key="daerah")
    with kolom_pilihan[1]: st.selectbox("Komoditas", daftar_komoditas, key="komoditas")
    with kolom_pilihan[2]:
        st.caption("Keadaan awal")
        st.button("Reset ke keadaan awal", on_click=reset, use_container_width=True)

# Tile berpembanding dan sparkline (K3), bukan angka telanjang.
prov_teratas = prov[prov["komoditas"] == teratas["komoditas"]].tail(30)["harga"]
seri_daerah = (milik.groupby("tanggal")["harga"].median().tail(30)
               if s.daerah == SEMUA else milik.tail(30)["harga"])
telur_seri = (harian[harian["komoditas"] == TELUR].groupby("tanggal")["harga"].median().tail(21))
p5_seri = (milik[milik["tanggal"] >= akhir - pd.DateOffset(days=29)]
           .groupby("tanggal")["indeks"].max())
nilai_p2 = ((f"Indeks tertinggi {desimal(kini.iloc[0]['indeks'])}" if not kini.empty else "Tidak tercatat")
            if s.daerah == SEMUA else
            f"{rupiah(hari_ini.iloc[0]['harga'])} · {persen(hari_ini.iloc[0]['indeks']-100)}"
            if not hari_ini.empty else "Tidak tercatat")
pembanding_p2 = ((f"{kini.iloc[0]['kabkota']}, median {n_daerah} kabupaten/kota = 100"
                  if not kini.empty else s.komoditas) if s.daerah == SEMUA else
                 f"terhadap median {rupiah(hari_ini.iloc[0]['median'])} · {s.daerah}"
                 if not hari_ini.empty else f"di {s.daerah} pada {tanggal(akhir)}")
kolom = st.columns(4)
with kolom[0]: tile("P1 kenaikan terbesar 30 hari", f"{teratas['komoditas']} {persen(teratas['persen'])}",
                    f"{rupiah(teratas['sebelum'])} menjadi {rupiah(teratas['kini'])}", prov_teratas, ORANYE)
with kolom[1]: tile("P2 posisi kabupaten/kota terpilih", nilai_p2, pembanding_p2, seri_daerah)
with kolom[2]: tile("P3 telur naik berturut-turut", f"{len(daerah_naik)} dari {len(daftar_daerah) - 1} daerah",
                    "median mingguan, empat blok tujuh hari", telur_seri)
with kolom[3]: tile("P5 kejadian di atas ambang", f"{len(rinci)} kejadian",
                    f"di atas {AMBANG}% {median_label}, 30 hari terakhir", p5_seri, ORANYE)

st.caption("P1 IKHTISAR · P3 TREN")
kiri, kanan = st.columns([2, 1])
with kiri:
    with st.container(border=True):
        st.subheader(f"P1 · {teratas['komoditas']} naik terbesar: {persen(teratas['persen'])} dalam 30 hari")
        st.caption("P1 Ikhtisar: komoditas apa yang kenaikan harga provinsi resminya terbesar "
                   f"dibanding 30 hari sebelumnya? Jawaban: {teratas['komoditas']} {persen(teratas['persen'])}, "
                   f"dari {rupiah(teratas['sebelum'])} menjadi {rupiah(teratas['kini'])}. "
                   "Batang biru adalah komoditas terpilih; oranye berarti perlu perhatian.")
        grafik_pilih(charts.build_p1(prov, state), "g_komoditas", "komoditas",
                     f"perubahan_30_hari_{s.komoditas.replace(' ', '_')}")
with kanan:
    with st.container(border=True):
        st.subheader(f"P3 · {len(daerah_naik)} kabupaten/kota: {TELUR} naik berturut-turut")
        st.caption("P3 Tren: kabupaten/kota mana saja yang median mingguan harga telur ayam rasnya "
                   f"naik tiga minggu berturut-turut? Jawaban: {len(daerah_naik)} kabupaten/kota pada daftar ini.")
        with st.container(height=300):
            for nama in daerah_naik:
                tanda = "● " if nama == s.daerah else ""
                st.button(f"{tanda}{nama}", key=f"p3_{nama}", use_container_width=True,
                          on_click=pilih_daerah, args=(nama,))
        mulai_blok = akhir - pd.DateOffset(days=7 * JUMLAH_MINGGU - 1)
        st.caption(f"Median mingguan naik dari blok ke blok, {JUMLAH_MINGGU} blok tujuh hari, "
                   f"{tanggal(mulai_blok)} sampai {tanggal(akhir)}. Klik nama kabupaten/kota.")
        telur = harian[harian["komoditas"] == TELUR].copy()
        telur["blok"] = (akhir - telur["tanggal"]).dt.days // 7
        median_blok = telur[telur["blok"] < JUMLAH_MINGGU].pivot_table(
            index="kabkota", columns="blok", values="harga", aggfunc="median")
        median_blok = median_blok.reindex(index=daerah_naik,
                                          columns=list(range(JUMLAH_MINGGU - 1, -1, -1)))
        bukti = pd.DataFrame({"Kabupaten/kota": daerah_naik})
        for i, kolom_blok in enumerate(median_blok.columns, 1):
            bukti[f"Blok {i}"] = [desimal(v / 1000, 1) for v in median_blok[kolom_blok]]
        bukti["Naik 1 ke 4"] = [persen((median_blok.iloc[i, -1] / median_blok.iloc[i, 0] - 1) * 100)
                                for i in range(len(daerah_naik))]
        with st.expander("Lihat median empat blok"):
            st.caption("Median harga tiap blok dalam Rp ribu per kg; nama daerah tetap terlihat saat tabel digeser.")
            st.dataframe(bukti, hide_index=True, use_container_width=True,
                column_config={"Kabupaten/kota": st.column_config.TextColumn(pinned=True, width="medium"),
                               **{f"Blok {i}": st.column_config.TextColumn(width="small") for i in range(1, 5)},
                               "Naik 1 ke 4": st.column_config.TextColumn(width="small")})

st.caption("P2 PERBANDINGAN DAN TREN HARGA")
kiri, kanan = st.columns([1, 2])
with kiri:
    with st.container(border=True):
        st.subheader(f"P2 · Peringkat {s.komoditas} per kabupaten/kota")
        if s.daerah == SEMUA and not kini.empty:
            st.caption("P2 Perbandingan: bagaimana posisi tiap kabupaten/kota terhadap median? "
                       f"Jawaban ringkas Semua daerah: tertinggi {kini.iloc[0]['kabkota']} "
                       f"indeks {desimal(kini.iloc[0]['indeks'])}, terendah {kini.iloc[-1]['kabkota']} "
                       f"indeks {desimal(kini.iloc[-1]['indeks'])}. Pilih satu kabupaten/kota untuk selisihnya.")
        elif not hari_ini.empty:
            b2 = hari_ini.iloc[0]
            st.caption("P2 Perbandingan: apakah harga kabupaten/kota terpilih lebih tinggi daripada median? "
                       f"Jawaban: {s.daerah} {rupiah(b2['harga'])}, {persen(b2['indeks'] - 100)} "
                       f"terhadap {median_label} {rupiah(b2['median'])}.")
        if kini.empty:
            kosong(f"Tidak ada data {s.komoditas} pada tanggal terakhir {tanggal(akhir)}.",
                   "Pilih komoditas lain pada Pilihan di bagian atas dashboard.")
        else:
            with st.container(height=596):
                fig_rank = charts.build_peringkat(harian, state)
                grafik_pilih(fig_rank, "g_daerah", "daerah",
                    f"peringkat_{s.komoditas.replace(' ', '_')}_{s.daerah.replace(' ', '_')}")
        st.caption(f"{len(kini)} dari {len(daftar_daerah) - 1} kabupaten/kota punya data pada tanggal ini. "
                   "Warna batang mengikuti indeks: biru di bawah median 100, hijau di sekitar median, "
                   "kuning-oranye di atas median, oranye kemerahan mendekati dan melewati ambang 120%. "
                   "Batang terpilih mempertahankan warnanya dan ditandai outline gelap tebal.")
with kanan:
    with st.container(border=True):
        if s.daerah == SEMUA:
            st.subheader(f"P2 · {s.komoditas} di Semua kabupaten/kota: sebaran indeks")
            st.caption("Median indeks selalu 100 menurut definisinya, jadi panel ini menampilkan "
                       "sebarannya: pita kuartil 1 sampai 3 dan indeks tertinggi tiap hari. "
                       "Pilih satu kabupaten/kota untuk harga dan tren fokusnya.")
            st.plotly_chart(charts.build_tren_semua_daerah(harian, state),
                use_container_width=True,
                config=config_png(f"tren_semua_daerah_{s.komoditas.replace(' ', '_')}"))
        elif milik.empty:
            kosong(f"{s.komoditas} tidak tercatat di {s.daerah}.",
                   "Pilih kabupaten/kota atau komoditas lain pada Pilihan di bagian atas dashboard.")
        else:
            if hari_ini.empty:
                kosong(f"Tidak ada data {s.komoditas} di {s.daerah} pada tanggal terakhir {tanggal(akhir)}.",
                       "Pilih kabupaten/kota atau komoditas lain pada Pilihan di bagian atas dashboard.")
            else:
                b = hari_ini.iloc[0]
                st.subheader(f"{rupiah(b['harga'])} · {persen(b['indeks'] - 100)} dari median {rupiah(b['median'])}")
                st.caption(f"Jumlah pasar pelapor: {int(b['n_pasar'])} · median dari {n_daerah} kabupaten/kota")
            st.plotly_chart(charts.build_tren(harian, state), use_container_width=True,
                config=config_png(f"tren_{s.komoditas.replace(' ', '_')}_{s.daerah.replace(' ', '_')}"))

# P4 lalu P5 ditampilkan langsung agar jawabannya terlihat tanpa klik.
with st.container(border=True):
    st.subheader(f"P4 · {BERAS} dan {MINYAK} pada {tanggal(akhir)}")
    silang, kurang, tabel_dua = dua_komoditas(harian, BERAS, MINYAK)
    st.caption("P4 Hubungan: apakah kabupaten/kota dengan harga beras medium di atas median "
               "cenderung juga memiliki harga minyak goreng curah di atas median? "
               f"Jawaban: tidak cenderung. Beras di atas median dan minyak di atas median "
               f"{int(silang.iloc[0, 0])} kabupaten/kota, beras di atas median dan minyak tidak "
               f"di atas median {int(silang.iloc[0, 1])}, beras tidak di atas median dan minyak "
               f"di atas median {int(silang.iloc[1, 0])}, keduanya tidak di atas median "
               f"{int(silang.iloc[1, 1])}, data tidak lengkap {kurang}.")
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

with st.container(border=True):
    st.subheader(f"P5 · {len(rinci)} kejadian {s.komoditas} di atas {AMBANG}% {median_label}")
    if s.daerah == SEMUA:
        st.caption("P5 Rincian: tanggal apa saja harga melewati 120% median dalam 30 hari terakhir? "
                   f"Jawaban ringkas Semua daerah: {len(rinci)} kejadian"
                   + (f", indeks tertinggi {desimal(rinci.iloc[0]['indeks'])} di "
                      f"{rinci.iloc[0]['kabkota']} pada {tanggal(rinci.iloc[0]['tanggal'])}. "
                      "Pilih satu kabupaten/kota untuk tanggal rincinya." if not rinci.empty else "."))
    else:
        st.caption("P5 Rincian: tanggal apa saja harga kabupaten/kota terpilih melewati 120% median "
                   f"dalam 30 hari terakhir? Jawaban: {len(rinci)} tanggal pada tabel ini.")
    if rinci.empty:
        kosong(f"Tidak ada tanggal {s.komoditas} di {s.daerah} di atas ambang {AMBANG}% "
               f"{median_label} pada 30 hari terakhir.",
               "Pilih kabupaten/kota atau komoditas lain pada Pilihan di bagian atas dashboard.")
    else:
        tampil = rinci
        tabel = pd.DataFrame({"Tanggal": [tanggal(t) for t in tampil["tanggal"]],
            "Komoditas": list(tampil["komoditas"]),
            "Kabupaten/kota": list(tampil["kabkota"]),
            "Harga (Rp)": [desimal(v, 0) for v in tampil["harga"]],
            "Median (Rp)": [desimal(v, 0) for v in tampil["median"]],
            "Indeks": [desimal(v) for v in tampil["indeks"]]})
        st.dataframe(tabel, hide_index=True, height=392)
        st.download_button("Unduh CSV rincian ini", tabel.to_csv(index=False),
            f"{s.daerah.replace(' ', '_')}_{s.komoditas.replace(' ', '_')}_di_atas_{AMBANG}persen.csv",
            "text/csv")
with st.expander("Sumber dan metode"):
    st.markdown(METODE + " " + DEFINISI)
