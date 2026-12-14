# Changelog

Format mengikuti [Keep a Changelog](https://keepachangelog.com/id-ID/1.1.0/) dan penomoran versi semantik.

## [2.0.0] - 2026-12-13

### Diperbaiki (kesalahan pada versi awal)

- **Contoh frontmatter (bagian 2.2)** menaruh komentar `#` di dalam block scalar `>-`. Di YAML, `#` di dalam block scalar bukan komentar: ia ikut menjadi teks deskripsi (diverifikasi dengan PyYAML). Contoh dibersihkan, aturannya ditulis di panduan, dan linter mendeteksinya (`S011`).
- **Tabel di bagian 3** memuat pipa (`| wc -l`) di dalam code span. Di renderer GFM seperti GitHub, pipa yang tidak di-escape dapat memecah sel tabel. Diganti kalimat tanpa pipa; tes dokumen kini memeriksa jumlah kolom setiap tabel.
- **Bagian 9** merujuk "template di bawah", padahal template ada di bagian 6 (di atasnya). Sekarang merujuk "template di bagian 6".
- **Anti-pattern** memuat dua butir duplikat ("skill baru untuk tugas satu-kali" dan "untuk tugas sekali-pakai"). Digabung.
- **Istilah tidak konsisten** ("memori jangka pendek", "memori umum", "memori global", "memory") diseragamkan menjadi *skill*, *memory global*, dan *riwayat sesi*; glosarium ditambahkan.
- **Prinsip 2**: pola `'^bash /path/skrip.sh' | wc -l` hanya berupa fragmen. Kini perintah lengkap, disertai catatan bahwa pola anchored harus sama persis dengan cara proses diluncurkan (hasil uji: `./skrip.sh` tampil sebagai `bash ./skrip.sh`).
- **`commands.md`**: frasa "satu-satunya op tunggal" untuk `delete` diperjelas menjadi "dijalankan sendirian, tidak digabung dengan operasi lain dalam batch". Ini penafsiran dari kalimat aslinya; mohon cocokkan dengan perilaku tool Anda.

### Ditambahkan

- `SKILL.md`: versi ringkas siap-pasang untuk agent (lolos linter).
- **Gerbang Pelajaran** (lima pertanyaan), tabel pemicu review, dan aturan "perbarui sebelum menambah".
- **Keamanan loop self-improvement**: model ancaman, prompt injection yang menetap, secret, eskalasi izin, dan langkah bila skill tercemar.
- **Mengukur hasil review**: metrik dan sinyal bahaya.
- `references/`: `lesson-writing.md`, `principles.md` (P1 sampai P10 dengan snippet yang diuji), `templates.md`, `periodic-review.md`, `security.md`, `glossary-faq.md`. `commands.md` diperluas dengan contoh call lengkap, troubleshooting patch, dan pemetaan ke agent tanpa tool `skill_*`.
- `scripts/lint_skill.py` (23 aturan) dan `scripts/audit_skills.py` (ukuran, umur, tumpang tindih, ringkasan lint).
- `examples/`: contoh kerja satu siklus penuh dan dua skill contoh.
- `tests/` (skrip dan integritas dokumen) serta workflow CI GitHub Actions.

### Diubah

- Diagram siklus (bagian 2) menyertakan Gerbang Pelajaran.
- Anti-pattern (bagian 8) menjadi tabel dengan kolom "kenapa buruk" dan "gantinya", dan bertambah lima butir.
- Bagian 7 mendapat pertanyaan penentu dan tabel kasus perbatasan.
- Template skill (bagian 6) memakai `description: >-` (aman bila deskripsi memuat `: `); bagian Verifikasi dan Recovery disarankan sebagai tambahan.
- Sepuluh prinsip (bagian 5) tetap sama urutan dan maknanya.

## [1.0.0]

- Versi awal: `README.md` dan `references/commands.md`.
