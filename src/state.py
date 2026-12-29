"""Satu objek state untuk notebook dan dashboard."""
from dataclasses import dataclass, replace
import pandas as pd

AWAL_KABKOTA = "Semua"
AWAL_KOMODITAS = "Cabe Rawit Merah"

@dataclass(frozen=True)
class State:
    komoditas: str = AWAL_KOMODITAS
    kabkota: str = AWAL_KABKOTA
    awal: object = None
    akhir: object = None
    def ganti(self, **kw):
        return replace(self, **kw)

def apply_filters(df, state):
    """Saring baris menurut komoditas, kabupaten/kota, dan rentang tanggal state."""
    hasil = df
    if "komoditas" in hasil and state.komoditas and state.komoditas != "Semua":
        hasil = hasil[hasil["komoditas"] == state.komoditas]
    if "kabkota" in hasil and state.kabkota and state.kabkota != "Semua":
        hasil = hasil[hasil["kabkota"] == state.kabkota]
    if "tanggal" in hasil:
        if state.awal is not None:
            hasil = hasil[hasil["tanggal"] >= pd.Timestamp(state.awal)]
        if state.akhir is not None:
            hasil = hasil[hasil["tanggal"] <= pd.Timestamp(state.akhir)]
    return hasil
