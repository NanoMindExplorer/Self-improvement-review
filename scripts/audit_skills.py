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
import subprocess
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass, field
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
    rules: dict = field(default_factory=dict)  # id aturan -> jumlah temuan (ERROR/WARN saja)
    ref_files: int = 0
    ref_chars: int = 0


def tokens(text):
    words = re.findall(r"[^\W_]+", text.lower())
    return {w for w in words if len(w) > 2 and w not in STOPWORDS}


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _git_mtime(path: Path):
    """Kembalikan timestamp commit git terakhir untuk path, atau None bila tidak tersedia."""
    try:
        res = subprocess.run(
            ["git", "-C", str(path.parent), "log", "-1", "--format=%ct", "--", path.name],
            capture_output=True, text=True, timeout=5, check=False,
        )
        if res.returncode == 0 and res.stdout.strip().isdigit():
            return int(res.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def scan(root, cfg, now, ignored=None, use_git_age=False):
    """Kumpulkan info setiap skill di bawah root. now = datetime pembanding umur."""
    ignored = ignored or set()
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
        findings = [x for x in ls.lint_text(text, base_dir=folder, dir_name=folder.name, cfg=cfg)
                    if x.rule not in ignored]
        ts = _git_mtime(f.resolve()) if use_git_age else None
        if ts is None:
            ts = f.stat().st_mtime
        age = max(0, int((now.timestamp() - ts) // 86400))

        ref_dir = folder / "references"
        ref_files = 0
        ref_chars = 0
        if ref_dir.is_dir():
            for rp in ref_dir.rglob("*"):
                if rp.is_file() and not any(part.startswith(".") or part == "__pycache__" for part in rp.parts):
                    ref_files += 1
                    try:
                        ref_chars += rp.stat().st_size
                    except OSError:
                        pass

        rules = {}
        for x in findings:
            if x.severity in ("ERROR", "WARN"):
                rules[x.rule] = rules.get(x.rule, 0) + 1

        skills.append(SkillInfo(
            name=name, path=str(f), chars=len(text), age_days=age, description=desc,
            preview=desc[: cfg.prefix_len],
            errors=sum(1 for x in findings if x.severity == "ERROR"),
            warnings=sum(1 for x in findings if x.severity == "WARN"),
            rules=rules,
            ref_files=ref_files,
            ref_chars=ref_chars,
        ))
    skills.sort(key=lambda s: s.path)
    return skills


def find_duplicate_names(skills):
    """Kelompokkan skill dengan 'name' identik di direktori berbeda."""
    by_name = defaultdict(list)
    for s in skills:
        by_name[s.name].append(s)
    return [(name, items) for name, items in sorted(by_name.items()) if len(items) > 1]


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


TRIGGER_RULES = {"S006", "S007", "S008", "S009", "S010", "S011"}
MAX_LIST = 15


def _bullets(items, limit=MAX_LIST):
    """Daftar butir Markdown dengan batas panjang agar laporan tetap terbaca."""
    if not items:
        return "- Tidak ada."
    shown = list(items[:limit])
    if len(items) > limit:
        shown.append(f"- ... dan {len(items) - limit} lainnya (lihat tabel di atas)")
    return "\n".join(shown)


def _rule_summary(rules, only=None, exclude=()):
    parts = [f"{rid} x{n}" if n > 1 else rid for rid, n in sorted(rules.items())
             if rid not in exclude and (only is None or rid in only)]
    return ", ".join(parts)


def build_report(root, skills, overlaps, duplicates, args, now):
    big = [s for s in skills if s.chars > args.max_chars]
    stale = [s for s in skills if s.age_days > args.stale_days]
    trigger = [s for s in skills if TRIGGER_RULES & set(s.rules)]
    other = [s for s in skills if set(s.rules) - TRIGGER_RULES - {"S020"}]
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
    w(f"| Skill | Karakter | Ref | Umur (hari) | Error | Warn | {args.prefix_len} karakter pertama |")
    w("|---|---:|---:|---:|---:|---:|---|")
    for s in skills:
        w(f"| {_cell(s.name)} | {s.chars} | {s.ref_files} | {s.age_days} | {s.errors} | {s.warnings} | "
          f"{_cell(s.preview)} |")
    w("")
    w("## Kandidat tindakan")
    w("")
    w(f"### 1. Terlalu besar (> {args.max_chars} karakter)")
    w("")
    w(_bullets([f"- `{s.name}`: {s.chars} karakter -> pindahkan detail ke `references/`"
                for s in big]))
    w("")
    w(f"### 2. Mungkin basi (tidak berubah > {args.stale_days} hari)")
    w("")
    w(_bullets([f"- `{s.name}`: {s.age_days} hari -> verifikasi langkahnya masih benar"
                for s in stale]))
    w("")
    w(f"### 3. Tumpang tindih (kemiripan >= {args.overlap})")
    w("")
    w(_bullets([f"- `{a.name}` <-> `{b.name}` (kemiripan {score}) -> pertimbangkan skill payung"
                for a, b, score in overlaps]))
    w("")
    w(f"### 4. Deskripsi pemicu perlu diperbaiki ({len(trigger)} skill)")
    w("")
    w(_bullets([f"- `{s.name}`: {_rule_summary(s.rules, only=TRIGGER_RULES)} -> awali dengan "
                f"`Use when` dan buat pemicunya jelas dalam {args.prefix_len} karakter pertama"
                for s in trigger]))
    if any("S007" in s.rules for s in trigger):
        w("")
        w("Catatan: `S007` mengikuti konvensi repo ini (deskripsi diawali `Use when`). "
          "Untuk kumpulan skill dengan gaya lain, abaikan dengan `--ignore S007`.")
    w("")
    w(f"### 5. Temuan lint lainnya ({len(other)} skill)")
    w("")
    w(_bullets([f"- `{s.name}`: "
                f"{_rule_summary(s.rules, exclude=TRIGGER_RULES | {'S020'})} "
                f"-> jalankan `python scripts/lint_skill.py {s.path}`"
                for s in other]))
    w("")
    w(f"### 6. Nama skill duplikat ({len(duplicates)} nama)")
    w("")
    w(_bullets([f"- `{name}` muncul {len(items)}x: {', '.join(f'`{x.path}`' for x in items)}"
                for name, items in duplicates]))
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
    ap.add_argument("--git-age", action="store_true",
                    help="gunakan waktu commit git terakhir untuk umur (fallback ke mtime)")
    ap.add_argument("--strict", action="store_true",
                    help="anggap warning lint atau nama duplikat sebagai kegagalan (exit 1)")
    ap.add_argument("--ignore", default="", metavar="ID[,ID]",
                    help="abaikan aturan lint tertentu, mis. --ignore S005,S051")
    ap.add_argument("--out", help="tulis laporan Markdown ke file ini")
    ap.add_argument("--json", action="store_true", help="keluaran JSON, bukan Markdown")
    ap.add_argument("--no-pyyaml", action="store_true", help="paksa parser YAML minimal")
    return ap


def main(argv=None):
    ls.force_utf8_output()
    args = build_parser().parse_args(argv)
    if args.stale_days < 0:
        print("Error: --stale-days harus >= 0", file=sys.stderr)
        return 2
    if not (0.0 <= args.overlap <= 1.0):
        print("Error: --overlap harus antara 0.0 dan 1.0", file=sys.stderr)
        return 2
    if args.max_chars < 1 or args.prefix_len < 1:
        print("Error: --max-chars dan --prefix-len harus >= 1", file=sys.stderr)
        return 2
    ignored = {r.strip().upper() for r in args.ignore.split(",") if r.strip()}
    unknown = sorted(ignored - set(ls.RULES))
    if unknown:
        print(f"Error: ID aturan tidak dikenal untuk --ignore: {', '.join(unknown)}", file=sys.stderr)
        return 2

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
    skills = scan(root, cfg, now, ignored=ignored, use_git_age=args.git_age)
    if not skills:
        print("Error: tidak ada SKILL.md ditemukan.", file=sys.stderr)
        return 2
    overlaps = find_overlaps(skills, args.overlap)
    duplicates = find_duplicate_names(skills)

    if args.json:
        output = json.dumps({
            "root": str(root),
            "skills": [asdict(s) for s in skills],
            "overlaps": [{"a": a.name, "b": b.name, "similarity": sc} for a, b, sc in overlaps],
            "duplicates": [{"name": name, "paths": [x.path for x in items]} for name, items in duplicates],
        }, ensure_ascii=False, indent=2)
    else:
        output = build_report(root, skills, overlaps, duplicates, args, now)

    if args.out:
        Path(args.out).write_text(output + "\n", encoding="utf-8")
        print(f"Laporan ditulis ke {args.out}")
    else:
        print(output)
    has_error = any(s.errors for s in skills)
    has_warn = any(s.warnings for s in skills) or bool(duplicates)
    return 1 if (has_error or (args.strict and has_warn)) else 0


if __name__ == "__main__":
    sys.exit(main())
