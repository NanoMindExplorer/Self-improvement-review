# Template

Salin, isi bagian bertanda `<...>`, lalu hapus petunjuknya. Template skill sebaiknya divalidasi dengan `python scripts/lint_skill.py` sebelum disimpan.

## Template Skill Baru

```markdown
---
name: nama-skill
description: >-
  Use when <pemicu>. <perilaku satu baris>.
---

# Nama Skill

## Prasyarat
- (file, env, kredensial; tanpa secret: tulis NAMA variabel env, bukan nilainya)

## SOP
1. Langkah terbukti, satu baris per langkah.

## Verifikasi
- Bukti nyata keberhasilan (status, hash, path), bukan klaim.

## Pitfalls
- Satu aturan per baris: gejala → akar masalah → fix.

## Recovery
- Gejala macet → diagnosis → pemulihan → cara verifikasi.

## References
- references/<topik>.md
```

Bagian wajib hanyalah frontmatter dan SOP. `Pitfalls` dan `Verifikasi` sangat disarankan; `Prasyarat`, `Recovery`, dan `References` dipakai bila relevan.

Daftar periksa deskripsi:

- Diawali `Use when`, diikuti pemicu yang konkret.
- Pemicu sudah jelas dalam 57 karakter pertama (daftar skill sering hanya menampilkan awal deskripsi).
- Tidak ada `<...>` yang tertinggal.
- Tidak ada komentar `#` di dalam block scalar `>-`: ia bukan komentar, ia ikut menjadi teks deskripsi.
- Bila teks mengandung `: ` (titik dua + spasi), pakai block scalar `>-` atau kutip seluruh nilai; pada nilai polos YAML menolaknya.
- `name`: huruf kecil, angka, dan tanda hubung; sama dengan nama direktori skill.

## Template Skill Payung (Umbrella)

Dipakai saat beberapa skill tumpang tindih dan dikonsolidasikan.

```markdown
---
name: nama-domain
description: >-
  Use when <domain umum>, mencakup <sub-tugas A> dan <sub-tugas B>. Rute ke prosedur yang tepat.
---

# Nama Domain (skill payung)

## Rute
| Jika tugasnya | Baca |
|---|---|
| <sub-tugas A> | references/sub-a.md |
| <sub-tugas B> | references/sub-b.md |

## Aturan bersama
- Aturan yang berlaku di semua sub-tugas.

## Pitfalls
- Jebakan lintas sub-tugas.
```

Langkah konsolidasi:

1. Pilih skill yang paling luas atau paling baik sebagai payung.
2. Pindahkan isi unik skill lain ke `references/` payung (`write_file`) dalam satu batch.
3. Perbarui deskripsi payung agar memuat semua pemicu dari skill yang digabung.
4. Verifikasi dengan `skill_view` bahwa semua isi unik sudah ada.
5. Baru setelah itu hapus skill duplikat (`delete`, operasi tunggal).
6. Periksa `skills_list()`: pemicu lama harus tetap mengarah ke payung.

## Template Pelajaran

| Bentuk | Pola | Contoh |
|---|---|---|
| Aturan + alasan | `Lakukan X; alasan Y.` | `Gunakan git push --force-with-lease, bukan --force; push ditolak bila remote berubah.` |
| Gejala → akar → fix | `Gejala → akar masalah → fix.` | `Halaman masih lama setelah deploy → cache CDN → bandingkan hash origin, lalu purge cache.` |
| Bukti persis | `Perintah atau nilai dalam backtick` | `Verifikasi dengan curl -sI --max-time 15 URL; harus berstatus 200.` |

Sebelum menulis, lolos dulu [Gerbang Pelajaran](lesson-writing.md#gerbang-pelajaran).

## Template Resep Recovery

```markdown
## Recovery

### <Nama kegagalan>
- **Gejala**: apa yang terlihat (pesan error, perilaku).
- **Diagnosis**: pemeriksaan untuk memastikan penyebab, beserta hasil yang diharapkan.
- **Pemulihan**: langkah persis, berurutan.
- **Verifikasi**: bukti bahwa state kembali normal.
- **Pencegahan** (opsional): perubahan di SOP atau Pitfalls agar tidak terulang.
```

Contoh terisi:

```markdown
### Kunci basi pada skrip singleton
- **Gejala**: skrip menolak jalan dengan pesan "sudah berjalan", padahal tidak ada prosesnya.
- **Diagnosis**: `pgrep -f '^bash /path/skrip.sh' | wc -l` memberi 0, tetapi `/tmp/skrip.lock` masih ada.
- **Pemulihan**: `rmdir /tmp/skrip.lock`.
- **Verifikasi**: jalankan skrip; log menunjukkan "mulai".
- **Pencegahan**: pakai `flock` (kunci lepas otomatis saat proses mati).
```

## Template Laporan Blocker

Dipakai saat tugas tidak bisa diselesaikan ([P6](principles.md#p6-jangan-mengarang-hasil)). Jujur lebih berharga daripada output yang tampak masuk akal.

```text
Status            : TERBLOKIR (belum selesai)
Tujuan            : <apa yang ingin dicapai>
Yang sudah dicoba : 1) <pendekatan A> → <hasil asli>
                    2) <pendekatan B> → <hasil asli>
Error asli        : <salin pesan persis atau kode status>
Bukti             : <path log, hash, output>
Yang dibutuhkan   : <izin, informasi, keputusan user, atau waktu tunggu>
Usulan berikutnya : <opsi yang bisa dipilih>
```

## Template Laporan Review Periodik

```markdown
# Review Skill: <tanggal>

## Cakupan
- Direktori atau skill yang ditinjau: <...>
- Periode: <...>

## Temuan
| # | Cek | Skill | Temuan | Tindakan | Status |
|---|---|---|---|---|---|
| 1 | Frekuensi pakai | <nama> | <...> | <...> | selesai / tertunda |

## Perubahan yang dilakukan
- <skill>: <ringkasan patch>; verifikasi: <hasil skill_view atau lint>

## Metrik
| Metrik | Nilai | Sebelumnya |
|---|---|---|
| Kesalahan berulang | <n> | <n> |

## Tindak lanjut
- <hal yang belum selesai dan penanggung jawabnya>
```

Metrik dan cara membacanya ada di [periodic-review.md](periodic-review.md#metrik-dan-sinyal).
