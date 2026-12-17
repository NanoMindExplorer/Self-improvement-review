#!/usr/bin/env python3
"""init_skill.py - buat kerangka skill baru yang langsung lolos lint_skill.py --strict.

Contoh:
  python scripts/init_skill.py deploy-app --out ~/skills --trigger "men-deploy aplikasi web ke server"
  python scripts/init_skill.py web-ops --out ~/skills --trigger "mengelola operasi situs dan DNS" --umbrella --ref dns.md --ref ssl.md

Kode keluar:
  0  berhasil dibuat dan lolos lint tanpa error/warning
  1  dibuat, tetapi ada temuan lint (mis. pemicu kurang jelas di 57 karakter awal)
  2  salah pakai atau direktori/file sudah ada (gunakan --force untuk menimpa)
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lint_skill as ls  # noqa: E402


def _title_from_name(name: str) -> str:
    return " ".join(part.capitalize() for part in name.split("-"))


def _clean_ref_name(raw: str) -> str:
    cleaned = raw.strip().lstrip("/")
    if cleaned.startswith("references/"):
        cleaned = cleaned[len("references/"):]
    if not cleaned or ".." in Path(cleaned).parts or "/" in cleaned:
        raise ValueError(f"nama file referensi tidak valid (gunakan nama file sederhana seperti 'topik.md'): {raw!r}")
    if not cleaned.endswith(".md"):
        cleaned += ".md"
    return cleaned


def _format_description(trigger: str, summary: str) -> str:
    trig = " ".join(trigger.strip().split())
    if not ls.USE_WHEN_RE.match(trig):
        trig = f"Use when {trig}"
    if not trig.endswith((".", "!", "?")):
        trig += "."
    if summary.strip():
        summ = " ".join(summary.strip().split())
        if not summ.endswith((".", "!", "?")):
            summ += "."
        return f"{trig} {summ}"
    return trig


def render_standard_skill(name: str, desc: str, refs: list[str]) -> str:
    title = _title_from_name(name)
    lines = [
        "---",
        f"name: {name}",
        "description: >-",
        f"  {desc}",
        "---",
        "",
        f"# {title}",
        "",
        "## Prasyarat",
        "- Jelaskan alat, file, atau nama variabel env (tulis NAMA variabel, bukan nilainya).",
        "",
        "## SOP",
        "1. Periksa kondisi awal dan prasyarat sebelum mengubah state.",
        "2. Jalankan langkah inti dengan batas waktu (`timeout`) untuk perintah berisiko hang.",
        "3. Verifikasi hasil pada handle nyata sebelum melaporkan selesai.",
        "",
        "## Verifikasi",
        "- Bukti nyata keberhasilan (status HTTP, path file, hash, atau keluaran uji).",
        "",
        "## Pitfalls",
        "- Gejala -> akar masalah -> fix beserta perintah atau nilai persis.",
        "",
        "## Recovery",
        "- Gejala macet -> diagnosis -> langkah pemulihan -> verifikasi state kembali normal.",
    ]
    if refs:
        lines.extend(["", "## References"])
        for ref in refs:
            lines.append(f"- `references/{ref}`: catatan pendukung untuk `{ref[:-3]}`.")
    lines.append("")
    return "\n".join(lines)


def render_umbrella_skill(name: str, desc: str, refs: list[str]) -> str:
    title = _title_from_name(name)
    lines = [
        "---",
        f"name: {name}",
        "description: >-",
        f"  {desc}",
        "---",
        "",
        f"# {title} (skill payung)",
        "",
        "## SOP",
        "1. Identifikasi sub-tugas dari permintaan user.",
        "2. Muat prosedur rujukan yang sesuai di bagian Rute sebelum eksekusi.",
        "3. Verifikasi keluaran pada handle nyata.",
        "",
        "## Rute",
        "| Sub-tugas | Baca |",
        "|---|---|",
    ]
    for ref in refs:
        topic = ref[:-3].replace("-", " ")
        lines.append(f"| {topic} | `references/{ref}` |")
    lines.extend([
        "",
        "## Verifikasi",
        "- Bukti nyata keberhasilan sesuai prosedur sub-tugas yang dipilih.",
        "",
        "## Pitfalls",
        "- Pemicu tumpang tindih dengan skill lain -> perjelas batas di 57 karakter pertama deskripsi.",
        "",
    ])
    return "\n".join(lines)


def build_parser():
    ap = argparse.ArgumentParser(
        description="Buat kerangka SKILL.md baru yang siap lolos lint_skill.py.")
    ap.add_argument("name", help="nama skill (huruf kecil, angka, tanda hubung, maks 64 karakter)")
    ap.add_argument("--out", default=".", help="direktori induk tempat folder skill dibuat (default: .)")
    ap.add_argument("--trigger", required=True,
                    help="pemicu singkat (otomatis diawali 'Use when ' bila belum ada)")
    ap.add_argument("--summary", default="",
                    help="ringkasan perilaku satu baris setelah pemicu (opsional)")
    ap.add_argument("--umbrella", action="store_true",
                    help="gunakan template skill payung dengan tabel Rute")
    ap.add_argument("--ref", action="append", default=[], metavar="FILE",
                    help="tambahkan file di references/ (boleh diulang, mis. --ref rollback.md)")
    ap.add_argument("--force", action="store_true", help="timpa SKILL.md bila sudah ada")
    ap.add_argument("--dry-run", action="store_true", help="tampilkan pratinjau tanpa menulis ke disk")
    return ap


def main(argv=None):
    ls.force_utf8_output()
    args = build_parser().parse_args(argv)
    name = args.name.strip()
    if not ls.NAME_RE.match(name) or len(name) > ls.Config.max_name:
        print(f"Error: format 'name' salah: {name!r} (harus huruf kecil/angka/'-', maks 64 karakter)",
              file=sys.stderr)
        return 2

    try:
        refs = [_clean_ref_name(r) for r in args.ref]
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.umbrella and not refs:
        refs = ["sub-tugas-a.md", "sub-tugas-b.md"]

    # Dedup sambil menjaga urutan
    refs = list(dict.fromkeys(refs))

    out_root = Path(args.out)
    skill_dir = out_root / name
    skill_md = skill_dir / "SKILL.md"
    if skill_md.exists() and not args.force and not args.dry_run:
        print(f"Error: {skill_md} sudah ada (pakai --force untuk menimpa)", file=sys.stderr)
        return 2

    desc = _format_description(args.trigger, args.summary)
    if re.search(r"\s#(?:\s|$)", desc):
        print("Error: deskripsi tidak boleh memuat komentar '#' (di block scalar >- ia menjadi teks)",
              file=sys.stderr)
        return 2

    content = (render_umbrella_skill(name, desc, refs) if args.umbrella
               else render_standard_skill(name, desc, refs))

    if args.dry_run:
        print(content)
        findings = ls.lint_text(content, dir_name=name)
        bad = [f for f in findings if f.severity in ("ERROR", "WARN")]
        for f in findings:
            where = f" (baris {f.line})" if f.line else ""
            print(f"[{f.severity}] {f.rule}{where} {f.message}", file=sys.stderr)
        return 1 if bad else 0

    skill_dir.mkdir(parents=True, exist_ok=True)
    skill_md.write_text(content, encoding="utf-8")
    if refs:
        ref_dir = skill_dir / "references"
        ref_dir.mkdir(exist_ok=True)
        for ref in refs:
            ref_path = ref_dir / ref
            if not ref_path.exists() or args.force:
                ref_title = _title_from_name(ref[:-3])
                ref_path.write_text(f"# {ref_title}\n\n- Tulis detail prosedur untuk `{ref}`.\n",
                                    encoding="utf-8")

    findings = ls.lint_file(skill_md)
    bad = [f for f in findings if f.severity in ("ERROR", "WARN")]
    print(f"Dibuat: {skill_md}")
    if refs:
        print(f"Referensi: {', '.join(f'references/{r}' for r in refs)}")
    for f in findings:
        where = f" (baris {f.line})" if f.line else ""
        print(f"  [{f.severity}] {f.rule}{where} {f.message}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
