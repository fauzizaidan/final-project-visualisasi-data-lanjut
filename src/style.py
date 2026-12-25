"""Gaya tunggal: palet, template, anotasi sumber."""
BIRU, ABU, ORANYE, GELAP, TEKS = "#16697a", "#a7b0b8", "#c2410c", "#0b3b47", "#334155"
SKALA = [[0, "#fde68a"], [0.5, "#f8fafc"], [1, "#16697a"]]  # divergen sekitar median

def terapkan(fig, kondisi, akhir, tinggi=None):
    fig.add_annotation(text=f"Sumber: Siskaperbapo Jawa Timur · data sampai {akhir:%d-%m-%Y} · {kondisi}",
        xref="paper", yref="paper", x=0, y=-0.16, xanchor="left", yanchor="top",
        showarrow=False, font=dict(size=10, color="#52606d"))
    fig.update_layout(separators=",.", margin=dict(l=0, r=10, t=40, b=80),
        hovermode="closest", paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        font=dict(color="#0f172a", size=12), title_font=dict(color="#0f172a"),
        legend=dict(font=dict(color="#0f172a")))
    fig.update_xaxes(color="#0f172a", tickfont=dict(color="#0f172a"),
        title_font=dict(color="#0f172a"), gridcolor="#cbd5e1", linecolor="#64748b")
    fig.update_yaxes(color="#0f172a", tickfont=dict(color="#0f172a"),
        title_font=dict(color="#0f172a"), gridcolor="#cbd5e1", linecolor="#64748b")
    if tinggi: fig.update_layout(height=tinggi)
    return fig

def config_png(nama):
    return {"toImageButtonOptions": {"format": "png", "filename": nama}}
