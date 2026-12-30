"""Gaya tunggal: palet, template, anotasi sumber."""
BIRU, ABU, ORANYE, GELAP, TEKS = "#16697a", "#a7b0b8", "#c2410c", "#0b3b47", "#334155"
SKALA = [[0, "#fde68a"], [0.5, "#f8fafc"], [1, "#16697a"]]  # divergen sekitar median

def terapkan(fig, kondisi, akhir, tinggi=None, margin_bawah=112, geser_sumber=-62):
    # Anotasi sumber digeser dalam piksel dari tepi bawah area plot agar
    # selalu berada di bawah label sumbu, berapa pun tinggi figurnya.
    # Figur ber-rangeslider memakai margin dan geseran lebih besar.
    fig.add_annotation(text=("Sumber: Siskaperbapo Jawa Timur<br>"
                             f"data sampai {akhir:%d-%m-%Y}<br>" + kondisi.replace(" · ", "<br>")),
        xref="paper", yref="paper", x=0, y=0, xanchor="left", yanchor="top",
        yshift=geser_sumber, showarrow=False, font=dict(size=10, color="#475569"))
    # Teks judul wajib eksplisit: title_font tanpa text membuat Plotly
    # menampilkan tulisan "undefined" di atas grafik.
    judul_legenda = fig.layout.legend.title.text or ""
    fig.update_layout(separators=",.", margin=dict(l=0, r=24, t=34, b=margin_bawah + 52),
        hovermode="closest", paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        font=dict(color="#0f172a", size=12),
        title=dict(text="", font=dict(color="#0f172a")),
        legend=dict(font=dict(color="#0f172a"),
                    title=dict(text=judul_legenda, font=dict(color="#0f172a"))))
    fig.update_xaxes(color="#0f172a", tickfont=dict(color="#0f172a"), automargin=True,
        title=dict(text=fig.layout.xaxis.title.text or "", standoff=10,
                   font=dict(color="#334155", size=12)),
        gridcolor="#cbd5e1", linecolor="#64748b")
    fig.update_yaxes(color="#0f172a", tickfont=dict(color="#0f172a"), automargin=True,
        title=dict(text=fig.layout.yaxis.title.text or "",
                   font=dict(color="#0f172a")),
        gridcolor="#cbd5e1", linecolor="#64748b")
    if tinggi: fig.update_layout(height=tinggi)
    return fig

def config_png(nama):
    return {"toImageButtonOptions": {"format": "png", "filename": nama}}
