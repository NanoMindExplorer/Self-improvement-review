#!/usr/bin/env python3
"""audit_skills.py - audit direktori skill (otomasi sebagian checklist review periodik).

Contoh:
  python scripts/audit_skills.py ~/skills
  python scripts/audit_skills.py ~/skills --stale-days 60 --overlap 0.35 --out audit.md
  python scripts/audit_skills.py examples/skills --json

Yang diotomasi (lihat README.md bagian 4):
  - Ukuran      : skill melebihi batas karakter -> pisahkan ke references/
  - Duplikasi   : pasangan skill dengan deskripsi/nama sangat mirip -> kandidat konsolidasi
  - Basi        : SKILL.md tidak berubah > N hari -> kandidat verifikasi ulang
  - Akurasi awal: ringkasan temuan lint_skill.py + pratinjau deskripsi pemicu
Yang TIDAK bisa diotomasi dan tetap manual: frekuensi pakai, kebocoran memori, verifikasi patch.

Catatan: "umur" memakai waktu modifikasi file (mtime). Setelah git clone/unzip mtime
mencerminkan waktu checkout, bukan waktu verifikasi terakhir; gunakan pada direktori skill
yang diedit langsung oleh agent.

Kode keluar: 0 = selesai; 1 = ada skill dengan error lint; 2 = salah pakai.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lint_skill as ls  # noqa: E402

STOPWORDS = {
    "use", "when", "the", "and", "for", "with", "that", "this", "from", "into", "then", "your",
    "dan", "atau", "yang", "untuk", "di", "ke", "dari", "dengan", "saat", "ketika", "pada",
    "ini", "itu", "bila", "jika", "lalu", "serta", "agar", "dalam", "oleh", "satu", "akan",
}


@dataclass
class SkillInfo:
    name: str
    path: str
    chars: int
    age_days: int
    description: str
    preview: str
    errors: int
    warnings: int


def tokens(text):
    words = re.findall(r"[^\W_]+", text.lower())
    return {w for w in words if len(w) > 2 and w not in STOPWORDS}


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def scan(root, cfg, now):
    """Kumpulkan info setiap skill di bawah root. now = datetime pembanding umur."""
    skills = []
    for f in ls.find_skill_files([root]):
        text = f.read_text(encoding="utf-8-sig")
        lines = text.lstrip("\ufeff").splitlines()
        fm_lines, _, _ = ls.split_frontmatter(lines)
        data = {}
        if fm_lines is not None:
            try:
                data = ls.parse_frontmatter(fm_lines, cfg.use_pyyaml)
            except ValueError:
                data = {}
        folder = f.resolve().parent  # resolve: root "." atau path relatif tetap punya nama direktori
        name = data.get("name") if isinstance(data.get("name"), str) and data.get("name") else folder.name
        desc = " ".join(str(data.get("description") or "").split())
        findings = ls.lint_text(text, base_dir=folder, dir_name=folder.name, cfg=cfg)
        age = max(0, int((now.timestamp() - f.stat().st_mtime) // 86400))
        skills.append(SkillInfo(
            name=name, path=str(f), chars=len(text), age_days=age, description=desc,
            preview=desc[: cfg.prefix_len],
            errors=sum(1 for x in findings if x.severity == "ERROR"),
            warnings=sum(1 for x in findings if x.severity == "WARN"),
        ))
    skills.sort(key=lambda s: s.path)
    return skills


def find_overlaps(skills, threshold):
    sets = {s.path: tokens(f"{s.name.replace('-', ' ')} {s.description}") for s in skills}
    pairs = []
    for a, b in combinations(skills, 2):
        score = jaccard(sets[a.path], sets[b.path])
        if score >= threshold:
            pairs.append((a, b, round(score, 2)))
    pairs.sort(key=lambda t: -t[2])
    return pairs


def _cell(text):
    return text.replace("|", "\\|").replace("\n", " ")


def build_report(root, skills, overlaps, args, now):
    big = [s for s in skills if s.chars > args.max_chars]
    stale = [s for s in skills if s.age_days > args.stale_days]
    bad_trigger = [s for s in skills
                   if not ls.USE_WHEN_RE.match(s.description) or s.errors]
    out = []
    w = out.append
    w("# Laporan Audit Skill")
    w("")
    w(f"- Direktori: `{root}`")
    w(f"- Dibuat: {now.strftime('%Y-%m-%d')}")
    w(f"- Jumlah skill: {len(skills)}")
    w(f"- Ambang: ukuran > {args.max_chars} karakter, basi > {args.stale_days} hari, "
      f"tumpang tindih >= {args.overlap}")
    w("")
    w("## Daftar skill")
    w("")
    w(f"| Skill | Karakter | Umur (hari) | Error | Warn | {args.prefix_len} karakter pertama |")
    w("|---|---:|---:|---:|---:|---|")
    for s in skills:
        w(f"| {_cell(s.name)} | {s.chars} | {s.age_days} | {s.errors} | {s.warnings} | "
          f"{_cell(s.preview)} |")
    w("")
    w("## Kandidat tindakan")
    w("")
    w(f"### 1. Terlalu besar (> {args.max_chars} karakter)")
    w("")
    w("\n".join(f"- `{s.name}`: {s.chars} karakter -> pindahkan detail ke `references/`" for s in big)
      or "- Tidak ada.")
    w("")
    w(f"### 2. Mungkin basi (tidak berubah > {args.stale_days} hari)")
    w("")
    w("\n".join(f"- `{s.name}`: {s.age_days} hari -> verifikasi langkahnya masih benar" for s in stale)
      or "- Tidak ada.")
    w("")
    w(f"### 3. Tumpang tindih (kemiripan >= {args.overlap})")
    w("")
    w("\n".join(f"- `{a.name}` <-> `{b.name}` (kemiripan {score}) -> pertimbangkan skill payung"
                for a, b, score in overlaps) or "- Tidak ada.")
    w("")
    w("### 4. Deskripsi pemicu atau isi bermasalah")
    w("")
    w("\n".join(f"- `{s.name}`: {s.errors} error, {s.warnings} warning "
                f"-> jalankan `python scripts/lint_skill.py {s.path}`"
                for s in bad_trigger) or "- Tidak ada.")
    w("")
    w("## Tetap perlu dicek manual")
    w("")
    w("- Frekuensi pakai: skill mana yang dimuat tiap sesi, dan apakah pemicunya akurat.")
    w("- Kebocoran memori: prosedur/pelajaran tugas yang nyasar ke memory global.")
    w("- Verifikasi: setelah setiap patch, baca ulang skill dan pastikan perubahan mendarat.")
    w("")
    return "\n".join(out)


def build_parser():
    ap = argparse.ArgumentParser(description="Audit direktori skill (checklist review periodik).")
    ap.add_argument("root", help="direktori yang berisi skill (dicari rekursif *SKILL.md*)")
    ap.add_argument("--stale-days", type=int, default=90, help="batas umur sebelum dianggap basi")
    ap.add_argument("--overlap", type=float, default=0.4, help="ambang kemiripan 0-1 (default 0.4)")
    ap.add_argument("--max-chars", type=int, default=ls.Config.max_chars)
    ap.add_argument("--prefix-len", type=int, default=ls.Config.prefix_len)
    ap.add_argument("--today", help="tanggal pembanding YYYY-MM-DD (default: sekarang)")
    ap.add_argument("--out", help="tulis laporan Markdown ke file ini")
    ap.add_argument("--json", action="store_true", help="keluaran JSON, bukan Markdown")
    ap.add_argument("--no-pyyaml", action="store_true", help="paksa parser YAML minimal")
    return ap


def main(argv=None):
    ls.force_utf8_output()
    args = build_parser().parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print(f"Error: bukan direktori: {args.root}", file=sys.stderr)
        return 2
    try:
        now = datetime.strptime(args.today, "%Y-%m-%d") if args.today else datetime.now()
    except ValueError:
        print("Error: --today harus berformat YYYY-MM-DD", file=sys.stderr)
        return 2
    cfg = ls.Config(prefix_len=args.prefix_len, max_chars=args.max_chars,
                    use_pyyaml=not args.no_pyyaml)
    skills = scan(root, cfg, now)
    if not skills:
        print("Error: tidak ada SKILL.md ditemukan.", file=sys.stderr)
        return 2
    overlaps = find_overlaps(skills, args.overlap)

    if args.json:
        output = json.dumps({
            "root": str(root),
            "skills": [asdict(s) for s in skills],
            "overlaps": [{"a": a.name, "b": b.name, "similarity": sc} for a, b, sc in overlaps],
        }, ensure_ascii=False, indent=2)
    else:
        output = build_report(root, skills, overlaps, args, now)

    if args.out:
        Path(args.out).write_text(output + "\n", encoding="utf-8")
        print(f"Laporan ditulis ke {args.out}")
    else:
        print(output)
    return 1 if any(s.errors for s in skills) else 0


if __name__ == "__main__":
    sys.exit(main())
