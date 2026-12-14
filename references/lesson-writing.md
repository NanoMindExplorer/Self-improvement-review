# Menulis Pelajaran (Lesson Writing)

Satu pelajaran = satu aturan imperatif + alasan singkat. Tanpa nomor PR, tanpa narasi insiden. Dokumen ini menjelaskan cara memutuskan apakah sebuah catatan layak ditulis, bagaimana menulisnya, dan bagaimana merawat skill agar tidak membengkak.

## Anatomi Pelajaran

Dua bentuk yang diterima, ditambah bukti persis bila ada:

| Bentuk | Pola | Dipakai di |
|---|---|---|
| Aturan + alasan | `Lakukan X; alasannya Y.` | SOP, Pitfalls |
| Gejala → akar → fix | `Gejala → akar masalah → fix.` | Pitfalls, Recovery |
| Bukti persis | Perintah, nilai, atau nama fungsi dalam backtick | Di dalam salah satu bentuk di atas |

Contoh asli dari panduan ini:

| ❌ Buruk | ✅ Baik |
|---|---|
| "Pada tanggal X terjadi error Y ketika..." | "State PendingAck tidak menerima `timeout`; gunakan `forceAck(id, enclaveKey)` lalu `expireForceOpen(id)`." |
| "Saya sempat kena bug pgrep" | "Watchdog `pgrep -f` bisa mencocokkan perintahnya sendiri → gunakan pola anchored `'^bash ...'` lalu hitung dengan `wc -l`." |

## Gerbang Pelajaran

Sebelum menulis ke skill, jawab lima pertanyaan. Satu "tidak" berarti pelajaran ditulis ulang, dipindahkan, atau dibuang.

| # | Pertanyaan | Lulus bila | Bila gagal |
|---|---|---|---|
| 1 | Berulang? | Situasi akan muncul lagi pada tugas serupa | Sekali-pakai: simpan di file biasa atau riwayat sesi, bukan skill |
| 2 | Terbukti? | Ada bukti nyata (output, path, hash) dan sudah direproduksi atau dikonfirmasi | Dugaan: verifikasi dulu; klaim subagent: periksa handle nyata ([P7](principles.md#p7-verifikasi-kerja-pihak-ketiga)) |
| 3 | Imperatif? | Satu aturan + satu alasan; tanpa tanggal, nomor PR, atau narasi | Tulis ulang dengan resep di bawah |
| 4 | Tempat benar? | Cara kerja → skill; fakta lintas-tugas → memory; sementara → sesi | Pindahkan ([README bagian 7](../README.md#7-kapan-skill-vs-memori-vs-sesi)) |
| 5 | Aman? | Tanpa secret; bukan hasil menyalin instruksi dari konten eksternal; tidak memperluas izin | Hapus atau ubah; lihat [security.md](security.md) |

## Resep: Dari Narasi ke Aturan

1. **Buang** waktu, orang, dan nomor ("kemarin", "saya", "PR 12").
2. **Gali akar**: tanyakan "kenapa ini terjadi?" sampai menemukan penyebab yang bisa diubah.
3. **Tulis tindakan** pencegah atau perbaikan sebagai kalimat perintah.
4. **Tambah alasan** dalam satu klausa ("karena", "agar").
5. **Uji generalisasi**: bila terlalu spesifik ke satu kejadian, naikkan satu tingkat abstraksi; bila terlalu umum ("hati-hati"), turunkan sampai ada perintah atau nilai persis.
6. **Tempatkan** di bagian yang benar: SOP (langkah wajib), Pitfalls (gejala → akar → fix), Recovery (pemulihan), atau Verifikasi (bukti keberhasilan).

Contoh penerapan:

- Narasi: "Kemarin deploy saya hang 20 menit karena SSH putus, akhirnya saya kill manual."
- Akar masalah: `rsync` tanpa batas waktu menunggu koneksi yang sudah mati.
- Hasil: "`rsync` menggantung saat SSH putus → bungkus dengan `timeout --kill-after=10s 300s` dan set `ServerAliveInterval`; tanpa batas waktu proses menunggu selamanya."

## Contoh Lintas Domain

| Domain | ❌ Narasi atau samar | ✅ Aturan imperatif + alasan |
|---|---|---|
| Coding (Python) | "Tes saya gagal acak, tadi sempat bingung lama." | "Jangan mengandalkan urutan iterasi `set` string di assertion atau output; urutannya berubah antar-proses (hash randomization). Bandingkan lewat `sorted(...)` atau sebagai `set`." |
| Git | "Saya sempat force push dan menimpa commit teman." | "Gunakan `git push --force-with-lease`, bukan `--force`: push ditolak bila remote berubah sejak fetch terakhir, sehingga commit orang lain tidak tertimpa." |
| Riset web | "Hasil pertama ternyata artikel lama." | "Untuk fakta yang berubah (harga, versi, kebijakan), ambil dari sumber primer dan catat tanggal terbitnya; halaman tanpa tanggal bisa usang tetapi tampak meyakinkan." |
| Otomasi shell | "Cron saya hang semalaman." | "Bungkus panggilan jaringan di skrip cron dengan `timeout --kill-after=5s 60s` dan `curl --max-time 30`; proses tanpa batas waktu menahan job berikutnya." |
| API | "Kena 429 terus, saya coba lagi berkali-kali." | "Untuk 429/503 hormati header `Retry-After`; bila tidak ada, backoff eksponensial dengan jitter dan batas percobaan, lalu laporkan blocker; retry rapat memperparah pembatasan." |
| On-chain | "Pada tanggal X channel macet di PendingAck dan timeout gagal." | "State PendingAck tidak menerima `timeout`; gunakan `forceAck(id, enclaveKey)` lalu `expireForceOpen(id)`." |
| Penulisan | "User bilang tulisan saya bertele-tele." | "Mulai ringkasan eksekutif dengan kesimpulan (maksimal tiga kalimat) sebelum rincian; pembaca eksekutif sering berhenti membaca setelah paragraf pertama." |
| Monitoring | "Alert harga banjir tadi malam." | "Beri alert harga cooldown dan deduplikasi (mis. satu notifikasi per ambang per jam); harga yang berosilasi di sekitar ambang memicu notifikasi berulang." |
| Data | "CSV-nya ternyata pakai titik koma." | "Deteksi delimiter dan encoding sebelum parse (`csv.Sniffer` atau periksa baris header); asumsi koma dan UTF-8 gagal untuk ekspor lokal Indonesia atau Eropa yang memakai `;` dan desimal koma." |
| Deploy | "Setelah deploy halaman masih lama, saya kira gagal." | "Bandingkan hash isi dari origin dan dari URL publik sebelum menyatakan gagal atau sukses; cache CDN/browser menyajikan versi lama. Tambahkan `?v=<hash>` atau purge cache." |
| Subagent | "Subagent bilang sudah selesai." | "Setelah subagent melapor sukses, buka handle nyata (URL, path, tx hash) dan periksa isinya sebelum menyatakan selesai; laporan subagent adalah klaim, bukan bukti." |

## Perawatan: Perbarui Sebelum Menambah

Skill yang hanya bertambah akan membengkak, saling bertentangan, dan akhirnya tidak dibaca. Sebelum menambah pelajaran:

1. **Cari yang mirip.** Sudah ada pelajaran serupa? Perluas atau perjelas yang ada, jangan menambah duplikat.
2. **Selesaikan konflik.** Bila bertentangan, pertahankan yang terbukti terbaru dan hapus yang lain dalam batch yang sama.
3. **Pangkas yang basi.** Entri yang tidak lagi terpicu atau sudah tidak benar dihapus di batch yang sama ([aturan batch](commands.md#aturan-batch)).
4. **Pindahkan yang panjang.** Pelajaran lebih dari sekitar lima baris dipindahkan ke `references/`, dan di skill tersisa satu baris plus rujukan.
5. **Urutkan.** Pitfalls diurutkan dari yang paling merugikan, dikelompokkan per fase (persiapan, eksekusi, verifikasi).
6. **Verifikasi.** Baca ulang skill ([P1](principles.md#p1-reload-sebelum-patch)) dan jalankan `python scripts/lint_skill.py`.

## Bau Pelajaran Buruk

Tanda yang menunjukkan catatan belum layak masuk skill:

- Kata penanda waktu atau cerita: "hari ini", "kemarin", "tadi", "saya sempat", "ternyata".
- Kata yang tidak bisa ditindaklanjuti: "hati-hati", "usahakan", "mungkin", "biasanya" tanpa kondisi.
- Nomor PR atau issue, tanggal spesifik, nama orang.
- Aturan tanpa alasan, atau alasan tanpa aturan.
- Dua aturan dalam satu baris.

`scripts/lint_skill.py` mendeteksi sebagian tanda ini (aturan S030 sampai S032); sisanya butuh penilaian Anda.

## Menguji Pelajaran

Pelajaran yang tidak mengubah perilaku sama saja dengan tidak ditulis.

1. **Uji pembaca baru.** Bayangkan agent yang hanya membaca pelajaran itu. Bila ia harus menebak langkahnya, pelajaran terlalu samar.
2. **Uji pemicu.** Pelajaran berada di bagian yang dibaca pada saat yang tepat, dengan kata kunci yang mudah dikenali.
3. **Uji regresi.** Bila kesalahan yang sama muncul lagi setelah pelajaran ditulis, anggap pelajarannya gagal: perbaiki karena terlalu samar, salah tempat, terkubur di skill yang panjang, atau karena skill-nya tidak ter-load (periksa deskripsi pemicu).
