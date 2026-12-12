# Referensi: Perintah & Pola Operasional Skill

Ringkasan perintah konkret yang dipakai agent dalam siklus self-improvement.

## Perintah Inti

| Tujuan | Perintah |
|---|---|
| Daftar skill tersedia | `skills_list()` |
| Muat isi skill (+ file pendukung) | `skill_view(name)` / `skill_view(name, file_path='references/x.md')` |
| Buat skill baru | `skill_manage(operations=[{action:'create', name, content}])` |
| Patch terarah | `skill_manage(operations=[{action:'patch', name, old_string, new_string}])` |
| Tambah file pendukung | `skill_manage(operations=[{action:'write_file', name, file_path:'references/x.md', file_content:...}])` |
| Hapus skill (satu-satunya op tunggal) | `skill_manage(operations=[{action:'delete', name}])` |

## Aturan Batch

- Semua perubahan ke satu skill dalam **SATU call** `skill_manage` dengan array `operations` — atomik, gagal satu = rollback semua.
- Isi karakter dicek hanya pada hasil final → satu call bisa menghapus entri basi + menambah baru sekaligus.

## Pattern Pemecahan Masalah yang Teruji

1. **Error dua kali = gali akar masalah, bukan retry buta.**
2. **Verifikasi setiap patch** dengan membaca ulang hasil.
3. **Bukti di luar agent** (tx hash, path file) adalah satu-satunya bukti sah.
4. **Simpan resep recovery** di skill: mis. pemulihan channel on-chain (PendingAck → forceAck → expireForceOpen).
5. **Berlapis**: loop otonom + watchdog cron + hard-timeout + watcher berbasis event.
