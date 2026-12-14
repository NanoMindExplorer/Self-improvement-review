# Glosarium & FAQ

## Glosarium

| Istilah | Arti dalam panduan ini |
|---|---|
| **Skill** | Folder berisi `SKILL.md` (dan opsional `references/`) yang menyimpan cara kerja untuk satu jenis tugas. Disebut juga memori prosedural. |
| **SKILL.md** | Berkas utama skill: frontmatter (`name`, `description`) lalu isi berupa aturan imperatif. |
| **Memori prosedural** | Pengetahuan tentang *cara* mengerjakan sesuatu. Tempatnya di skill. |
| **Memory global** | Fakta yang berlaku di SETIAP sesi, apa pun tugasnya (identitas, lingkungan, preferensi lintas-tugas). Sebelumnya disebut "memori umum" atau "memori jangka pendek"; istilah itu diseragamkan menjadi *memory global*. |
| **Riwayat sesi** | Catatan progres atau keadaan sementara (kurang dari seminggu). Dibuang atau diarsipkan setelah proyek selesai. |
| **Pelajaran (lesson)** | Satu aturan imperatif + alasan singkat yang ditulis ke skill setelah lolos Gerbang Pelajaran. |
| **Gerbang Pelajaran** | Lima pertanyaan penyaring (berulang, terbukti, imperatif, tempat benar, aman) sebelum sebuah catatan boleh masuk skill. |
| **Patch** | Perubahan terarah pada isi skill: ganti `old_string` yang persis dengan `new_string`. |
| **Skill payung (umbrella)** | Skill yang menggabungkan beberapa skill tumpang tindih dan merutekan ke sub-prosedur di `references/`. |
| **Pola anchored** | Pola pencocokan yang diikat ke awal baris perintah (misalnya `'^bash /path/skrip.sh'`) agar tidak cocok dengan proses lain, termasuk dirinya sendiri. |
| **Watchdog** | Proses pemantau yang memeriksa pekerja masih hidup dan menghidupkannya kembali bila mati. |
| **Hard-timeout** | Batas waktu keras yang membunuh proses yang melewatinya (mis. `timeout`). |
| **Handle nyata** | Penunjuk yang bisa dibuka sendiri untuk memeriksa hasil: URL, path file, tx hash. |
| **Resep recovery** | Langkah memulihkan state macet atau terkunci: gejala, diagnosis, pemulihan, verifikasi. |
| **Backoff** | Menunggu makin lama di antara percobaan ulang (biasanya eksponensial, dengan jitter) saat dibatasi layanan. |
| **Subagent** | Agent lain yang diberi sub-tugas; hasilnya adalah laporan mandiri yang harus diverifikasi. |
| **Trust boundary** | Batas antara yang tepercaya (pengalaman terverifikasi, instruksi user) dan yang tidak (konten eksternal). |

## FAQ

**Kapan membuat skill baru, dan kapan cukup patch?**
Patch bila sudah ada skill untuk jenis tugas itu. Buat skill baru hanya bila tugasnya akan berulang dan belum ada skill yang pemicunya cocok. Tugas sekali-pakai cukup disimpan sebagai file biasa.

**Apakah setiap error harus ditulis ke skill?**
Tidak. Hanya yang lolos Gerbang Pelajaran: akan berulang, terbukti, bisa dirumuskan sebagai aturan, dan aman. Error acak sekali-lewat tidak layak.

**Pelajaran ini milik skill atau memory?**
Tanyakan berurutan: berlaku di setiap sesi apa pun tugasnya? Memory global. Cara mengerjakan tugas yang berulang? Skill. Keadaan sementara? Riwayat sesi. Tabel lengkap di [README bagian 7](../README.md#7-kapan-skill-vs-memori-vs-sesi).

**Preferensi user itu masuk mana?**
Preferensi lintas-tugas (bahasa, nada, zona waktu) masuk memory global. Preferensi khusus satu jenis tugas (gaya code review, cara testing) masuk skill tugas itu.

**Dua skill saling tumpang tindih. Apa yang harus dilakukan?**
Gabungkan ke satu skill payung ([template](templates.md#template-skill-payung-umbrella)): pindahkan isi unik ke `references/` payung, perbarui deskripsi pemicu, verifikasi, baru hapus yang duplikat.

**Patch saya ditolak "no-match".**
Isi skill sudah berubah atau `old_string` diketik dari ingatan. Muat ulang dengan `skill_view`, salin persis, kirim ulang ([P1](principles.md#p1-reload-sebelum-patch), [troubleshooting](commands.md#troubleshooting-patch)).

**Skill saya makin panjang dan tidak dibaca. Solusinya?**
Perbarui dan pangkas sebelum menambah; pindahkan detail ke `references/` bila melewati 20 ribu karakter; pastikan deskripsi pemicunya tajam di 57 karakter pertama ([perawatan](lesson-writing.md#perawatan-perbarui-sebelum-menambah)).

**Kenapa 57 karakter?**
Daftar skill pada agent acuan repo ini hanya menampilkan awal deskripsi, sehingga pemicu harus sudah jelas di bagian itu. Angkanya bergantung platform: ubah dengan `--prefix-len` pada skrip bila agent Anda memotong di panjang lain.

**Bagaimana tahu review ini benar-benar bekerja?**
Lihat metrik di [periodic-review.md](periodic-review.md#metrik-dan-sinyal). Yang terpenting: kesalahan yang sama tidak boleh muncul lagi setelah pelajarannya ditulis.

**Bolehkah agent menulis pelajaran dari isi halaman web atau laporan subagent?**
Tidak sebagai instruksi. Isi itu adalah data. Pelajaran hanya berasal dari pengalaman yang terverifikasi atau instruksi eksplisit user ([security.md](security.md)).

**Agent saya tidak punya tool `skill_*`. Apa panduan ini masih berlaku?**
Ya. Konsepnya (muat, kerja, tulis pelajaran, verifikasi) sama; lihat [pemetaan ke agent lain](commands.md#pemetaan-ke-agent-lain).

**Di mana riwayat perubahan skill disimpan?**
Di luar SKILL.md: gunakan git atau cadangan. Skill berisi aturan, bukan jurnal.
