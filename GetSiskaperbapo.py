#!/usr/bin/env python3
"""
Pengambil data harga bahan pokok Siskaperbapo Jawa Timur.

Jalur yang dipakai: halaman "Harga Konsumen per Komoditas"
(https://siskaperbapo.jatimprov.go.id/harga-komoditas).
Satu pengiriman form = 1 komoditas x jendela 7 hari x seluruh pasar
(121 pasar pada uji 17 Desember 2026) + baris provinsi.

Skrip ini hanya memakai pustaka standar Python 3.10+.
Form tidak diasumsikan: nama field, method, action, field tersembunyi,
dan nilai opsi komoditas dibaca dari HTML halaman pada saat berjalan,
karena situs tidak menyediakan unduhan/ekspor dan URL tidak berubah
saat filter diganti.

Contoh:
  # Uji satu pengiriman dulu (sangat disarankan):
  python3 ambil_siskaperbapo.py --limit 1

  # Ambil 10 komoditas utama, Jan 2025 - Des 2026:
  python3 ambil_siskaperbapo.py --start 2025-01-01 --end 2026-12-17

  # Komoditas tertentu saja:
  python3 ambil_siskaperbapo.py --commodities "cabe rawit merah" "bawang merah"

Hasil: CSV format panjang (satu baris = satu pasar/provinsi x satu tanggal
x satu komoditas). HTML mentah tiap pengiriman disimpan di folder cache
sehingga pengambilan yang terputus bisa dilanjutkan tanpa mengulang
permintaan yang sudah berhasil (jalankan perintah yang sama lagi).

Catatan etika: beri jeda antarpermintaan (bawaan 1 detik), jangan
menaikkan kecepatan, dan periksa ketentuan situs/pemilik data sebelum
pengambilan massal. Data hasil pengambilan dibekukan sebagai berkas
dataset untuk aplikasi; jangan mengambil ulang dari aplikasi yang
sudah ter-deploy.
"""

from __future__ import annotations

import argparse
import csv
import http.cookiejar
import re
import sys
import time
import unicodedata
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import HTTPCookieProcessor, Request, build_opener

BASE_URL = "https://siskaperbapo.jatimprov.go.id/harga-komoditas"
USER_AGENT = (
    "Mozilla/5.0 (compatible; pengambilan-data-tugas-kuliah/1.0; "
    "kontak: mahasiswa Telkom University)"
)

# Kata kunci komoditas bawaan. Dicocokkan ke teks opsi dropdown situs,
# jadi ejaan situs ("Cabe", bukan "Cabai") tidak masalah.
DEFAULT_COMMODITIES = [
    "beras premium",
    "beras medium",
    "gula kristal putih",
    "minyak goreng curah",
    "daging ayam ras",
    "telur ayam ras",
    "cabe rawit merah",
    "cabe merah keriting",
    "bawang merah",
    "bawang putih",
]

# 38 kabupaten/kota Jawa Timur, untuk mengenali baris judul wilayah
# pada tabel per komoditas (baris judul bernilai "-").
KABKOTA_JATIM = [
    "Kabupaten Bangkalan", "Kabupaten Banyuwangi", "Kabupaten Blitar",
    "Kabupaten Bojonegoro", "Kabupaten Bondowoso", "Kabupaten Gresik",
    "Kabupaten Jember", "Kabupaten Jombang", "Kabupaten Kediri",
    "Kabupaten Lamongan", "Kabupaten Lumajang", "Kabupaten Madiun",
    "Kabupaten Magetan", "Kabupaten Malang", "Kabupaten Mojokerto",
    "Kabupaten Nganjuk", "Kabupaten Ngawi", "Kabupaten Pacitan",
    "Kabupaten Pamekasan", "Kabupaten Pasuruan", "Kabupaten Ponorogo",
    "Kabupaten Probolinggo", "Kabupaten Sampang", "Kabupaten Sidoarjo",
    "Kabupaten Situbondo", "Kabupaten Sumenep", "Kabupaten Trenggalek",
    "Kabupaten Tuban", "Kabupaten Tulungagung",
    "Kota Batu", "Kota Blitar", "Kota Kediri", "Kota Madiun",
    "Kota Malang", "Kota Mojokerto", "Kota Pasuruan",
    "Kota Probolinggo", "Kota Surabaya",
]


def normalize(text: str) -> str:
    """Huruf kecil, tanpa aksen, 'cabai' -> 'cabe', spasi dirapikan."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower().replace("cabai", "cabe")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


KABKOTA_NORM = {normalize(n): n for n in KABKOTA_JATIM}
# Bentuk singkatan yang mungkin dipakai situs: "Kab. Malang", "Kota Malang".
for _name in KABKOTA_JATIM:
    KABKOTA_NORM[normalize(_name.replace("Kabupaten", "Kab."))] = _name


# --------------------------------------------------------------------------
# Parser HTML minimal (form + tabel), cukup untuk struktur halaman ini.
# --------------------------------------------------------------------------
class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.forms: list[dict] = []
        self.tables: list[list[list[str]]] = []
        self._form: dict | None = None
        self._select: dict | None = None
        self._option: dict | None = None
        self._table: list[list[str]] | None = None
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form":
            self._form = {
                "action": a.get("action", ""),
                "method": (a.get("method") or "get").lower(),
                "inputs": [],
                "selects": [],
            }
        elif tag == "input" and self._form is not None:
            self._form["inputs"].append(
                {
                    "name": a.get("name", ""),
                    "type": (a.get("type") or "text").lower(),
                    "value": a.get("value", ""),
                }
            )
        elif tag == "select" and self._form is not None:
            self._select = {"name": a.get("name", ""), "options": []}
        elif tag == "option" and self._select is not None:
            self._option = {"value": a.get("value"), "text": ""}
        elif tag == "table":
            self._table = []
        elif tag == "tr" and self._table is not None:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_data(self, data):
        if self._option is not None:
            self._option["text"] += data
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag):
        if tag == "option" and self._option is not None and self._select is not None:
            text = re.sub(r"\s+", " ", self._option["text"]).strip()
            value = self._option["value"]
            self._select["options"].append(
                {"value": text if value is None else value, "text": text}
            )
            self._option = None
        elif tag == "select" and self._select is not None and self._form is not None:
            self._form["selects"].append(self._select)
            self._select = None
        elif tag == "form" and self._form is not None:
            self.forms.append(self._form)
            self._form = None
        elif tag in ("td", "th") and self._cell is not None and self._row is not None:
            self._row.append(re.sub(r"\s+", " ", "".join(self._cell)).strip())
            self._cell = None
        elif tag == "tr" and self._row is not None and self._table is not None:
            if self._row:
                self._table.append(self._row)
            self._row = None
        elif tag == "table" and self._table is not None:
            if self._table:
                self.tables.append(self._table)
            self._table = None


def parse_page(html: str) -> PageParser:
    parser = PageParser()
    parser.feed(html)
    parser.close()
    return parser


# --------------------------------------------------------------------------
# Klien HTTP dengan cookie sesi dan percobaan ulang.
# --------------------------------------------------------------------------
class Client:
    def __init__(self, delay: float, retries: int) -> None:
        self.delay = delay
        self.retries = retries
        self.opener = build_opener(
            HTTPCookieProcessor(http.cookiejar.CookieJar())
        )
        self._last_request = 0.0

    def fetch(self, url: str, data: dict | None = None) -> str:
        last_error: Exception | None = None
        for attempt in range(1, self.retries + 1):
            wait = self.delay - (time.monotonic() - self._last_request)
            if wait > 0:
                time.sleep(wait)
            headers = {"User-Agent": USER_AGENT, "Accept-Language": "id-ID,id;q=0.9"}
            body = None
            if data is not None:
                body = urlencode(data).encode("utf-8")
                headers["Content-Type"] = "application/x-www-form-urlencoded"
                headers["Referer"] = BASE_URL
            request = Request(url, data=body, headers=headers)
            try:
                with self.opener.open(request, timeout=60) as response:
                    raw = response.read()
                    charset = response.headers.get_content_charset() or "utf-8"
                self._last_request = time.monotonic()
                return raw.decode(charset, errors="replace")
            except (HTTPError, URLError, TimeoutError) as exc:
                last_error = exc
                self._last_request = time.monotonic()
                if isinstance(exc, HTTPError) and exc.code in (403, 429):
                    raise RuntimeError(
                        f"Situs menjawab HTTP {exc.code}. Berhenti; jangan "
                        "memaksa. Periksa ketentuan situs atau coba lagi "
                        "di lain waktu dengan jeda lebih besar."
                    ) from exc
                if attempt < self.retries:
                    time.sleep(min(30, 2 ** attempt))
        raise RuntimeError(f"Gagal mengambil {url}: {last_error}")


# --------------------------------------------------------------------------
# Penemuan form dan pencocokan komoditas.
# --------------------------------------------------------------------------
def find_commodity_form(page: PageParser) -> tuple[dict, dict, str]:
    """Kembalikan (form, select_komoditas, nama_field_tanggal)."""
    best = None
    for form in page.forms:
        date_fields = [
            i["name"]
            for i in form["inputs"]
            if i["name"] and ("tanggal" in i["name"].lower() or i["type"] == "date")
        ]
        for select in form["selects"]:
            if len(select["options"]) >= 5 and date_fields:
                candidate = (len(select["options"]), form, select, date_fields[0])
                if best is None or candidate[0] > best[0]:
                    best = candidate
    if best is None:
        raise RuntimeError(
            "Form komoditas tidak ditemukan di halaman. Struktur situs "
            "mungkin berubah; periksa halaman secara manual di browser."
        )
    _, form, select, date_field = best
    if not select["name"]:
        raise RuntimeError(
            "Dropdown komoditas tidak punya atribut name yang terbaca. "
            "Periksa struktur form dengan DevTools (tab Network) lalu "
            "sesuaikan skrip ini."
        )
    return form, select, date_field


def match_commodity(options: list[dict], keyword: str) -> dict:
    key = normalize(keyword)
    exact_start = [
        o for o in options if normalize(o["text"]).startswith(key)
    ]
    contains = [o for o in options if key in normalize(o["text"])]
    pool = exact_start or contains
    if not pool:
        available = ", ".join(o["text"] for o in options[:15])
        raise RuntimeError(
            f"Komoditas '{keyword}' tidak ditemukan di dropdown. "
            f"Contoh opsi yang ada: {available}, ..."
        )
    # Pilih label terpendek agar varian turunan tidak ikut terpilih,
    # misalnya "Bawang Putih / kg" mengalahkan varian yang lebih panjang.
    return min(pool, key=lambda o: len(o["text"]))


def split_label(label: str) -> tuple[str, str]:
    if "/" in label:
        name, unit = label.rsplit("/", 1)
        return name.strip(), unit.strip()
    return label.strip(), ""


# --------------------------------------------------------------------------
# Parsing tabel hasil: No | Lokasi | 7 kolom tanggal.
# --------------------------------------------------------------------------
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def parse_price(text: str) -> float | None:
    text = (text or "").strip()
    if text in ("", "-", "0", "0,00"):
        return None  # tidak tercatat, bukan harga nol
    cleaned = text.replace(".", "").replace(",", ".")
    cleaned = re.sub(r"[^0-9.\-]", "", cleaned)
    try:
        value = float(cleaned)
    except ValueError:
        return None
    return value if value > 0 else None


def parse_result_table(html: str, commodity_label: str, window_end: date) -> list[dict]:
    page = parse_page(html)
    commodity, unit = split_label(commodity_label)
    downloaded_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    for table in page.tables:
        header_idx = None
        dates: list[str] = []
        for idx, row in enumerate(table):
            found = [c for c in row if DATE_RE.fullmatch(c.strip())]
            if len(found) >= 2 and any("lokasi" in normalize(c) for c in row):
                header_idx = idx
                dates = found
                break
        if header_idx is None:
            continue

        records: list[dict] = []
        current_kabkota = ""
        for row in table[header_idx + 1:]:
            if len(row) < 2 + len(dates):
                continue
            location = row[1].strip()
            values = row[2:2 + len(dates)]
            loc_norm = normalize(location)

            if "jawa timur" in loc_norm and (
                "propinsi" in loc_norm or "provinsi" in loc_norm
            ):
                level, kabkota, pasar = "provinsi", "Provinsi Jawa Timur", ""
            elif loc_norm in KABKOTA_NORM:
                current_kabkota = KABKOTA_NORM[loc_norm]
                continue  # baris judul wilayah, nilainya "-"
            else:
                level, kabkota, pasar = "pasar", current_kabkota, location

            for day, raw_value in zip(dates, values):
                records.append(
                    {
                        "tanggal": day,
                        "komoditas": commodity,
                        "satuan": unit,
                        "level_lokasi": level,
                        "kabupaten_kota": kabkota,
                        "pasar": pasar,
                        "harga": parse_price(raw_value),
                        "tanggal_akhir_jendela": window_end.isoformat(),
                        "sumber_url": BASE_URL,
                        "diunduh_pada_utc": downloaded_at,
                    }
                )
        if records:
            return records

    raise RuntimeError(
        "Tabel hasil tidak ditemukan pada respons. Kemungkinan form "
        "membutuhkan token/sesi yang belum tertangani, atau struktur "
        "halaman berubah. Simpan HTML respons (folder cache) dan "
        "periksa isinya sebelum melanjutkan pengambilan massal."
    )


# --------------------------------------------------------------------------
# Program utama.
# --------------------------------------------------------------------------
def window_ends(start: date, end: date) -> list[date]:
    """Tanggal akhir jendela 7 hari yang menutupi [start, end]."""
    ends = []
    cursor = start + timedelta(days=6)
    while cursor <= end:
        ends.append(cursor)
        cursor += timedelta(days=7)
    if not ends or ends[-1] < end:
        ends.append(end)
    return ends


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", normalize(text)).strip("-")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Ambil data harga Siskaperbapo per komoditas (jendela 7 hari)."
    )
    ap.add_argument("--start", default="2025-01-01", help="tanggal mulai YYYY-MM-DD")
    ap.add_argument(
        "--end",
        default=date.today().isoformat(),
        help="tanggal akhir YYYY-MM-DD (bawaan: hari ini)",
    )
    ap.add_argument(
        "--commodities",
        nargs="+",
        default=DEFAULT_COMMODITIES,
        help="kata kunci komoditas, dicocokkan ke dropdown situs",
    )
    ap.add_argument("--output", default="data/siskaperbapo_harga_pasar.csv")
    ap.add_argument("--cache-dir", default="data/cache_siskaperbapo")
    ap.add_argument("--delay", type=float, default=1.0, help="jeda antarpermintaan (detik)")
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument(
        "--limit",
        type=int,
        default=0,
        help="batasi jumlah pengiriman form (0 = tanpa batas); pakai 1 untuk uji",
    )
    ap.add_argument(
        "--refresh",
        action="store_true",
        help="abaikan cache HTML dan ambil ulang dari situs",
    )
    args = ap.parse_args(argv)

    start = date.fromisoformat(args.start)
    end = date.fromisoformat(args.end)
    if end < start:
        ap.error("--end tidak boleh sebelum --start")

    cache_dir = Path(args.cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    client = Client(delay=args.delay, retries=args.retries)

    print(f" Membuka {BASE_URL} untuk membaca struktur form ...")
    home_html = client.fetch(BASE_URL)
    form, select, date_field = find_commodity_form(parse_page(home_html))
    action_url = urljoin(BASE_URL, form["action"] or BASE_URL)
    method = form["method"]
    hidden = {
        i["name"]: i["value"]
        for i in form["inputs"]
        if i["type"] == "hidden" and i["name"]
    }
    print(
        f" Form ditemukan: method={method.upper()} action={action_url} "
        f"field_tanggal={date_field} field_komoditas={select['name']} "
        f"opsi={len(select['options'])} field_tersembunyi={list(hidden)}"
    )

    matched = []
    for keyword in args.commodities:
        option = match_commodity(select["options"], keyword)
        matched.append(option)
        print(f"  '{keyword}' -> '{option['text']}'")

    ends = window_ends(start, end)
    jobs = [(option, window_end) for option in matched for window_end in ends]
    if args.limit:
        jobs = jobs[: args.limit]
    print(
        f" Rencana: {len(matched)} komoditas x {len(ends)} jendela 7 hari "
        f"= {len(jobs)} pengiriman form."
    )

    all_records: list[dict] = []
    for number, (option, window_end) in enumerate(jobs, start=1):
        cache_file = cache_dir / f"{slugify(option['text'])}_{window_end}.html"
        if cache_file.exists() and not args.refresh:
            html = cache_file.read_text(encoding="utf-8", errors="replace")
            source = "cache"
        else:
            payload = dict(hidden)
            payload[date_field] = window_end.isoformat()
            payload[select["name"]] = option["value"]
            if method == "get":
                html = client.fetch(f"{action_url}?{urlencode(payload)}")
            else:
                html = client.fetch(action_url, data=payload)
            cache_file.write_text(html, encoding="utf-8")
            source = "situs"
        records = parse_result_table(html, option["text"], window_end)
        # Buang tanggal di luar rentang yang diminta (jendela pertama/terakhir).
        records = [
            r for r in records if start.isoformat() <= r["tanggal"] <= end.isoformat()
        ]
        all_records.extend(records)
        print(
            f" [{number}/{len(jobs)}] {option['text']} s.d. {window_end} "
            f"({source}): {len(records)} baris"
        )

    # Hilangkan duplikat akibat jendela yang tumpang tindih di ujung rentang.
    unique: dict[tuple, dict] = {}
    for record in all_records:
        key = (
            record["tanggal"],
            record["komoditas"],
            record["level_lokasi"],
            record["kabupaten_kota"],
            record["pasar"],
        )
        unique[key] = record
    rows = sorted(
        unique.values(),
        key=lambda r: (r["komoditas"], r["tanggal"], r["kabupaten_kota"], r["pasar"]),
    )

    fieldnames = [
        "tanggal", "komoditas", "satuan", "level_lokasi", "kabupaten_kota",
        "pasar", "harga", "tanggal_akhir_jendela", "sumber_url",
        "diunduh_pada_utc",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    missing = sum(1 for r in rows if r["harga"] is None)
    markets = {(r["kabupaten_kota"], r["pasar"]) for r in rows if r["pasar"]}
    print(f"\n Selesai. {len(rows)} baris ditulis ke {output_path}")
    print(f" Pasar teramati: {len(markets)}; harga kosong: {missing} "
          f"({missing / len(rows):.1%} dari baris)" if rows else "")
    print(" Langkah berikutnya: periksa outlier harga per pasar dan "
          "agregatkan ke kabupaten/kota (mis. median pasar) sebelum "
          "dipakai aplikasi.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
