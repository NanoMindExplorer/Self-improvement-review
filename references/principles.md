# Prinsip Universal yang Terbukti: Detail & Snippet

Sepuluh prinsip dari praktik nyata. Setiap prinsip punya ID tetap (P1 sampai P10) agar bisa dirujuk dari dokumen lain, dengan pola yang sama: **Aturan → Kenapa → Cara → Cek**.

Snippet shell dan Python di bawah dijalankan dan diuji di Linux (Ubuntu) saat menyusun versi ini. Sesuaikan path dan nama sebelum dipakai; di macOS/BSD beberapa opsi (`flock`, `ps -o etimes`, `xargs -r`) berbeda atau tidak tersedia.

---

## P1. Reload sebelum patch

**Aturan.** Selalu baca isi skill terbaru sebelum patch. Patch terhadap isi yang sedang dilihat, bukan ingatan.

**Kenapa.** Skill bisa berubah sejak terakhir dibaca (patch sebelumnya, sesi lain, edit user). `old_string` yang diketik dari ingatan menghasilkan "no-match" atau menimpa isi lain.

**Cara.**

1. `skill_view(name)` untuk mendapat isi terbaru.
2. Salin `old_string` persis dari output (spasi, baris baru, dan karakter Unicode ikut dihitung).
3. Kirim patch, atau batch bila ada beberapa perubahan ([commands.md](commands.md#aturan-batch)).
4. `skill_view(name)` lagi untuk memverifikasi.

**Cek.** Hasil verifikasi memuat `new_string`, dan bagian lain skill tidak berubah.

---

## P2. Anchor pola pencocokan

**Aturan.** Watchdog dan pola pencocokan harus di-anchor. `pgrep -f 'skrip.sh'` bisa cocok dengan perintahnya sendiri sehingga restart tidak pernah terjadi. Gunakan `'^bash /path/skrip.sh' | wc -l`.

**Kenapa.** `pgrep -f` mencocokkan seluruh baris perintah. Shell pemanggil (`bash -c "... pgrep -f skrip.sh ..."`) memuat teks yang sama di baris perintahnya, jadi ikut terhitung dan watchdog mengira skrip masih hidup. Hasil uji: saat skrip tidak berjalan, pola tanpa anchor tetap melaporkan lebih dari nol proses; pola ber-anchor melaporkan 0, dan tepat 1 saat skrip berjalan.

**Cara.**

```bash
# ❌ ikut menghitung shell pemanggil yang memuat teks 'skrip.sh'
pgrep -f 'skrip.sh' | wc -l

# ✅ anchored: hanya proses yang baris perintahnya DIMULAI dengan pola ini
pgrep -f '^bash /path/skrip.sh' | wc -l
```

Pola anchored harus sama persis dengan cara proses diluncurkan. Hasil uji: `bash /path/skrip.sh` tampil sebagai `bash /path/skrip.sh`, tetapi `./skrip.sh` (shebang `#!/usr/bin/env bash`) tampil sebagai `bash ./skrip.sh`, sehingga pola dengan path absolut tidak cocok. Shebang `#!/bin/bash` biasanya tampil dengan `/bin/bash` di depan. Karena itu:

- Periksa bentuk sebenarnya dengan `ps -eo pid,args` sebelum menulis pola.
- Luncurkan proses selalu dengan satu bentuk yang tetap (path absolut), misalnya `bash /path/skrip.sh`.

Lebih kuat lagi: gunakan kunci singleton, bukan `pgrep`.

```bash
# Linux (util-linux): kunci lepas otomatis saat proses mati
LOCK_DIR="${TMPDIR:-/tmp}"
exec 9>"$LOCK_DIR/skrip.lock"
flock -n 9 || { echo "instance lain masih berjalan"; exit 0; }

# Tanpa flock: mkdir bersifat atomik (pakai $TMPDIR agar jalan di Android/Termux juga)
mkdir "$LOCK_DIR/skrip.lock" 2>/dev/null || { echo "sudah berjalan"; exit 0; }
trap 'rmdir "$LOCK_DIR/skrip.lock"' EXIT
```

Kunci `mkdir` tertinggal bila proses dibunuh dengan `SIGKILL`; lihat resep pemulihannya di [P9](#p9-simpan-resep-recovery).

**Cek.** Jalankan pemeriksaan saat skrip TIDAK berjalan (harus 0) dan saat berjalan (harus 1) sebelum memercayai watchdog.

---

## P3. Hard-timeout untuk proses yang bisa menggantung

**Aturan.** Proses yang bisa menggantung wajib hard-timeout. Bungkus CLI/permintaan jaringan berisiko dengan `timeout`, plus watchdog untuk proses yatim.

**Kenapa.** Tanpa batas waktu, satu koneksi putus bisa menahan seluruh antrean kerja tanpa error apa pun.

**Cara.**

```bash
# SIGTERM pada detik ke-30; bila masih hidup, SIGKILL 5 detik kemudian.
timeout --kill-after=5s 30s perintah-berisiko
echo "exit=$?"        # 124 = kena timeout

curl --connect-timeout 10 --max-time 30 "$URL"
```

```python
import subprocess
import requests

subprocess.run(["perintah", "arg"], timeout=30, check=True)   # TimeoutExpired bila lewat
requests.get(url, timeout=(5, 30))   # (connect, read); tanpa timeout, requests bisa menunggu selamanya
```

Nilai `read` pada `requests` adalah jeda maksimum antar-byte, bukan total waktu; untuk batas total bungkus panggilan dengan `timeout` di tingkat proses.

Watchdog untuk proses yatim: bunuh proses yang sudah berjalan terlalu lama dengan baris perintah yang persis.

```bash
# bunuh 'bash /path/skrip.sh' yang umurnya > 3600 detik (Linux procps)
ps -eo pid,etimes,args | awk '$2 > 3600 && $3 == "bash" && $4 == "/path/skrip.sh" {print $1}' | xargs -r kill
```

Syarat umur (`etimes`) sekaligus mencegah `ps`/`awk` mencocokkan dirinya sendiri. Di lingkungan non-procps (macOS/BSD atau sebagian BusyBox) yang tidak mendukung `etimes`, bungkus langsung pekerja dengan `timeout --kill-after=10s 3600s` saat diluncurkan.

**Cek.** Simulasikan hang (`timeout 2s sleep 100`) dan pastikan perintah kembali dengan exit code 124.

---

## P4. Error dua kali: gali akar masalah

**Aturan.** Error dua kali = gali akar masalah, bukan retry buta. Ganti pendekatan, jangan ulangi cara yang sama.

**Kenapa.** Mengulang perintah yang sama dengan input yang sama hanya menghasilkan error yang sama, dan membuang waktu serta kuota.

**Cara.**

1. Baca pesan error LENGKAP, bukan hanya baris terakhir.
2. Klasifikasikan:

| Jenis | Contoh | Respons |
|---|---|---|
| Transien | 429, 503, timeout, DNS sesaat | Backoff terbatas ([P10](#p10-rate-limit-dan-quota-adalah-kondisi-normal)), lalu laporkan |
| Deterministik | 400/422 validasi, 401/403 izin, 404 tidak ada, syntax error | Ubah input, izin, atau jalur; mengulang percuma |
| Tidak dikenal | Pesan asing, hang tanpa error | Reproduksi minimal; ubah SATU variabel per percobaan |

3. Catat hasil setiap percobaan agar tidak mengulang jalan buntu.
4. Dua pendekatan berbeda gagal → fallback ([P5](#p5-fallback-tool)) atau eskalasi ke user dengan bukti ([P6](#p6-jangan-mengarang-hasil)).
5. Setelah solusi ditemukan, jalankan Gerbang Pelajaran dan tulis ke skill (gejala → akar masalah → fix).

**Cek.** Percobaan kedua berbeda dari yang pertama pada sedikitnya satu variabel yang bisa disebutkan.

---

## P5. Fallback tool

**Aturan.** Jika tool gagal 2× dengan error aneh, pindah ke jalur alternatif: file di disk, editor lain, atau skill sebagai memori prosedural.

**Kenapa.** Tool yang rusak tidak akan sembuh karena dicoba ulang, sementara tujuan akhirnya (menulis file, menyimpan prosedur) biasanya punya jalur lain.

**Cara.** Urutan yang disarankan:

1. Tool setara yang melakukan hal sama.
2. Jalur manual dengan hasil identik, misalnya menulis file langsung di disk alih-alih lewat tool editor.
3. Bila tool memory bermasalah saat menyimpan prosedur, simpan di skill: prosedur memang tempatnya di skill.
4. Semua jalur gagal → laporkan blocker dengan bukti ([P6](#p6-jangan-mengarang-hasil)).

**Cek.** Fallback yang berhasil dicatat di Pitfalls skill terkait dalam bentuk "bila X gagal dua kali dengan error E → pakai Y".

---

## P6. Jangan mengarang hasil

**Aturan.** Melaporkan blocker dengan jujur lebih baik daripada mengarang output yang tampak masuk akal. Selalu sertakan bukti nyata (hash, path, output asli).

**Kenapa.** Hasil karangan merusak setiap keputusan yang dibangun di atasnya, dan baru ketahuan saat biayanya sudah besar.

**Cara.** Bandingkan bukti dengan klaim:

| Klaim | ❌ Bukan bukti | ✅ Bukti |
|---|---|---|
| "File sudah dibuat" | "Saya sudah menulisnya" | `ls -l /path/file` ditambah beberapa baris pertama isinya |
| "Deploy berhasil" | "Perintah selesai tanpa error" | `curl -sI URL` berstatus 200 dan hash isi cocok |
| "Transaksi terkirim" | "Tool mengembalikan sukses" | tx hash ditambah status receipt di explorer atau RPC |
| "Tes lulus" | "Seharusnya lulus" | output runner yang menyebut jumlah tes lulus |

Bila terblokir, pakai [template laporan blocker](templates.md#template-laporan-blocker): status, yang dicoba, error asli, dan yang dibutuhkan.

**Cek.** Setiap kata "berhasil" di laporan punya bukti yang bisa dibuka orang lain.

---

## P7. Verifikasi kerja pihak ketiga

**Aturan.** Hasil subagent atau pihak eksternal adalah laporan mandiri. Verifikasi handle nyata (URL, tx hash, path) sebelum menyatakan sukses.

**Kenapa.** Subagent bisa keliru, terpotong, atau melaporkan niat sebagai hasil. Yang bertanggung jawab atas klaim akhir tetap agent yang melapor ke user.

**Cara.**

| Handle | Verifikasi |
|---|---|
| URL | Buka/fetch; periksa status dan isi yang relevan |
| Path file | `ls -l`, `wc -c`, baca bagian yang dilaporkan |
| Commit atau PR | Lihat diff yang nyata; jalankan tes |
| tx hash | Periksa receipt/status dan jumlah konfirmasi di explorer atau RPC |
| Angka atau kutipan | Telusuri ke sumber asli |

Bila handle tidak ada atau tidak cocok dengan klaim, anggap tugas BELUM selesai dan laporkan selisihnya.

**Cek.** Laporan akhir menyebut handle yang sudah Anda buka sendiri, bukan hanya yang dilaporkan subagent.

---

## P8. Berlapis untuk tugas otonom

**Aturan.** Tugas otonom butuh lapisan: loop otonom + watchdog cron + hard-timeout + watcher berbasis event.

**Kenapa.** Tiap lapisan menutup mode gagal yang tidak terlihat oleh lapisan lain.

| Lapisan | Tugas | Mode gagal yang ditutup |
|---|---|---|
| Loop otonom | Menjalankan pekerjaan | (pekerjaan utama) |
| Watchdog cron | Cek hidup dan restart (pola anchored, [P2](#p2-anchor-pola-pencocokan)) | Proses mati atau crash |
| Hard-timeout | Membatasi durasi tiap langkah ([P3](#p3-hard-timeout-untuk-proses-yang-bisa-menggantung)) | Proses menggantung |
| Watcher event | Bereaksi pada perubahan (file, webhook) | Keterlambatan akibat polling |

**Cara.** Contoh watchdog (diuji: me-restart worker yang mati, tidak menggandakan worker yang hidup, dan aman dipanggil lewat `sh -c` seperti cron):

```bash
#!/usr/bin/env bash
# watchdog.sh: hidupkan ulang worker bila mati. Jalankan dari cron tiap 5 menit.
WORKER=/path/worker.sh
if [ "$(pgrep -f "^bash ${WORKER}" | wc -l)" -eq 0 ]; then
  nohup bash "${WORKER}" >> /path/worker.log 2>&1 &
  echo "$(date -Is) worker di-restart"
fi
```

```cron
*/5 * * * * /path/watchdog.sh >> /path/watchdog.log 2>&1
```

Worker harus diluncurkan dengan bentuk yang sama persis dengan pola (`bash /path/worker.sh`), kalau tidak pemeriksaan selalu melihat 0 dan worker digandakan.

**Cek.** Matikan worker secara sengaja dan pastikan watchdog menghidupkannya kembali pada putaran berikutnya.

---

## P9. Simpan resep recovery

**Aturan.** Simpan resep recovery, bukan hanya resep eksekusi: cara memulihkan state yang macet atau terkunci untuk setiap jenis kegagalan.

**Kenapa.** Resep eksekusi hanya berguna saat semuanya mulus. Pada kegagalan, resep pemulihan yang menentukan seberapa cepat kerja kembali jalan.

**Cara.** Format: **Gejala → Diagnosis → Pemulihan → Verifikasi**, ditulis di bagian `## Recovery` skill ([template](templates.md#template-resep-recovery)).

Contoh 1: kunci basi pada skrip singleton

- Gejala: skrip menolak berjalan dengan pesan "sudah berjalan", padahal tidak ada prosesnya.
- Diagnosis: `pgrep -f '^bash /path/skrip.sh'` memberi 0, tetapi direktori kunci `/tmp/skrip.lock` masih ada (proses sebelumnya dibunuh paksa).
- Pemulihan: `rmdir /tmp/skrip.lock`. Kunci `flock` tidak butuh langkah ini karena lepas otomatis saat proses mati.
- Verifikasi: jalankan ulang skrip; log menunjukkan "mulai".

Contoh 2: channel on-chain macet

- Gejala: channel macet di state `PendingAck`.
- Diagnosis: state `PendingAck` tidak menerima `timeout`.
- Pemulihan: `forceAck(id, enclaveKey)` lalu `expireForceOpen(id)`.
- Verifikasi: state akhir channel dan tx hash dari kedua transaksi.

Contoh 3: watchdog tidak pernah me-restart

- Gejala: worker mati berjam-jam, watchdog melaporkan "masih hidup".
- Diagnosis: pola `pgrep` tanpa anchor cocok dengan shell watchdog sendiri ([P2](#p2-anchor-pola-pencocokan)).
- Pemulihan: ganti dengan pola anchored yang sesuai bentuk peluncuran, lalu jalankan watchdog sekali secara manual.
- Verifikasi: `pgrep -f '^bash /path/worker.sh' | wc -l` memberi 1 setelah restart.

**Cek.** Untuk setiap kegagalan yang pernah terjadi ada satu entri recovery yang bisa dijalankan tanpa menebak.

---

## P10. Rate-limit dan quota adalah kondisi normal

**Aturan.** Tangani 429/503 dengan backoff yang jujur; jangan dipaksa.

**Kenapa.** Layanan membatasi laju untuk melindungi dirinya. Retry rapat memperparah pembatasan dan bisa berujung pemblokiran.

**Cara.**

```python
import random
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime


def _parse_retry_after(raw):
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        return max(0.0, float(raw))
    except ValueError:
        pass
    try:
        dt = parsedate_to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(0.0, (dt - datetime.now(timezone.utc)).total_seconds())
    except (TypeError, ValueError):
        return None


def with_backoff(call, retries=5, base=1.0, cap=60.0, max_wait=300.0):
    """call() mengembalikan objek dengan .status_code dan .headers. Berhenti jujur setelah retries."""
    for attempt in range(retries):
        resp = call()
        if resp.status_code not in (429, 503):
            return resp
        if attempt == retries - 1:
            break
        ra = _parse_retry_after(resp.headers.get("Retry-After"))
        delay = ra if ra is not None else min(cap, base * 2 ** attempt)
        if delay > max_wait:
            raise RuntimeError(f"Retry-After terlalu lama ({delay:.0f}s > {max_wait:.0f}s): laporkan blocker")
        delay += random.uniform(0, delay / 4)   # jitter hanya menambah, tidak mengurangi Retry-After
        print(f"[backoff] {resp.status_code}; tunggu {delay:.1f}s (percobaan {attempt + 1}/{retries})")
        time.sleep(delay)
    raise RuntimeError("masih dibatasi setelah semua percobaan: laporkan blocker, jangan dipaksa")
```

Hasil uji: tanpa `Retry-After`, jeda tumbuh eksponensial (1 s, 2 s, 4 s, 8 s, masing-masing ditambah jitter hingga 25%); `Retry-After` berupa angka (bulat maupun desimal) atau tanggal HTTP dihormati sebagai batas bawah; bila `Retry-After` melewati `max_wait`, fungsi gagal cepat sebagai blocker alih-alih tidur berjam-jam; bila selalu 429/503, fungsi berhenti setelah percobaan terakhir tanpa tidur sia-sia.

Aturan tambahan:

- Setiap penantian dicatat di log agar perilaku bisa diaudit.
- Jangan menghindari batas dengan memutar kunci atau IP kecuali penyedia layanan mengizinkannya.
- Kuota harian habis: jadwalkan ulang dan beri tahu user; jangan mencoba terus.

**Cek.** Jumlah percobaan dan total waktu tunggu terbatas, dan kegagalan akhir dilaporkan sebagai blocker lengkap dengan status HTTP asli.
