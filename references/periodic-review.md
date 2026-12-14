# Review Periodik

Review periodik menjaga kumpulan skill tetap akurat, ringkas, dan benar-benar terpakai. Dokumen ini memperinci checklist di [README bagian 4](../README.md#4-checklist-review-periodik), cara mengotomasikan sebagian darinya, dan cara membaca hasilnya.

## Kapan Menjalankan

- **Mingguan**: review ringan (sekitar 10 menit): jalankan audit otomatis, tinjau tiga temuan teratas.
- **Setelah proyek besar**: review penuh pada skill yang dipakai di proyek itu.
- **Bulanan**: review penuh enam cek di bawah untuk seluruh direktori skill.
- **Sewaktu-waktu**: saat skill yang relevan tidak ter-load, atau skill yang ter-load terasa tidak membantu (pemicu meleset).

## Enam Cek

| # | Cek | Cara memeriksa | Tindakan | Otomasi |
|---|---|---|---|---|
| 1 | **Frekuensi pakai**: skill mana yang dipanggil setiap sesi? Pastikan deskripsi pemicunya akurat (57 karakter pertama) | Bandingkan riwayat pemanggilan `skill_view` dengan tugas yang dikerjakan | Pemicu meleset → perbaiki deskripsi; skill tak pernah terpakai → kandidat gabung atau hapus | Sebagian: audit menampilkan 57 karakter pertama; lint S007 dan S008 |
| 2 | **Akurasi**: langkah yang gagal atau kadaluarsa | Jalankan SOP pada kasus uji kecil atau dry-run; cocokkan Pitfalls dengan error terbaru | `patch` segera, jangan tunggu | Sebagian: lint S050, kolom umur di audit |
| 3 | **Duplikasi**: skill yang tumpang tindih | Baca daftar pemicu; audit menandai pasangan yang mirip | Konsolidasi ke skill payung ([template](templates.md#template-skill-payung-umbrella)) | Audit bagian 3 |
| 4 | **Kebocoran memori**: pelajaran tugas yang nyasar ke memory global | Baca seluruh entri memory; tandai yang berisi langkah, perintah, pitfall, atau state proyek | Pindahkan ke skill lewat Gerbang Pelajaran, lalu hapus dari memory | Tidak ada (manual) |
| 5 | **Ukuran**: skill lebih dari 20 ribu karakter | Lihat kolom karakter di audit | Pisahkan ke `references/` | Lint S020; audit bagian 1 |
| 6 | **Verifikasi**: patch benar-benar mendarat | `skill_view` ulang setelah patch | Ulangi patch dari reload bila belum mendarat | Lint pasca patch |

## Otomasi dengan `scripts/`

Dua skrip, hanya butuh Python 3.8 atau lebih baru (diuji di 3.12; PyYAML opsional):

```bash
python scripts/audit_skills.py DIREKTORI_SKILLS --out audit.md      # laporan Markdown
python scripts/lint_skill.py DIREKTORI_SKILLS --strict              # periksa bentuk setiap skill
```

Opsi `audit_skills.py`: `--stale-days N` (default 90), `--overlap X` (ambang kemiripan 0 sampai 1, default 0.4), `--max-chars N`, `--prefix-len N`, `--today YYYY-MM-DD`, `--json`, `--out FILE`. Kode keluar: 0 selesai, 1 ada skill dengan error lint, 2 salah pakai.

Opsi `lint_skill.py`: `--strict` (warning dianggap gagal), `--json`, `-v` (tampilkan INFO), `--ignore ID[,ID]`, `--prefix-len`, `--max-chars`, `--max-desc`, `--max-name`, `--no-pyyaml`. Kode keluar: 0 lulus, 1 ada error (atau warning bila `--strict`), 2 salah pakai.

Keterbatasan yang perlu diingat:

- Linter memeriksa **bentuk**, bukan kebenaran isi. Lolos lint tidak berarti pelajarannya benar.
- Deteksi narasi, secret, dan pola berisiko bersifat heuristik; ada kemungkinan false positive. Gunakan `--ignore` untuk menolak aturan tertentu secara sadar, bukan untuk membungkam semuanya.
- "Umur" di audit memakai waktu modifikasi file. Setelah `git clone` atau unzip, waktunya mencerminkan waktu checkout; pakai pada direktori skill yang diedit langsung oleh agent.
- Kemiripan antar-skill dihitung dari kata pada nama dan deskripsi, sehingga sinonim tidak terdeteksi. Anggap hasilnya petunjuk, bukan vonis.
- Baris di dalam blok kode, dan baris yang memuat tanda ❌ (contoh buruk yang disengaja), tidak diperiksa untuk aturan narasi, PR, tanggal, TODO, dan pola berisiko.

### Aturan lint

| ID | Tingkat | Yang diperiksa | Cara memperbaiki |
|---|---|---|---|
| `S001` | ERROR | Frontmatter hilang atau tidak ditutup | Tambahkan `---` pembuka dan penutup |
| `S002` | ERROR | Frontmatter bukan YAML yang valid | Perbaiki sintaks; kutip nilai yang berisi `: ` atau pakai `>-` |
| `S003` | ERROR | `name` hilang, kosong, atau bukan teks | Isi `name` |
| `S004` | ERROR | Format `name` salah | Huruf kecil, angka, tanda hubung; maksimum 64 karakter |
| `S005` | WARN | `name` tidak sama dengan nama direktori | Samakan keduanya |
| `S006` | ERROR | `description` hilang, kosong, atau bukan teks | Isi deskripsi pemicu |
| `S007` | WARN | Deskripsi tidak diawali "Use when" | Mulai dengan `Use when` + pemicu |
| `S008` | WARN | Pemicu belum jelas dalam 57 karakter pertama | Pindahkan pemicu ke depan; buang kata pengantar |
| `S009` | ERROR | Placeholder `<...>` belum diisi di deskripsi | Isi atau hapus placeholder |
| `S010` | WARN | Deskripsi melebihi 1024 karakter | Ringkas; detail masuk ke isi skill |
| `S011` | WARN | Tanda `#` di deskripsi | Dalam block scalar `>-` ia bukan komentar; pindahkan atau hapus |
| `S020` | WARN | SKILL.md melebihi 20 ribu karakter | Pisahkan detail ke `references/` |
| `S021` | INFO | Tidak ada bagian prosedur (SOP/langkah) | Tambahkan bagian `## SOP` |
| `S022` | INFO | Tidak ada bagian Pitfalls | Tambahkan `## Pitfalls` untuk menampung pelajaran |
| `S030` | WARN | Baris bergaya jurnal atau narasi insiden | Tulis ulang jadi aturan imperatif + alasan |
| `S031` | WARN | Nomor PR atau issue | Hapus nomornya; simpan aturannya |
| `S032` | WARN | Tanggal spesifik | Hapus tanggal; tulis kondisi yang berlaku |
| `S040` | ERROR | Secret terdeteksi (kunci privat, token, API key) | Hapus, putar ulang (rotate) kredensialnya, tulis NAMA variabel env |
| `S041` | WARN | Kemungkinan secret (pasangan `kunci=nilai` kredensial, atau `0x` + 64 heksadesimal) | Periksa: tx hash aman, private key bocor |
| `S050` | WARN | Rujukan ke file `references/` yang tidak ada | Buat filenya atau hapus rujukannya |
| `S051` | INFO | File di `references/` tidak dirujuk dari SKILL.md | Rujuk dari SKILL.md atau hapus |
| `S060` | WARN | Pola mirip prompt-injection atau perintah berisiko | Tinjau manual; hapus bila bukan niat Anda ([security.md](security.md)) |
| `S070` | WARN | Penanda TODO/FIXME tertinggal | Selesaikan atau hapus |

### Membaca Laporan Audit

1. **Terlalu besar**: skill yang melewati batas karakter; pecah ke `references/`.
2. **Mungkin basi**: tidak berubah lebih dari N hari; verifikasi langkahnya masih benar, lalu patch atau pangkas.
3. **Tumpang tindih**: pasangan skill dengan kemiripan di atas ambang; baca keduanya, lalu putuskan gabung atau pertegas pemicu masing-masing.
4. **Deskripsi pemicu atau isi bermasalah**: skill dengan error lint atau deskripsi yang tidak diawali "Use when"; jalankan lint pada skill itu.

Laporan juga mengingatkan tiga hal yang tetap manual: frekuensi pakai, kebocoran memori, dan verifikasi patch.

## Keputusan Cepat

| Situasi | Keputusan |
|---|---|
| Langkah salah atau kadaluarsa | **Patch** langsung (setelah reload) |
| Dua skill menjawab pemicu yang sama | **Gabung** ke skill payung |
| Satu skill melewati batas ukuran atau melayani dua domain berbeda | **Pisah**: detail ke `references/`, atau dua skill dengan pemicu berbeda |
| Skill tidak terpakai dua siklus review dan pemicunya tidak valid lagi | **Hapus**, setelah memindahkan bagian yang masih berguna |
| Skill dibuat untuk tugas sekali-pakai | Jadikan **file biasa**, lalu hapus skill-nya |

## Metrik dan Sinyal

Angka-angka berikut adalah titik awal; sesuaikan dengan ritme kerja Anda.

| Metrik | Cara menghitung | Sinyal bahaya | Respons |
|---|---|---|---|
| Kesalahan berulang | Error yang sama muncul lagi padahal sudah ada pelajarannya | Lebih dari 0 | Pelajaran gagal: perbaiki lewat [uji pelajaran](lesson-writing.md#menguji-pelajaran) |
| Hit-rate pemuatan | Dari tugas yang punya skill relevan, berapa persen skill dimuat sebelum bekerja | Di bawah 100% | Pemicu meleset: perbaiki 57 karakter pertama deskripsi |
| Dimuat tetapi tidak membantu | Skill yang dimuat namun diabaikan atau menyesatkan | Sering | Isi basi atau terlalu umum: patch atau pangkas |
| Ukuran skill | Karakter SKILL.md | Lebih dari 20 ribu | Pisahkan ke `references/` |
| Churn patch | Patch berulang pada baris yang sama dalam waktu singkat (tiga atau lebih) | Ya | Aturan belum menyentuh akar masalah: tulis ulang |
| Umur sejak verifikasi | Hari sejak SKILL.md terakhir diperiksa | Lebih dari 90 hari | Verifikasi ulang atau pangkas |
| Jumlah skill | Total skill | Naik terus tanpa pernah ada yang dihapus | Konsolidasi |

Catat nilai tiap review di [laporan review](templates.md#template-laporan-review-periodik) agar tren terlihat.
