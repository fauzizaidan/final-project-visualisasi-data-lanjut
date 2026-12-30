"""Teks bersama notebook dan dashboard."""
PENGGUNA = ("Analis pemantauan harga di Dinas Perindustrian dan Perdagangan Jawa Timur "
            "yang membuka aplikasi setiap Senin pagi dan menjelang hari besar untuk "
            "menentukan kabupaten/kota prioritas operasi pasar dan sidak harga.")
PERTANYAAN = [
 "Pada tanggal terakhir dataset, komoditas pangan utama apa yang kenaikan harga provinsi resminya terbesar dibanding 30 hari sebelumnya, dan berapa persen kenaikannya?",
 "Pada tanggal terakhir dataset, apakah harga cabai rawit merah di kabupaten/kota yang dipilih lebih tinggi daripada median 38 kabupaten/kota, dan berapa persen selisihnya?",
 "Kabupaten/kota mana saja yang median mingguan harga telur ayam rasnya naik tiga minggu berturut-turut pada tiga minggu terakhir dataset?",
 "Pada tanggal terakhir dataset, apakah kabupaten/kota dengan harga beras medium di atas median provinsi cenderung juga memiliki harga minyak goreng curah di atas median provinsi? Tampilkan jumlah kabupaten/kota pada tiap kelompok.",
 "Pada tanggal apa saja dalam 30 hari terakhir dataset harga cabai rawit merah di kabupaten/kota yang dipilih melewati 120% median 38 kabupaten/kota pada hari yang sama, beserta harga dan indeksnya?",
]
JENIS = ["Ikhtisar", "Perbandingan", "Tren", "Hubungan", "Rincian"]
BERAS, MINYAK, TELUR = "Beras Medium", "Minyak Goreng Curah", "Telur Ayam Ras"
METODE = ("Sumber: Siskaperbapo Jawa Timur, "
 "https://siskaperbapo.jatimprov.go.id/harga-komoditas, diambil 17 Desember 2026 "
 "untuk 1 Januari 2025 sampai 17 Desember 2026. Harga kabupaten/kota adalah median "
 "harga pasar pelapor di wilayah itu, hitungan sendiri, bukan angka resmi per "
 "kabupaten/kota dari situs. Kenaikan 30 hari memakai harga provinsi resmi. "
 "Indeks adalah harga kabupaten/kota dibagi median kabupaten/kota yang melapor pada "
 "hari yang sama, dikalikan 100. Cabe Merah Keriting tidak tercatat di 8 "
 "kabupaten/kota dan Minyak Goreng Curah tidak tercatat di Kota Batu.")
DEFINISI = ("Median provinsi berarti median harga kabupaten/kota yang melapor pada hari "
 "yang sama. Empat blok tujuh hari pada P3 berarti tiga kenaikan berturut-turut. "
 "Data hilang berupa baris yang tidak ada, bukan nilai nol.")
