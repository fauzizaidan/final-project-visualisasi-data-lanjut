# Harga Bahan Pokok Jawa Timur

Aplikasi visualisasi interaktif Final Project Visualisasi Data Lanjut
(CAK7AGB4), Magister Informatika, Telkom University.

Pengguna sasaran: analis pemantauan harga di Dinas Perindustrian dan
Perdagangan Jawa Timur yang menentukan kabupaten/kota prioritas operasi
pasar dan sidak harga.

Sumber data: Siskaperbapo Jawa Timur,
https://siskaperbapo.jatimprov.go.id/harga-komoditas
Data diambil 17 Desember 2026 untuk 1 Januari 2025 sampai
17 Desember 2026: 10 komoditas pangan utama, 121 pasar,
38 kabupaten/kota. Harga kabupaten/kota adalah median harga pasar
pelapor di wilayah itu, hitungan sendiri dari data pasar.
Kenaikan 30 hari memakai harga provinsi resmi dari situs.
Aplikasi memakai snapshot ini; perbarui dengan skrip di bawah.

## Menjalankan

    pip install -r requirements.txt
    streamlit run app.py

Aplikasi membaca `data/harian.parquet` dan `data/provinsi.parquet`
lewat path relatif, jadi tidak membutuhkan koneksi ke Google Drive.

## Menyiapkan data

Letakkan `siskaperbapo_kabkota_harian.csv` atau
`hasil_olahan_siskaperbapo.zip` di folder proyek, lalu jalankan:

    python prep.py                    # lokal dulu, lalu Drive
    python prep.py --source relative  # paksa berkas lokal
    python prep.py --source drive     # paksa unduh dari Drive

Skrip pengambilan dan pengolahan data mentah: `GetSiskaperbapo.py` dan
`OlahSiskaperbapo.py`.

## Lima pertanyaan yang dijawab aplikasi

1. Ikhtisar: Pada tanggal terakhir dataset, komoditas pangan utama apa yang kenaikan harga provinsi resminya terbesar dibanding 30 hari sebelumnya, dan berapa persen kenaikannya?
2. Perbandingan: Pada tanggal terakhir dataset, apakah harga cabai rawit merah di kabupaten/kota yang dipilih lebih tinggi daripada median 38 kabupaten/kota, dan berapa persen selisihnya?
3. Tren: Kabupaten/kota mana saja yang median mingguan harga telur ayam rasnya naik tiga minggu berturut-turut pada tiga minggu terakhir dataset?
4. Hubungan: Pada tanggal terakhir dataset, apakah kabupaten/kota dengan harga beras medium di atas median provinsi cenderung juga memiliki harga minyak goreng curah di atas median provinsi? Tampilkan jumlah kabupaten/kota pada tiap kelompok.
5. Rincian: Pada tanggal apa saja dalam 30 hari terakhir dataset harga cabai rawit merah di kabupaten/kota yang dipilih melewati 120% median 38 kabupaten/kota pada hari yang sama, beserta harga dan indeksnya?

## Cara membaca aplikasi

Satu state bersama (daerah dan komoditas) menggerakkan semua panel. Klik
batang peringkat, nama daerah pada daftar telur P3, atau titik scatter mengganti state;
panel tempat seleksi dibuat tidak menyaring dirinya sendiri. Strip kondisi
aktif selalu terlihat, keadaan awal Cabe Rawit Merah untuk Semua
kabupaten/kota, komoditas selalu satu pilihan tanpa filter Semua, filter pada
expander "Pilihan daerah dan komoditas" di bagian atas dashboard (tertutup
secara bawaan, labelnya tetap sehingga expander tidak menutup sendiri sesudah
pilihan diganti; pilihan aktif terbaca di strip filter) atau klik panel memfokuskan pilihan, dan reset kembali ke Cabe
Rawit Merah dan Semua kabupaten/kota, dan state terbaca dari URL. Tiap
panel berlabel P1 sampai P5 dengan pertanyaan ringkas dan jawaban yang
terlihat langsung. Ukuran bawaan adalah indeks
terhadap median daerah yang melapor (median = 100) dan persen perubahan;
nilai rupiah tampil di judul dan tooltip. P3 memakai empat blok tujuh hari
sehingga membuktikan tiga kenaikan median mingguan berturut-turut. Tabel dan
CSV P5 memuat seluruh kejadian di atas ambang, tanpa pemotongan jumlah baris.
Warna batang peringkat P2 mengikuti indeks: biru di bawah median 100, hijau di
sekitar median, kuning-oranye di atas median, oranye kemerahan mendekati dan
melewati ambang 120%; batang terpilih P2 mempertahankan warnanya dan ditandai
outline gelap tebal, sedangkan batang komoditas terpilih P1 berwarna biru. Panel tersusun P1 dan P3, lalu P2, P4, dan P5. Expander
"Lihat median empat blok" pada P3 menampilkan median tiap blok dalam Rp ribu
per kg dan persen kenaikan blok pertama ke blok terakhir tiap daerah, dengan
nama daerah tetap terlihat saat tabel digeser.

## Verifikasi

`tests/verifikasi.py` memeriksa kelima jawaban terdaftar terhadap data parquet dan mengukur waktu muat pertama serta kedua. Jalankan dengan `python tests/verifikasi.py` dari folder proyek.

## Uji manual

Buka aplikasi, periksa expander "Pilihan daerah dan komoditas" tertutup dan jawaban serta tile terlihat dulu, lalu buka Pilihan dan ganti kabupaten/kota dan komoditas berturut-turut tanpa expander menutup sendiri, lalu Reset dari dalam Pilihan. Klik satu batang komoditas dan periksa batang terpilih berwarna biru, batang Kabupaten Pamekasan pada peringkat P2 (warnanya tetap oranye dengan outline gelap), nama daerah pada daftar telur P3, dan satu titik scatter. Periksa strip kondisi aktif berubah mengikuti tiap klik. Klik nama daerah pada daftar telur, ganti kabupaten/kota lewat Pilihan, lalu klik nama yang sama lagi dan periksa kabupaten/kota itu terpilih kembali. Buka expander "Lihat median empat blok" dan periksa median empat blok tiap daerah. Di HP lebar 390px periksa Pilihan tertutup tidak menutupi apa pun, Pilihan terbuka menggeser panel ke bawah tanpa overlay, tidak ada gulir menyamping, dan jawaban P1-P5 mudah ditemukan. Periksa pesan kosong pada Cabe Merah Keriting di Kabupaten Bangkalan dan Minyak Goreng Curah di Kota Batu. Unduh PNG tiap grafik dari toolbar Plotly dan periksa anotasi sumber, tanggal data, dan kondisi aktif terbaca di dalam gambar. Tekan Reset dan periksa keadaan awal Cabe Rawit Merah dan Semua kabupaten/kota kembali.

## Memperbarui data

Jalankan `GetSiskaperbapo.py` dan `OlahSiskaperbapo.py` untuk data baru,
letakkan hasilnya di folder proyek, lalu jalankan
`python prep.py --source relative`. Angka di `tests/verifikasi.py`
berlaku untuk snapshot 17 Desember 2026 dan perlu disesuaikan setelah data
diperbarui.

## Sumber dan penggunaan data

Data bersumber dari Siskaperbapo Jawa Timur dan dipakai untuk keperluan
akademik dengan menyebut sumbernya. Ketentuan penggunaan data mengikuti
situs sumber.

## Struktur modul

`app.py` hanya tata letak dan pengawatan. Perhitungan ada di `src/data.py`, state di
`src/state.py`, figur di `src/charts.py`, gaya di `src/style.py`, format angka di
`src/format.py`, dan teks bersama di `src/konten.py`. Satu notebook `notebooks/FinalProject_VisualisasiDataLanjut_Siskaperbapo_Final.ipynb` menjalankan semuanya: tujuan dan lima pertanyaan, persiapan dan kualitas data, ikhtisar semua data, jawaban P1-P5, contoh statis Semua daerah lalu daerah tertentu, pembangunan dashboard, pengujian, dan pengemasan zip. Notebook tidak interaktif. Pasang
`requirements-dev.txt` untuk notebook dan ekspor PNG.
