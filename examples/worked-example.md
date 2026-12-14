# Contoh Kerja: Satu Siklus Penuh

Skenario: agent men-deploy situs statis memakai skill `deploy-static-site`. Hasil akhir skill ada di [skills/deploy-static-site/SKILL.md](skills/deploy-static-site/SKILL.md). Semua nama host di contoh ini fiktif.

## 1. Sebelum tugas: muat skill

```python
skills_list()                      # ada: deploy-static-site, web-research
skill_view("deploy-static-site")   # versi awal, lihat di bawah
```

Isi skill sebelum review:

```markdown
---
name: deploy-static-site
description: >-
  Use when men-deploy situs statis ke server lewat rsync. Build, sinkronkan, lalu verifikasi URL publik.
---

# Deploy Situs Statis

## SOP
1. Build: `npm run build`.
2. Sinkronkan: `rsync -avz --delete dist/ "$DEPLOY_HOST:$DEPLOY_PATH/"`.
3. Cek hasil dengan curl.
```

## 2. Saat tugas: catat deviasi beserta bukti

| # | Catatan mentah | Bukti |
|---|---|---|
| 1 | `rsync` diam 20 menit setelah koneksi SSH putus; saya kill manual | Tidak ada output; proses `rsync` masih terlihat di `ps` |
| 2 | Setelah rsync, URL publik masih menampilkan halaman lama; sempat mengira deploy gagal | Hash `index.html` di origin berbeda dengan di URL publik; sama setelah purge cache |
| 3 | Dry-run akan menghapus folder `uploads/` di server | Baris `deleting uploads/...` pada keluaran `rsync -n` |
| 4 | Server staging ada di `staging.contoh.invalid` | Konfigurasi lingkungan |
| 5 | "Hari ini berhasil deploy jam 10 lewat PR #88" | Log sesi |

## 3. Sesudah tugas: Gerbang Pelajaran

| # | Berulang? | Terbukti? | Imperatif? | Tempat benar? | Aman? | Keputusan |
|---|---|---|---|---|---|---|
| 1 | ya | ya | belum (narasi) | skill, Pitfalls | ya | **Tulis** setelah ditulis ulang |
| 2 | ya | ya | belum | skill, Pitfalls + Verifikasi | ya | **Tulis** setelah ditulis ulang |
| 3 | ya | ya | ya | skill, SOP + Pitfalls | ya | **Tulis** |
| 4 | berlaku lintas-tugas | ya | ya | **memory global** | ya | Simpan di memory, bukan skill |
| 5 | tidak | n/a | tidak (log) | riwayat sesi | n/a | **Buang** dari skill |

Menulis ulang catatan 1 dengan [resep](../references/lesson-writing.md#resep-dari-narasi-ke-aturan):

- ❌ "Kemarin rsync hang 20 menit karena SSH putus, saya kill manual."
- ✅ "`rsync` menggantung saat SSH putus → bungkus dengan `timeout --kill-after=10s 300s` dan set `ServerAliveInterval`; tanpa batas waktu proses menunggu selamanya."

Catatan 2 dan 3 ditulis ulang dengan cara yang sama (lihat hasil akhir di skill contoh).

## 4. Tulis: satu batch, dua patch

Reload dulu ([P1](../references/principles.md#p1-reload-sebelum-patch)), lalu salin `old_string` persis dari hasilnya. Dua operasi menyasar bagian asli yang berbeda sehingga tidak saling bergantung:

```python
skill_view("deploy-static-site")   # reload

skill_manage(operations=[
    {"action": "patch", "name": "deploy-static-site",
     "old_string": "2. Sinkronkan: `rsync -avz --delete dist/ \"$DEPLOY_HOST:$DEPLOY_PATH/\"`.\n",
     "new_string": "2. Dry-run: `rsync -avzn --delete dist/ \"$DEPLOY_HOST:$DEPLOY_PATH/\"`; baca daftar yang akan dihapus.\n"
                   "3. Sinkronkan: `timeout --kill-after=10s 300s rsync -avz --delete ...`.\n"},
    {"action": "patch", "name": "deploy-static-site",
     "old_string": "3. Cek hasil dengan curl.\n",
     "new_string": "4. Verifikasi: `curl -sI --max-time 15 \"$SITE_URL\"` harus berstatus 200, lalu bandingkan hash.\n\n"
                   "## Verifikasi\n- ...\n\n## Pitfalls\n- ...\n\n## Recovery\n- ...\n"},
])
```

Di luar skill:

- Fakta lingkungan nomor 4 ditulis ke **memory global**.
- Entri memory lama bernada "rsync hang tadi, pakai timeout" dihapus, karena isinya sekarang ada di skill (kebocoran memori, [cek 4](../README.md#4-checklist-review-periodik)).

## 5. Verifikasi

```python
skill_view("deploy-static-site")
```

Periksa: empat langkah SOP ada, tiga entri Pitfalls ada, frontmatter tidak berubah. Lalu jalankan linter:

```text
$ python scripts/lint_skill.py examples/skills/deploy-static-site/SKILL.md --strict
examples/skills/deploy-static-site/SKILL.md: OK

Ringkasan: 1 file, 0 error, 0 warning (parser YAML: PyYAML)
```

## Bila Gerbang Dilewati

Seandainya catatan 5 ditulis apa adanya ke Pitfalls:

```markdown
- Hari ini saya sempat kena rsync hang, ternyata SSH putus (PR #88, 2026-12-12).
```

Linter menandainya:

```text
[WARN] S030 (baris 13) Baris bergaya jurnal/narasi insiden: ubah jadi aturan imperatif + alasan
[WARN] S031 (baris 13) Nomor PR/issue di dalam skill
[WARN] S032 (baris 13) Tanggal spesifik di dalam skill

Ringkasan: 1 file, 0 error, 3 warning (parser YAML: PyYAML)
```

Linter hanya menangkap bentuknya. Pelajaran yang bentuknya rapi tetapi isinya keliru tetap harus disaring oleh Gerbang Pelajaran.
