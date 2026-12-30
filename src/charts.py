"""Fungsi murni pembangun figur. Notebook dan dashboard memanggil fungsi yang sama."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from src.data import AMBANG, JUMLAH_MINGGU, dua_komoditas, indeks, kenaikan_30_hari, naik_tiga_minggu
from src.format import persen
from src.konten import BERAS, MINYAK, TELUR
from src.style import ABU, BIRU, GELAP, ORANYE, SKALA, terapkan

def _akhir(df): return pd.Timestamp(df["tanggal"].max())

def _warna_indeks(nilai):
    """Gradasi satu skala untuk semua daerah: biru di bawah median,
    hijau-kuning mendekati dan melewati median, oranye di atas ambang."""
    titik = [(60, (29, 78, 216)), (85, (22, 138, 173)), (100, (82, 183, 136)),
             (112, (244, 162, 97)), (AMBANG, (231, 111, 81)), (140, (194, 65, 12))]
    nilai = min(max(float(nilai), titik[0][0]), titik[-1][0])
    for (x0, c0), (x1, c1) in zip(titik, titik[1:]):
        if nilai <= x1:
            t = (nilai - x0) / (x1 - x0)
            rgb = tuple(round(a + t * (b - a)) for a, b in zip(c0, c1))
            return "#%02x%02x%02x" % rgb
    return ORANYE

def _batang(df, x, y, terpilih, judul_x, hover, custom, garis=(), label=None,
            oranye_ambang=False, gradasi_indeks=False, warna_terpilih=None):
    fig = px.bar(df, x=x, y=y, orientation="h", labels={x: judul_x, y: ""})
    # Batang terpilih mempertahankan warna nilainya; pilihan ditandai outline.
    warna = [(warna_terpilih if warna_terpilih and n == terpilih else
              _warna_indeks(v) if gradasi_indeks else
              (ORANYE if oranye_ambang and v > AMBANG else ABU))
             for n, v in zip(df[y], df[x])]
    fig.update_traces(marker=dict(color=warna, line=dict(
        color=[GELAP if n == terpilih else "rgba(0,0,0,0)" for n in df[y]],
        width=[3 if n == terpilih else 0 for n in df[y]])),
        customdata=custom, hovertemplate=hover)
    if label is not None:
        fig.update_traces(text=label, textposition="outside", cliponaxis=False)
        lo, hi = min(0, df[x].min()), max(0, df[x].max()); r = max(hi-lo, 1)
        fig.update_xaxes(range=[lo-r*0.12, hi+r*0.18])
    for nilai, teks, posisi, *geser in garis:
        fig.add_vline(x=nilai, line_dash="dash", line_color="#8a8f94",
                      annotation_text=teks, annotation_position=posisi,
                      annotation_yshift=geser[0] if geser else 0,
                      annotation_xanchor="right",
                      annotation_font=dict(size=11, color="#334155"),
                      annotation_bgcolor="rgba(255,255,255,0.88)",
                      annotation_borderpad=2)
    fig.update_yaxes(autorange="reversed", dtick=1)
    fig.update_layout(height=max(270, 15*len(df)+30))
    return fig

def build_p1(prov, state):
    naik = kenaikan_30_hari(prov).reset_index()
    fig = _batang(naik, "persen", "komoditas", state.komoditas,
        "Perubahan harga provinsi resmi 30 hari (%)",
        "%{y}<br>Perubahan: %{x:+,.2f}%<br>Harga 30 hari lalu: Rp%{customdata[0]:,.0f}"
        "<br>Harga kini: Rp%{customdata[1]:,.0f}<extra></extra>",
        naik[["sebelum", "kini"]].to_numpy(), garis=[(0, "0%", "bottom left")],
        label=[persen(v) for v in naik["persen"]], warna_terpilih=BIRU)
    fig.update_layout(height=380)
    return terapkan(fig, f"komoditas terpilih {state.komoditas}", _akhir(prov))

def build_peringkat(harian, state):
    data = indeks(harian, state.komoditas); akhir = _akhir(harian)
    kini = data[data["tanggal"] == akhir].sort_values("indeks", ascending=False)
    n = int(kini["n_daerah"].iloc[0]) if not kini.empty else 0
    fig = _batang(kini, "indeks", "kabkota", state.kabkota,
        "Indeks terhadap median (median = 100)",
        "%{y}<br>Indeks: %{x:,.2f}<br>Harga: Rp%{customdata[1]:,.0f}"
        "<br>Median: Rp%{customdata[2]:,.0f}<br>Jumlah pasar pelapor: %{customdata[3]:,.0f}<extra></extra>",
        kini[["kabkota", "harga", "median", "n_pasar"]].to_numpy(),
        garis=[(100, "median 100", "bottom right"), (AMBANG, f"ambang {AMBANG}%", "bottom right", -20)],
        label=[f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") if n == state.kabkota else "" for n, v in zip(kini["kabkota"], kini["indeks"])],
        oranye_ambang=True, gradasi_indeks=True)
    fig.update_xaxes(range=[0, max(AMBANG * 1.22, kini["indeks"].max() * 1.18)])
    return terapkan(fig, f"{state.komoditas} · {state.kabkota}", akhir)

def build_tren(harian, state):
    data = indeks(harian, state.komoditas); akhir = _akhir(harian)
    milik = data[data["kabkota"] == state.kabkota]
    kini = data[data["tanggal"] == akhir]
    n = int(kini["n_daerah"].iloc[0]) if not kini.empty else 0
    deret = (milik.set_index("tanggal")[["harga", "median"]].asfreq("D")
             .rename(columns={"harga": state.kabkota, "median": f"Median {n} kabupaten/kota"}))
    deret["Ambang 120% median"] = deret.iloc[:, 1] * AMBANG / 100
    fig = px.line(deret, labels={"value": "Harga (Rp)", "tanggal": "", "variable": ""},
                  color_discrete_sequence=[BIRU, "#8a8f94", "#d97706"])
    fig.update_traces(line=dict(dash="dash"), selector=dict(name="Ambang 120% median"))
    for t in fig.data:
        t.hovertemplate = "%{x|%d-%m-%Y}<br>" + t.name + ": Rp%{y:,.0f}<extra></extra>"
    awal = akhir - pd.DateOffset(days=90); terlihat = deret.loc[awal:akhir]
    lo, hi = terlihat.min().min(), terlihat.max().max()
    if pd.notna(lo) and pd.notna(hi) and hi > lo:
        fig.update_yaxes(range=[lo-(hi-lo)*0.08, hi+(hi-lo)*0.08])
    fig.update_xaxes(range=[awal, akhir], rangeslider_visible=True,
        tickformat="%d-%m-%Y", hoverformat="%d-%m-%Y",
        rangeslider=dict(bgcolor="rgba(128,128,128,0.15)", thickness=0.08))
    fig.update_layout(hovermode="x unified")
    return terapkan(fig, f"{state.komoditas} · {state.kabkota}", akhir, tinggi=372,
                    margin_bawah=158, geser_sumber=-108)

def build_p3(harian, state):
    """Peta panas median blok telur untuk kabupaten/kota yang naik berturut-turut."""
    akhir = _akhir(harian); daftar = naik_tiga_minggu(harian, TELUR)
    df = harian[harian["komoditas"] == TELUR].copy()
    df["blok"] = (akhir - df["tanggal"]).dt.days // 7
    tabel = df[df["blok"] < JUMLAH_MINGGU].pivot_table(
        index="kabkota", columns="blok", values="harga", aggfunc="median")
    kolom = list(range(JUMLAH_MINGGU - 1, -1, -1))
    tabel = tabel.reindex(index=daftar, columns=kolom)
    label = []
    for b in kolom:
        tgl_akhir = akhir - pd.DateOffset(days=7*b); tgl_awal = tgl_akhir - pd.DateOffset(days=6)
        label.append(f"{tgl_awal:%d-%m-%Y} s.d. {tgl_akhir:%d-%m-%Y}")
    fig = go.Figure(go.Heatmap(z=tabel.values, x=label, y=tabel.index, colorscale="Cividis",
        hovertemplate="%{y}<br>%{x}<br>Median: Rp%{z:,.0f}/kg<extra></extra>",
        colorbar=dict(title="Rp/kg")))
    fig.update_yaxes(autorange="reversed")
    return terapkan(fig, f"{TELUR} · {len(daftar)} kabupaten/kota naik", akhir,
                    tinggi=max(360, 18*len(daftar)))

def build_scatter(harian, state):
    akhir = _akhir(harian)
    silang, kurang, tabel = dua_komoditas(harian, BERAS, MINYAK)
    titik = tabel.dropna().reset_index(); med_b, med_m = tabel[BERAS].median(), tabel[MINYAK].median()
    kelompok = []
    for (hb, hm), anggota in titik.groupby([BERAS, MINYAK], sort=False):
        nama = sorted(anggota["kabkota"])
        label = ", ".join(nama[:3]) + (f", +{len(nama)-3} lainnya" if len(nama) > 3 else "")
        kelompok.append({BERAS: hb, MINYAK: hm, "jumlah": len(nama), "label": label,
            "tujuan": state.kabkota if state.kabkota in nama else nama[0],
            "terpilih": state.kabkota in nama})
    k = pd.DataFrame(kelompok)
    fig = px.scatter(k, x=BERAS, y=MINYAK,
        labels={BERAS: f"{BERAS} (Rp/kg)", MINYAK: f"{MINYAK} (Rp/kg)"})
    fig.add_vline(x=med_b, line_dash="dash", line_color="#8a8f94",
                  annotation_text="median beras", annotation_position="top left", annotation_font=dict(size=11,color="#475569"))
    fig.add_hline(y=med_m, line_dash="dash", line_color="#8a8f94",
                  annotation_text="median minyak", annotation_position="bottom right", annotation_font=dict(size=11,color="#475569"))
    fig.update_traces(marker=dict(size=[9+3*(n-1) for n in k["jumlah"]],
        color=[BIRU if r["terpilih"] else (ORANYE if r[BERAS] > med_b and r[MINYAK] > med_m else ABU)
               for _, r in k.iterrows()]),
        customdata=k[["tujuan", "label", "jumlah"]].to_numpy(),
        hovertemplate=("%{customdata[1]}<br>Jumlah kabupaten/kota: %{customdata[2]:,.0f}"
            "<br>Harga beras medium: Rp%{x:,.0f}/kg"
            "<br>Harga minyak goreng curah: Rp%{y:,.0f}/kg<extra></extra>"))
    return terapkan(fig, f"{BERAS} dan {MINYAK} · {state.kabkota}", akhir, tinggi=340)

def build_kelengkapan(harian, state):
    """Konteks: pangsa hari tercatat per kabupaten/kota kali komoditas."""
    total = harian["tanggal"].nunique()
    tabel = (harian.groupby(["kabkota", "komoditas"]).size().unstack(fill_value=0) / total * 100)
    fig = go.Figure(go.Heatmap(z=tabel.values, x=tabel.columns, y=tabel.index,
        colorscale="Cividis", zmin=0, zmax=100,
        hovertemplate="%{y}<br>%{x}<br>Hari tercatat: %{z:,.1f}%<extra></extra>",
        colorbar=dict(title="% hari")))
    fig.update_yaxes(autorange="reversed"); fig.update_xaxes(tickangle=-30)
    return terapkan(fig, "kelengkapan seluruh rentang", _akhir(harian), tinggi=620)

def build_ikhtisar(harian, prov, state):
    """Konteks: indeks harga provinsi semua komoditas, awal rentang = 100."""
    tabel = prov.pivot_table(index="tanggal", columns="komoditas", values="harga").sort_index()
    indeks100 = tabel / tabel.iloc[0] * 100
    fig = px.line(indeks100, labels={"value": "Indeks harga provinsi (awal = 100)",
                                     "tanggal": "", "variable": "Komoditas"})
    for t in fig.data:
        t.hovertemplate = "%{x|%d-%m-%Y}<br>" + t.name + ": %{y:,.1f}<extra></extra>"
        t.line.width = 3 if t.name == state.komoditas else 1.2
        if t.name != state.komoditas: t.opacity = 0.45
    fig.update_xaxes(tickformat="%d-%m-%Y", hoverformat="%d-%m-%Y")
    fig.update_layout(hovermode="x unified")
    return terapkan(fig, f"semua komoditas · terpilih {state.komoditas}", _akhir(prov), tinggi=380)

def build_sebaran(harian, state):
    """Konteks: sebaran indeks antarkabupaten/kota per komoditas, tanggal terakhir."""
    akhir = _akhir(harian); potongan = []
    for komoditas in sorted(harian["komoditas"].unique()):
        d = indeks(harian, komoditas); d = d[d["tanggal"] == akhir]
        potongan.append(d[["komoditas", "kabkota", "indeks"]])
    df = pd.concat(potongan)
    fig = px.box(df, x="indeks", y="komoditas", points="all",
        labels={"indeks": "Indeks terhadap median kabupaten/kota", "komoditas": ""},
        color_discrete_sequence=[BIRU])
    fig.update_traces(hovertemplate="%{y}<br>Indeks: %{x:,.2f}<extra></extra>", jitter=0.35)
    fig.add_vline(x=100, line_dash="dash", line_color="#8a8f94", annotation_text="median 100", annotation_position="top left", annotation_bgcolor="rgba(255,255,255,0.88)", annotation_borderpad=2)
    fig.add_vline(x=AMBANG, line_dash="dash", line_color=ORANYE, annotation_text="ambang 120%", annotation_position="top right")
    return terapkan(fig, "semua komoditas · tanggal terakhir", akhir, tinggi=420)

def build_sparkline(seri, warna=BIRU):
    fig = go.Figure(go.Scatter(y=list(seri), mode="lines", line=dict(color=warna, width=2),
        hovertemplate="Nilai: %{y:,.2f}<extra></extra>"))
    fig.update_layout(separators=",.", title=dict(text=""), height=64, margin=dict(l=0, r=0, t=2, b=14),
        xaxis=dict(visible=False), yaxis=dict(visible=False), showlegend=False,
        paper_bgcolor="#ffffff", plot_bgcolor="#ffffff", font=dict(color="#0f172a"))
    fig.add_annotation(text="Sumber: Siskaperbapo Jawa Timur", xref="paper", yref="paper",
        x=0, y=-0.28, showarrow=False, font=dict(size=7, color="#64748b"))
    return fig

def build_tren_semua_daerah(harian, state):
    """Tren satu komoditas untuk Semua kabupaten/kota.

    Median indeks selalu 100 menurut definisinya, jadi yang ditampilkan
    adalah sebarannya: pita kuartil 1 sampai 3 dan indeks tertinggi tiap
    hari. Garis datar median saja tidak memberi informasi.
    """
    akhir = _akhir(harian)
    data = indeks(harian, state.komoditas)
    ringkas = data.groupby("tanggal")["indeks"].agg(
        q1=lambda s: s.quantile(0.25), median="median",
        q3=lambda s: s.quantile(0.75), tertinggi="max")
    awal = akhir - pd.DateOffset(days=90)
    ringkas = ringkas.loc[awal:akhir]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ringkas.index, y=ringkas["q3"], mode="lines",
        name="Kuartil 3", line=dict(color=BIRU, width=1),
        hovertemplate="%{x|%d-%m-%Y}<br>Kuartil 3: %{y:,.2f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=ringkas.index, y=ringkas["q1"], mode="lines",
        name="Kuartil 1", line=dict(color=BIRU, width=1), fill="tonexty",
        fillcolor="rgba(22,105,122,0.18)",
        hovertemplate="%{x|%d-%m-%Y}<br>Kuartil 1: %{y:,.2f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=ringkas.index, y=ringkas["median"], mode="lines",
        name="Median (100)", line=dict(color=GELAP, width=2),
        hovertemplate="%{x|%d-%m-%Y}<br>Median: %{y:,.2f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=ringkas.index, y=ringkas["tertinggi"], mode="lines",
        name="Indeks tertinggi", line=dict(color=ORANYE, width=1.5),
        hovertemplate="%{x|%d-%m-%Y}<br>Indeks tertinggi: %{y:,.2f}<extra></extra>"))
    fig.add_hline(y=AMBANG, line_dash="dash", line_color=ORANYE,
                  annotation_text="ambang 120%")
    fig.update_xaxes(range=[awal, akhir], tickformat="%d-%m-%Y",
                     hoverformat="%d-%m-%Y", rangeslider_visible=True,
                     rangeslider=dict(bgcolor="rgba(100,116,139,0.18)", thickness=0.08))
    fig.update_yaxes(title="Indeks terhadap median kabupaten/kota")
    fig.update_layout(hovermode="x unified", legend=dict(orientation="h", y=1.12))
    return terapkan(fig, f"{state.komoditas} · Semua kabupaten/kota", akhir, tinggi=392,
                    margin_bawah=158, geser_sumber=-108)
