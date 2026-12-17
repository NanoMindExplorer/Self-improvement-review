# Changelog

Format mengikuti [Keep a Changelog](https://keepachangelog.com/id-ID/1.1.0/) dan penomoran versi semantik.

## [2.2.0] - 2026-12-17

### Digabungkan & Diperbaiki (dari evaluasi pada 46 skill nyata)

- **`lint_skill.py` presisi `S030` & `S041`**: mengadopsi pola narasi berpresisi tinggi agar kalimat yang hanya mengutip suara user atau instruksi tanggal biasa tidak false-positive, serta `DUMMY_VALUE_RE` untuk melewati contoh dokumentasi seperti `mypassword`, `changeme`, `your-api-key`, termasuk pada token `Bearer` dan kredensial URL contoh.
- **`lint_skill.py` cakupan direktori**: `find_skill_files()` kini juga melewati direktori `venv` dan `__pycache__` selain `.git` dan `node_modules`.
- **`audit_skills.py` laporan terkelompok & batas 15 butir**: memisahkan bagian 4 (*Deskripsi pemicu perlu diperbaiki* untuk `S006`–`S011` beserta catatan `--ignore S007`), bagian 5 (*Temuan lint lainnya* dengan ringkasan `S030 x4` dan `rules` di JSON), serta bagian 6 (*Nama skill duplikat*), dengan pemangkasan `MAX_LIST = 15`.
- **`init_skill.py`**: menambahkan flag `--dry-run` untuk pratinjau tanpa menulis ke disk.

## [2.1.0] - 2026-12-14

### Diperbaiki

- **`lint_skill.py` pelacakan blok kode CommonMark**: sebelumnya pagar 3-backtick di dalam pagar 4-backtick menutup blok terlalu cepat; kini mencocokkan karakter dan panjang pagar serta menambahkan `S023` bila blok kode tidak ditutup.
- **`lint_skill.py` parser YAML minimal**: nilai berkutip (`'...'`, `"..."`) dengan komentar `#` di akhir baris atau escape karakter kini diparse selaras dengan PyYAML.
- **`lint_skill.py` rujukan `references/` (`S050`)**: hanya memeriksa baris prosa di luar blok kode dan contoh `❌`, serta menolak path traversal `..` (`S052`).
- **`audit_skills.py` bagian 4 ("Deskripsi pemicu atau isi bermasalah")**: sebelumnya melewatkan skill yang punya `warning > 0` bila `error == 0`; kini seluruh skill ber-warning ikut dilaporkan.
- **`principles.md` (P2, P3, P10)**: kunci lock memakai `${TMPDIR:-/tmp}` agar portabel di Termux/Android, P3 mencatat fallback lingkungan non-procps, dan snippet `with_backoff` (P10) kini mendukung `Retry-After` desimal, tanggal HTTP, serta batas gagal-cepat `max_wait`.

### Ditambahkan

- **`scripts/init_skill.py`**: generator kerangka skill baru (standar maupun payung `--umbrella` dengan `--ref`) yang otomatis tervalidasi lolos `lint_skill.py --strict`.
- **Pemindaian keamanan `references/` di `lint_skill.py`**: aturan secret (`S040`, `S041`) dan pola berisiko (`S060`) kini juga memeriksa semua berkas di `references/`, dengan cakupan token/injeksi tambahan (HuggingFace, GitLab, Stripe, PyPI, npm, `Bearer`, URL kredensial, `base64 -d | sh`, override sistem, pelonggaran konfirmasi).
- **Aturan lint baru**: `S023` (blok kode tak tertutup), `S024` (bagian `Verifikasi`), `S033` (pelajaran samar tanpa perintah/kondisi/alasan), dan `S052` (path traversal `references/`).
- **`audit_skills.py` fitur baru**: deteksi nama skill duplikat (bagian 5 dan `duplicates` JSON), kolom jumlah file `Ref`, flag `--git-age` (waktu commit git terakhir), `--strict`, `--ignore`, dan validasi argumen numerik.
- **`SKILL.md`**: menambahkan bagian `## Verifikasi` sehingga skill induk sendiri lulus `lint_skill.py` tanpa catatan `INFO`.
- **`references/commands.md` & `references/security.md`**: pemetaan direktori skill lintas-agent (`.agents/skills/`, `.claude/skills/`, `.cursor/skills/`, `~/.gemini/antigravity/skills/`), koordinasi patch multi-agent, serta penguatan cakupan ancaman tidak langsung.
- **CI matrix**: `.github/workflows/ci.yml` kini menguji Python `3.10` dan `3.14` baik tanpa maupun dengan `PyYAML`, ditambah `audit_skills.py --strict`.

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
- `scripts/lint_skill.py` (23 aturan awal; diperluas di `v2.1.0`) dan `scripts/audit_skills.py` (ukuran, umur, tumpang tindih, ringkasan lint per skill). Keduanya diuji pada 46 `SKILL.md` nyata buatan pihak lain: tidak ada crash, dan pola narasi (`S030`) serta secret (`S041`) diperketat setelah ditemukan false positive.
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
