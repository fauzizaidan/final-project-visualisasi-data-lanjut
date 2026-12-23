#!/usr/bin/env python3
"""Olah hasil mentah Siskaperbapo menjadi dataset kabupaten/kota + laporan QA.

Hanya pustaka standar Python 3.10+.

Masukan bawaan : data/siskaperbapo_harga_pasar.csv
Keluaran       : data/siskaperbapo_kabkota_harian.csv
                 data/laporan_qa_siskaperbapo.md
                 data/jawaban_lima_pertanyaan_draf.md
                 data/hasil_olahan_siskaperbapo.zip

Harga kabupaten/kota adalah median harga pasar yang melaporkan pada
tanggal dan komoditas yang sama. Nilai kosong dan 0 diperlakukan sebagai
data hilang. Outlier ditandai di laporan, tidak dihapus diam-diam.
"""

from __future__ import annotations

import argparse
import csv
import statistics
import sys
import unicodedata
import zipfile
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(text.lower().replace("cabai", "cabe").split())


def parse_price(raw: str | None) -> float | None:
    if raw is None:
        return None
    raw = raw.strip()
    if raw in ("", "-", "0", "0.0"):
        return None
    try:
        value = float(raw.replace(".", "").replace(",", ".")
                      if raw.count(".") and "," in raw else raw)
    except ValueError:
        return None
    return value if value > 0 else None


def fmt_num(value: float | None, digits: int = 0) -> str:
    if value is None:
        return "-"
    return f"{value:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_pct(value: float | None) -> str:
    if value is None:
        return "-"
    return f"{value:+.2f}%".replace(".", ",")


def find_commodity(commodities: list[str], *keywords: str) -> str | None:
    """Cari komoditas yang namanya memuat semua kata kunci (ternormalisasi)."""
    for name in commodities:
        norm = normalize(name)
        if all(normalize(k) in norm for k in keywords):
            return name
    return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Agregatkan harga pasar Siskaperbapo ke kabupaten/kota "
                    "dan buat laporan QA serta draf jawaban lima pertanyaan.")
    ap.add_argument("--input", default="data/siskaperbapo_harga_pasar.csv")
    ap.add_argument("--output-dir", default="data")
    ap.add_argument("--kabkota", default="Kota Surabaya",
                    help="kabupaten/kota contoh untuk pertanyaan 2 dan 5")
    args = ap.parse_args(argv)

    input_path = Path(args.input)
    out_dir = Path(args.output_dir)
    if not input_path.exists():
        print(f"Berkas masukan tidak ditemukan: {input_path}", file=sys.stderr)
        print("Jalankan skrip ini dari folder yang sama dengan hasil "
              "pengambilan, atau beri --input <path>.", file=sys.stderr)
        return 1
    out_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict] = []
    seen: dict[tuple, float | None] = {}
    duplicate_rows = 0
    conflicting_duplicates = 0
    with input_path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        required = {"tanggal", "komoditas", "satuan", "level_lokasi",
                    "kabupaten_kota", "pasar", "harga"}
        missing_cols = required - set(reader.fieldnames or [])
        if missing_cols:
            print(f"Kolom wajib tidak ada: {sorted(missing_cols)}",
                  file=sys.stderr)
            return 1
        for raw in reader:
            key = (raw["tanggal"], raw["komoditas"], raw["level_lokasi"],
                   raw["kabupaten_kota"], raw["pasar"])
            price = parse_price(raw["harga"])
            if key in seen:
                duplicate_rows += 1
                if seen[key] != price:
                    conflicting_duplicates += 1
                continue
            seen[key] = price
            rows.append({
                "tanggal": date.fromisoformat(raw["tanggal"]),
                "komoditas": raw["komoditas"].strip(),
                "satuan": (raw["satuan"] or "").strip(),
                "level": raw["level_lokasi"].strip(),
                "kabkota": raw["kabupaten_kota"].strip(),
                "pasar": raw["pasar"].strip(),
                "harga": price,
            })

    if not rows:
        print("Tidak ada baris terbaca.", file=sys.stderr)
        return 1

    market_rows = [r for r in rows if r["level"] == "pasar"]
    province_rows = [r for r in rows if r["level"] == "provinsi"]
    commodities = sorted({r["komoditas"] for r in rows})
    units = {}
    for r in rows:
        units.setdefault(r["komoditas"], r["satuan"])
    kabkotas = sorted({r["kabkota"] for r in market_rows if r["kabkota"]})
    markets = sorted({(r["kabkota"], r["pasar"]) for r in market_rows if r["pasar"]})
    all_dates = sorted({r["tanggal"] for r in rows})
    first_day, last_day = all_dates[0], all_dates[-1]
    expected_days = (last_day - first_day).days + 1

    province_price: dict[tuple[date, str], float] = {}
    for r in province_rows:
        if r["harga"] is not None:
            province_price[(r["tanggal"], r["komoditas"])] = r["harga"]

    # --- Agregasi pasar -> kabupaten/kota (median) ---
    groups: dict[tuple, list[float]] = defaultdict(list)
    group_total: Counter = Counter()
    for r in market_rows:
        key = (r["tanggal"], r["komoditas"], r["kabkota"])
        group_total[key] += 1
        if r["harga"] is not None:
            groups[key].append(r["harga"])

    agg: dict[tuple, dict] = {}
    for key, prices in groups.items():
        day, commodity, kabkota = key
        agg[key] = {
            "tanggal": day, "komoditas": commodity,
            "satuan": units.get(commodity, ""), "kabkota": kabkota,
            "median": statistics.median(prices),
            "min": min(prices), "max": max(prices),
            "pelapor": len(prices), "total_pasar": group_total[key],
        }

    # Median 38 kabupaten/kota per tanggal-komoditas.
    by_day_commodity: dict[tuple, list[float]] = defaultdict(list)
    for (day, commodity, _), item in agg.items():
        by_day_commodity[(day, commodity)].append(item["median"])
    median38 = {k: statistics.median(v) for k, v in by_day_commodity.items()}

    agg_path = out_dir / "siskaperbapo_kabkota_harian.csv"
    with agg_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow([
            "tanggal", "komoditas", "satuan", "kabupaten_kota",
            "harga_median_pasar", "harga_min_pasar", "harga_max_pasar",
            "jumlah_pasar_pelapor", "jumlah_pasar_teramati",
            "harga_provinsi_resmi", "median_38_kabupaten_kota",
            "indeks_terhadap_median_38", "indeks_terhadap_provinsi",
        ])
        for key in sorted(agg):
            item = agg[key]
            day, commodity = item["tanggal"], item["komoditas"]
            prov = province_price.get((day, commodity))
            med38 = median38.get((day, commodity))
            writer.writerow([
                day.isoformat(), commodity, item["satuan"], item["kabkota"],
                f"{item['median']:.2f}", f"{item['min']:.2f}",
                f"{item['max']:.2f}", item["pelapor"], item["total_pasar"],
                f"{prov:.2f}" if prov else "",
                f"{med38:.2f}" if med38 else "",
                f"{item['median'] / med38 * 100:.2f}" if med38 else "",
                f"{item['median'] / prov * 100:.2f}" if prov else "",
            ])

    # --- QA ---
    missing_market = sum(1 for r in market_rows if r["harga"] is None)
    missing_province = sum(1 for r in province_rows if r["harga"] is None)

    outliers = []
    for r in market_rows:
        if r["harga"] is None:
            continue
        ref = province_price.get((r["tanggal"], r["komoditas"]))
        if ref is None:
            ref = median38.get((r["tanggal"], r["komoditas"]))
        if ref:
            ratio = r["harga"] / ref
            if ratio < 0.5 or ratio > 2.0:
                outliers.append((abs(ratio - 1), ratio, r, ref))
    outliers.sort(key=lambda x: -x[0])
    outlier_by_market = Counter(
        (r["kabkota"], r["pasar"]) for _, _, r, _ in outliers)

    per_commodity = []
    for commodity in commodities:
        c_rows = [r for r in market_rows if r["komoditas"] == commodity]
        c_missing = sum(1 for r in c_rows if r["harga"] is None)
        c_dates = len({r["tanggal"] for r in c_rows})
        per_commodity.append((commodity, units.get(commodity, ""),
                              len(c_rows), c_missing, c_dates))

    markets_per_kabkota = Counter(k for k, _ in markets)

    qa_lines = [
        "# Laporan QA dataset Siskaperbapo",
        "",
        f"- Berkas mentah: `{input_path}`",
        f"- Baris mentah terbaca (setelah duplikat persis dibuang): {len(rows):,}".replace(",", "."),
        f"- Baris pasar: {len(market_rows):,}; baris provinsi: {len(province_rows):,}".replace(",", "."),
        f"- Duplikat kunci dibuang: {duplicate_rows} "
        f"(di antaranya harga berbeda: {conflicting_duplicates})",
        f"- Rentang tanggal: {first_day} sampai {last_day} "
        f"({len(all_dates)} tanggal teramati dari {expected_days} hari kalender)",
        f"- Komoditas: {len(commodities)}; kabupaten/kota: {len(kabkotas)}; "
        f"pasar: {len(markets)}",
        f"- Harga pasar kosong: {missing_market:,} "
        f"({missing_market / max(len(market_rows), 1):.1%})".replace(",", "."),
        f"- Harga provinsi kosong: {missing_province:,} "
        f"({missing_province / max(len(province_rows), 1):.1%})".replace(",", "."),
        f"- Baris agregat kabupaten/kota-harian: {len(agg):,}".replace(",", "."),
        "",
        "## Per komoditas (baris pasar)",
        "",
        "| Komoditas | Satuan | Baris | Kosong | Tanggal teramati |",
        "|---|---|---:|---:|---:|",
    ]
    for commodity, unit, total, miss, ndays in per_commodity:
        qa_lines.append(
            f"| {commodity} | {unit} | {total:,} | {miss:,} "
            f"({miss / max(total, 1):.1%}) | {ndays} |".replace(",", "."))
    qa_lines += [
        "",
        "## Pasar per kabupaten/kota",
        "",
        ", ".join(f"{k}: {markets_per_kabkota[k]}" for k in kabkotas),
        "",
        "## Outlier kandidat",
        "",
        "Definisi: harga pasar di bawah 50% atau di atas 200% harga provinsi "
        "pada tanggal dan komoditas yang sama (bila harga provinsi kosong, "
        "dipakai median 38 kabupaten/kota). Outlier tidak dihapus; harga "
        "kabupaten/kota memakai median pasar sehingga pengaruhnya terbatas, "
        "tetapi pasar yang berulang muncul perlu diperiksa sebelum aplikasi "
        "dibangun.",
        "",
        f"- Jumlah baris pasar outlier: {len(outliers):,} "
        f"({len(outliers) / max(len(market_rows), 1):.2%} baris pasar)".replace(",", "."),
    ]
    if outlier_by_market:
        qa_lines.append("- Pasar dengan outlier terbanyak: " + ", ".join(
            f"{pasar} ({kabkota}) {count}x"
            for (kabkota, pasar), count in outlier_by_market.most_common(10)))
    if outliers:
        qa_lines += ["", "| Tanggal | Komoditas | Pasar | Kabupaten/kota | "
                     "Harga | Acuan | Rasio |",
                     "|---|---|---|---|---:|---:|---:|"]
        for _, ratio, r, ref in outliers[:20]:
            qa_lines.append(
                f"| {r['tanggal']} | {r['komoditas']} | {r['pasar']} | "
                f"{r['kabkota']} | {fmt_num(r['harga'])} | {fmt_num(ref)} | "
                f"{ratio:.2f} |")
    qa_lines += [
        "",
        "## Catatan metode",
        "",
        "- Harga kabupaten/kota adalah median harga pasar pelapor, bukan "
        "angka resmi per kabupaten/kota dari situs.",
        "- Indeks terhadap median 38 dan terhadap harga provinsi resmi "
        "tersedia di berkas agregat sebagai bentuk ternormalisasi.",
        "- Periksa komoditas dengan tanggal teramati jauh di bawah rentang "
        "penuh dan kabupaten/kota dengan pasar pelapor sedikit sebelum "
        "mengunci jawaban lima pertanyaan.",
    ]
    qa_path = out_dir / "laporan_qa_siskaperbapo.md"
    qa_path.write_text("\n".join(qa_lines) + "\n", encoding="utf-8")

    # --- Draf jawaban lima pertanyaan ---
    def price_on_or_before(day: date, commodity: str,
                           source: dict) -> tuple[date, float] | None:
        for back in range(0, 4):
            candidate = day - timedelta(days=back)
            if (candidate, commodity) in source:
                return candidate, source[(candidate, commodity)]
        return None

    def agg_price(day: date, commodity: str, kabkota: str) -> float | None:
        item = agg.get((day, commodity, kabkota))
        return item["median"] if item else None

    chosen = next((k for k in kabkotas
                   if normalize(k) == normalize(args.kabkota)), args.kabkota)
    cabai = find_commodity(commodities, "cabe", "rawit")
    telur = find_commodity(commodities, "telur", "ayam", "ras")
    beras = find_commodity(commodities, "beras", "medium")
    minyak = find_commodity(commodities, "minyak", "goreng", "curah")

    ans = [
        "# Draf jawaban lima pertanyaan (perlu diverifikasi)",
        "",
        f"Tanggal terakhir dataset: {last_day}. Kabupaten/kota contoh: "
        f"{chosen} (ganti dengan --kabkota). Jawaban ini dihitung dari "
        "berkas agregat yang sama dengan yang akan dipakai aplikasi; "
        "periksa laporan QA sebelum mengunci jawaban untuk pendaftaran "
        "dan laporan.",
        "",
        "## 1. Ikhtisar: kenaikan 30 hari terbesar",
        "",
    ]
    changes = []
    for commodity in commodities:
        now = price_on_or_before(last_day, commodity, province_price)
        before = price_on_or_before(last_day - timedelta(days=30),
                                    commodity, province_price)
        if now and before and before[1] > 0:
            changes.append(((now[1] / before[1] - 1) * 100, commodity,
                            now, before))
    changes.sort(reverse=True)
    if changes:
        pct, commodity, now, before = changes[0]
        ans.append(
            f"Berdasarkan harga provinsi resmi, kenaikan terbesar adalah "
            f"**{commodity}**: {fmt_num(before[1])} pada {before[0]} menjadi "
            f"{fmt_num(now[1])} pada {now[0]}, naik {fmt_pct(pct)}.")
        ans.append("")
        ans.append("Urutan lengkapnya: " + "; ".join(
            f"{c} {fmt_pct(p)}" for p, c, _, _ in changes) + ".")
    else:
        ans.append("Tidak dapat dihitung: harga provinsi pada tanggal "
                   "terakhir atau 30 hari sebelumnya tidak tersedia.")

    ans += ["", "## 2. Perbandingan: cabai rawit merah daerah contoh "
            "melawan median 38", ""]
    if cabai:
        local = agg_price(last_day, cabai, chosen)
        med = median38.get((last_day, cabai))
        if local is not None and med:
            diff = (local / med - 1) * 100
            arah = "lebih tinggi" if diff > 0 else (
                "lebih rendah" if diff < 0 else "sama dengan")
            ans.append(
                f"Pada {last_day}, harga {cabai} di {chosen} adalah "
                f"{fmt_num(local)}, {arah} daripada median 38 "
                f"kabupaten/kota sebesar {fmt_num(med)}; selisihnya "
                f"{fmt_pct(diff)}.")
        else:
            ans.append(f"Tidak dapat dihitung untuk {chosen} pada "
                       f"{last_day}; periksa ketersediaan datanya.")
    else:
        ans.append("Komoditas cabai rawit tidak ditemukan di dataset.")

    ans += ["", "## 3. Tren: telur ayam ras naik tiga minggu berturut-turut",
            ""]
    if telur:
        blocks = [(last_day - timedelta(days=20), last_day - timedelta(days=14)),
                  (last_day - timedelta(days=13), last_day - timedelta(days=7)),
                  (last_day - timedelta(days=6), last_day)]
        rising = []
        for kabkota in kabkotas:
            weekly = []
            for start, end in blocks:
                daily = [agg_price(start + timedelta(days=i), telur, kabkota)
                         for i in range((end - start).days + 1)]
                daily = [d for d in daily if d is not None]
                weekly.append(statistics.median(daily) if daily else None)
            if all(w is not None for w in weekly) and \
                    weekly[0] < weekly[1] < weekly[2]:
                rising.append((kabkota, weekly))
        ans.append(
            "Definisi: median mingguan dari harga harian kabupaten/kota "
            f"pada tiga blok tujuh hari yang berakhir {last_day}.")
        ans.append("")
        if rising:
            ans.append(f"Ada {len(rising)} kabupaten/kota yang naik tiga "
                       "minggu berturut-turut:")
            for kabkota, weekly in rising:
                ans.append(f"- {kabkota}: " + " -> ".join(
                    fmt_num(w) for w in weekly))
        else:
            ans.append("Tidak ada kabupaten/kota yang naik tiga minggu "
                       "berturut-turut menurut definisi ini.")
    else:
        ans.append("Komoditas telur ayam ras tidak ditemukan di dataset.")

    ans += ["", "## 4. Hubungan: beras medium dan minyak goreng curah "
            "di atas median", ""]
    if beras and minyak:
        med_beras = median38.get((last_day, beras))
        med_minyak = median38.get((last_day, minyak))
        groups_count = Counter()
        for kabkota in kabkotas:
            b = agg_price(last_day, beras, kabkota)
            m = agg_price(last_day, minyak, kabkota)
            if b is None or m is None or not med_beras or not med_minyak:
                groups_count["data tidak lengkap"] += 1
            else:
                groups_count[(
                    "beras di atas median" if b > med_beras else
                    "beras tidak di atas median",
                    "minyak di atas median" if m > med_minyak else
                    "minyak tidak di atas median")] += 1
        ans.append(f"Pada {last_day}, median 38 kabupaten/kota untuk "
                   f"{beras} adalah {fmt_num(med_beras)} dan untuk "
                   f"{minyak} adalah {fmt_num(med_minyak)}.")
        ans.append("")
        for label in [("beras di atas median", "minyak di atas median"),
                      ("beras di atas median", "minyak tidak di atas median"),
                      ("beras tidak di atas median", "minyak di atas median"),
                      ("beras tidak di atas median",
                       "minyak tidak di atas median")]:
            ans.append(f"- {label[0]}, {label[1]}: "
                       f"{groups_count.get(label, 0)} kabupaten/kota")
        if groups_count.get("data tidak lengkap"):
            ans.append(f"- data tidak lengkap: "
                       f"{groups_count['data tidak lengkap']} kabupaten/kota")
    else:
        ans.append("Komoditas beras medium atau minyak goreng curah tidak "
                   "ditemukan di dataset.")

    ans += ["", "## 5. Rincian: cabai rawit merah melewati 120% median "
            "provinsi, 30 hari terakhir", ""]
    if cabai:
        hits = []
        for back in range(29, -1, -1):
            day = last_day - timedelta(days=back)
            local = agg_price(day, cabai, chosen)
            med = median38.get((day, cabai))
            if local is not None and med and local > 1.2 * med:
                hits.append((day, local, local / med * 100))
        if hits:
            ans.append(f"Di {chosen}, tanggal yang melewati 120% median 38 "
                       "kabupaten/kota pada hari yang sama:")
            for day, local, index in hits:
                index_text = f"{index:.1f}".replace(".", ",")
                ans.append(f"- {day}: harga {fmt_num(local)}, "
                           f"indeks {index_text}")
        else:
            ans.append(f"Di {chosen}, tidak ada tanggal dalam 30 hari "
                       f"terakhir sampai {last_day} yang melewati 120% "
                       "median 38 kabupaten/kota pada hari yang sama.")
    else:
        ans.append("Komoditas cabai rawit tidak ditemukan di dataset.")

    ans_path = out_dir / "jawaban_lima_pertanyaan_draf.md"
    ans_path.write_text("\n".join(ans) + "\n", encoding="utf-8")

    zip_path = out_dir / "hasil_olahan_siskaperbapo.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in (agg_path, qa_path, ans_path):
            zf.write(path, arcname=path.name)

    print(f"Baris mentah: {len(rows)}; agregat kabupaten/kota: {len(agg)}")
    print(f"Rentang: {first_day} s.d. {last_day}; komoditas: "
          f"{len(commodities)}; kabupaten/kota: {len(kabkotas)}; "
          f"pasar: {len(markets)}")
    print(f"Harga pasar kosong: {missing_market} "
          f"({missing_market / max(len(market_rows), 1):.1%}); "
          f"outlier kandidat: {len(outliers)}")
    print(f"Keluaran: {agg_path}, {qa_path}, {ans_path}, {zip_path}")
    print("Kirim hasil_olahan_siskaperbapo.zip untuk diperiksa; berkas "
          "mentah besar tidak perlu diunggah dulu.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
