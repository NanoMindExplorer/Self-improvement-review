# Referensi: Perintah & Pola Operasional Skill

Ringkasan perintah konkret yang dipakai agent dalam siklus self-improvement. Nama tool mengikuti agent acuan repo ini. Bila agent Anda memakai nama lain, lihat [Pemetaan ke Agent Lain](#pemetaan-ke-agent-lain); prinsipnya tetap sama.

## Perintah Inti

| Tujuan | Perintah |
|---|---|
| Daftar skill tersedia | `skills_list()` |
| Muat isi skill (+ file pendukung) | `skill_view(name)` / `skill_view(name, file_path='references/x.md')` |
| Buat skill baru | `skill_manage(operations=[{action:'create', name, content}])` |
| Patch terarah | `skill_manage(operations=[{action:'patch', name, old_string, new_string}])` |
| Tambah file pendukung | `skill_manage(operations=[{action:'write_file', name, file_path:'references/x.md', file_content:...}])` |
| Hapus skill (satu-satunya operasi tunggal) | `skill_manage(operations=[{action:'delete', name}])` |

`delete` dijalankan sendirian: jangan digabung dengan operasi lain dalam satu batch, dan hanya setelah isi skill itu dibaca dan (bila perlu) dipindahkan ke skill lain.

## Contoh Call Lengkap (pseudokode)

```python
# 1. Buat skill baru + file pendukung dalam satu call (atomik)
skill_manage(operations=[
    {"action": "create", "name": "deploy-static-site",
     "content": "<isi SKILL.md lengkap dengan frontmatter>"},
    {"action": "write_file", "name": "deploy-static-site",
     "file_path": "references/rollback.md", "file_content": "# Rollback\n..."},
])

# 2. Patch terarah: old_string disalin PERSIS dari hasil skill_view terbaru
skill_manage(operations=[
    {"action": "patch", "name": "deploy-static-site",
     "old_string": "4. Cek hasil dengan curl.",
     "new_string": "4. Verifikasi: `curl -sI --max-time 15 \"$SITE_URL\"` harus 200, "
                   "lalu bandingkan hash `index.html`."},
])

# 3. Hapus entri basi + tambah entri baru dalam SATU call
skill_manage(operations=[
    {"action": "patch", "name": "deploy-static-site",
     "old_string": "- Unggah lewat ftp.\n", "new_string": ""},
    {"action": "patch", "name": "deploy-static-site",
     "old_string": "## Pitfalls\n",
     "new_string": "## Pitfalls\n- `rsync` menggantung saat SSH putus → bungkus dengan "
                   "`timeout --kill-after=10s 300s`.\n"},
])

# 4. Hapus skill (operasi tunggal)
skill_manage(operations=[{"action": "delete", "name": "skill-lama"}])
```

## Aturan Batch

- Semua perubahan ke satu skill dalam **SATU call** `skill_manage` dengan array `operations`: atomik, gagal satu = rollback semua.
- Isi karakter dicek hanya pada hasil final, jadi satu call bisa menghapus entri basi **dan** menambah entri baru sekaligus.

Konsekuensi praktis:

1. Saat skill mendekati batas karakter, hapus atau ringkas entri basi di call yang sama dengan penambahan. Bila dipecah ke dua call, call penambahan bisa ditolak padahal hasil akhirnya muat.
2. Bila batch gagal, tidak ada yang berubah. Baca pesan error, perbaiki operasi yang bermasalah, lalu kirim ulang seluruh batch.
3. Setelah batch sukses, tetap verifikasi dengan `skill_view` (lihat siklus di [README](../README.md#2-siklus-hidup-skill)).

## Troubleshooting Patch

| Gejala | Kemungkinan akar | Tindakan |
|---|---|---|
| Patch ditolak: pola tidak cocok ("no-match") | Skill berubah sejak dibaca; `old_string` diketik dari ingatan; beda spasi, baris baru, atau karakter Unicode | `skill_view` ulang, salin `old_string` persis dari output, kirim ulang |
| Pola cocok di lebih dari satu tempat | `old_string` terlalu pendek atau umum | Perluas dengan baris di sekitarnya sampai unik |
| Ditolak karena melebihi batas karakter | Skill sudah penuh | Di call yang sama: hapus atau ringkas entri basi, atau pindahkan detail ke `references/` lewat `write_file` |
| Patch mendarat tetapi bagian lain berubah atau hilang | Memakai penulisan ulang penuh, bukan patch terarah | Pakai patch terarah; bandingkan hasil `skill_view` dengan isi sebelumnya |
| Batch gagal seluruhnya | Satu operasi bermasalah memicu rollback semua | Perbaiki operasi itu, kirim ulang batch utuh |
| `skill_view` tidak menampilkan perubahan | Patch tidak mendarat | Jangan menyatakan sukses; ulangi dari reload; bila tetap gagal, laporkan sebagai blocker ([P6](principles.md#p6-jangan-mengarang-hasil)) |

## Pemetaan ke Agent Lain

Tidak semua agent punya tool `skills_list` / `skill_view` / `skill_manage`. Konsepnya dapat dipetakan ke operasi file biasa:

| Konsep | Tool `skill_*` | Agent berbasis file |
|---|---|---|
| Daftar skill | `skills_list()` | Daftar `SKILL.md` di direktori skills; tampilkan `name` + `description` |
| Muat skill | `skill_view(name)` | Baca `SKILL.md`, lalu file `references/` yang relevan |
| Patch terarah | `skill_manage(patch)` | Ganti satu string yang unik di `SKILL.md` |
| Batch atomik | Satu call `operations` | Edit di salinan sementara, validasi dengan linter, lalu timpa; atau satu commit git per perubahan |
| Verifikasi | `skill_view` ulang | Baca ulang file, jalankan `python scripts/lint_skill.py`, periksa `git diff` |
| Hapus | `delete` | Pindahkan ke arsip atau `git rm`; jangan hapus permanen tanpa salinan |

Lokasi direktori skill yang umum dipakai berbagai ekosistem agent (pilih sesuai agent Anda, atau simpan di repo proyek agar ikut ter-commit):

- Lingkup proyek: `.agents/skills/<nama-skill>/`, `.claude/skills/<nama-skill>/`, `.cursor/skills/<nama-skill>/`.
- Lingkup global user: `~/.agents/skills/<nama-skill>/`, `~/.claude/skills/<nama-skill>/`, `~/.gemini/antigravity/skills/<nama-skill>/`.

**Koordinasi multi-agent / subagent:** saat beberapa subagent berjalan paralel, jangan biarkan semuanya mem-patch skill yang sama secara bersamaan. Subagent cukup melaporkan temuan + bukti nyata ke parent/integrator; parent memverifikasi handle nyata ([P7](principles.md#p7-verifikasi-kerja-pihak-ketiga)) lalu mengirim satu batch patch terpadu.

## Pengecekan Lokal dan Pembuatan Skill dengan `scripts/`

```bash
python scripts/init_skill.py nama-skill --out DIREKTORI_SKILLS --trigger "pemicu tugas"
python scripts/lint_skill.py PATH_SKILL_ATAU_DIREKTORI --strict   # bentuk & keamanan skill + references/
python scripts/audit_skills.py DIREKTORI_SKILLS --git-age          # laporan audit berkala
```

Aturan yang diperiksa dan cara membaca laporannya ada di [periodic-review.md](periodic-review.md#otomasi-dengan-scripts).

## Pattern Pemecahan Masalah yang Teruji

1. **Error dua kali = gali akar masalah, bukan retry buta.** ([P4](principles.md#p4-error-dua-kali-gali-akar-masalah))
2. **Verifikasi setiap patch** dengan membaca ulang hasil.
3. **Bukti di luar agent** (tx hash, path file) adalah satu-satunya bukti sah. ([P6](principles.md#p6-jangan-mengarang-hasil), [P7](principles.md#p7-verifikasi-kerja-pihak-ketiga))
4. **Simpan resep recovery** di skill: mis. pemulihan channel on-chain (PendingAck → forceAck → expireForceOpen). ([P9](principles.md#p9-simpan-resep-recovery))
5. **Berlapis**: loop otonom + watchdog cron + hard-timeout + watcher berbasis event. ([P8](principles.md#p8-berlapis-untuk-tugas-otonom))
