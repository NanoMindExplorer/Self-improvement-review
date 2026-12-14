---
name: deploy-static-site
description: >-
  Use when men-deploy situs statis ke server lewat rsync. Build, sinkronkan, lalu verifikasi URL publik.
---

# Deploy Situs Statis

## Prasyarat
- Akses SSH berbasis kunci; path kunci ada di `$DEPLOY_KEY` (jangan tulis isi kunci di sini).
- Variabel env: `DEPLOY_HOST`, `DEPLOY_PATH`, `SITE_URL`.
- Build lokal berhasil: `npm run build` menghasilkan folder `dist/` berisi `index.html`.

## SOP
1. Build: `npm run build`; pastikan `dist/index.html` ada sebelum lanjut.
2. Dry-run: `rsync -avzn --delete dist/ "$DEPLOY_HOST:$DEPLOY_PATH/"`; baca daftar file yang akan dihapus.
3. Sinkronkan: `timeout --kill-after=10s 300s rsync -avz --delete -e "ssh -o ConnectTimeout=15 -o ServerAliveInterval=15 -o ServerAliveCountMax=3" dist/ "$DEPLOY_HOST:$DEPLOY_PATH/"`.
4. Verifikasi: `curl -sI --max-time 15 "$SITE_URL"` harus berstatus 200, lalu bandingkan hash (lihat bagian Verifikasi).

## Verifikasi
- Bukti sah: status 200 dan `sha256sum dist/index.html` sama dengan hash isi `$SITE_URL` yang diambil dengan `curl -s`.
- Laporkan hash dan status asli, bukan kesimpulan "berhasil" tanpa bukti.

## Pitfalls
- `rsync` menggantung saat koneksi SSH putus → bungkus dengan `timeout --kill-after=10s 300s` dan set `ServerAliveInterval`; tanpa batas waktu proses menunggu selamanya.
- `--delete` menghapus apa pun di server yang tidak ada di `dist/` (misalnya `uploads/`) → selalu dry-run `-n` dulu, baca daftar penghapusan, dan tambahkan `--exclude=uploads/` bila perlu.
- Garis miring akhir pada sumber menentukan hasil: `dist/` menyalin ISI folder, `dist` menyalin FOLDER-nya → selalu tulis `dist/`.
- Halaman masih versi lama setelah deploy berarti cache CDN/browser, bukan deploy gagal → bandingkan hash dari origin, lalu tambahkan `?v=<hash>` atau purge cache sebelum menyatakan sukses.

## Recovery
- Deploy terhenti di tengah: jalankan ulang langkah 3 (rsync idempoten); tidak perlu membersihkan manual.
- File server terhapus tak sengaja: pulihkan dari backup/snapshot server; jangan jalankan `--delete` lagi sebelum dry-run bersih.
