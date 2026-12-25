"""Format angka Indonesia untuk teks tampilan."""


def desimal(nilai, digit=2, tanda=False):
    teks = f"{nilai:+,.{digit}f}" if tanda else f"{nilai:,.{digit}f}"
    return teks.replace(",", "X").replace(".", ",").replace("X", ".")


def persen(nilai, tanda=True):
    return desimal(nilai, 2, tanda) + "%"


def rupiah(nilai):
    return "Rp" + desimal(nilai, 0)


def tanggal(nilai):
    return nilai.strftime("%d-%m-%Y")
