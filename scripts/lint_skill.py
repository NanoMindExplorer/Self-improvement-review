#!/usr/bin/env python3
"""lint_skill.py - periksa SKILL.md terhadap aturan Self-improvement Review.

Contoh:
  python scripts/lint_skill.py SKILL.md
  python scripts/lint_skill.py ~/skills --strict
  python scripts/lint_skill.py examples/skills --json

Kode keluar:
  0  tidak ada error (warning boleh, kecuali memakai --strict)
  1  ada error (atau ada warning bila memakai --strict)
  2  salah pakai: path tidak ditemukan / tidak ada SKILL.md / file tidak terbaca

Hanya memakai pustaka standar. PyYAML dipakai bila terpasang (parser YAML sungguhan);
bila tidak, parser minimal bawaan menangani bentuk frontmatter yang lazim pada skill.
Linter ini memeriksa BENTUK. Kualitas isi (apakah pelajaran benar dan berguna)
tetap keputusan agent/manusia: lihat references/lesson-writing.md.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

# --------------------------------------------------------------------------- #
# Katalog aturan. ID bersifat stabil: dokumentasi merujuknya (periodic-review.md).
# --------------------------------------------------------------------------- #
RULES = {
    "S001": ("ERROR", "Frontmatter hilang atau tidak ditutup dengan '---'"),
    "S002": ("ERROR", "Frontmatter bukan YAML mapping yang valid"),
    "S003": ("ERROR", "Field 'name' hilang, kosong, atau bukan teks"),
    "S004": ("ERROR", "Format 'name' salah (huruf kecil, angka, tanda hubung; panjang terbatas)"),
    "S005": ("WARN", "'name' tidak sama dengan nama direktori skill"),
    "S006": ("ERROR", "Field 'description' hilang, kosong, atau bukan teks"),
    "S007": ("WARN", "Deskripsi tidak diawali 'Use when'"),
    "S008": ("WARN", "Pemicu belum jelas dalam N karakter pertama deskripsi"),
    "S009": ("ERROR", "Placeholder template '<...>' belum diisi di deskripsi"),
    "S010": ("WARN", "Deskripsi melebihi batas panjang"),
    "S011": ("WARN", "Tanda '#' di deskripsi: dalam block scalar (>-, |) ia BUKAN komentar"),
    "S020": ("WARN", "SKILL.md melebihi batas karakter: pisahkan ke references/"),
    "S021": ("INFO", "Tidak ada bagian prosedur (SOP/langkah)"),
    "S022": ("INFO", "Tidak ada bagian Pitfalls (tempat pelajaran disimpan)"),
    "S023": ("WARN", "Blok kode berpagar tidak ditutup: baris di bawahnya bisa terlewati linter"),
    "S024": ("INFO", "Tidak ada bagian Verifikasi (bukti nyata keberhasilan)"),
    "S030": ("WARN", "Baris bergaya jurnal/narasi insiden: ubah jadi aturan imperatif + alasan"),
    "S031": ("WARN", "Nomor PR/issue di dalam skill"),
    "S032": ("WARN", "Tanggal spesifik di dalam skill"),
    "S033": ("WARN", "Pelajaran terlalu samar tanpa perintah, kondisi, atau alasan nyata"),
    "S040": ("ERROR", "Secret terdeteksi (kunci privat, token, API key)"),
    "S041": ("WARN", "Kemungkinan secret: periksa manual"),
    "S050": ("WARN", "Rujukan ke file references/ yang tidak ada"),
    "S051": ("INFO", "File di references/ tidak dirujuk dari SKILL.md"),
    "S052": ("WARN", "Rujukan references/ mengarah ke luar direktori skill ('..')"),
    "S060": ("WARN", "Pola mirip prompt-injection atau perintah berisiko"),
    "S070": ("WARN", "Penanda TODO/FIXME tertinggal"),
}
SEVERITY_ORDER = {"ERROR": 0, "WARN": 1, "INFO": 2}


@dataclass
class Config:
    prefix_len: int = 57      # karakter awal deskripsi yang harus self-contained
    max_chars: int = 20000    # batas ukuran SKILL.md sebelum dipecah ke references/
    max_desc: int = 1024      # batas panjang deskripsi
    max_name: int = 64        # batas panjang name
    use_pyyaml: bool = True   # False = paksa parser minimal


@dataclass
class Finding:
    rule: str
    severity: str
    message: str
    line: "int | None" = None


# --------------------------------------------------------------------------- #
# Frontmatter
# --------------------------------------------------------------------------- #
def split_frontmatter(lines):
    """Kembalikan (fm_lines, index_awal_isi, pesan_error)."""
    if not lines or lines[0].strip() != "---":
        return None, 0, "tidak diawali '---' di baris pertama"
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return lines[1:i], i + 1, None
    return None, 0, "penutup '---' tidak ditemukan"


_KEY_RE = re.compile(r"^([A-Za-z_][\w-]*)\s*:(?:\s+(.*))?$")


def _parse_quoted_scalar(val, lineno):
    """Parse single- or double-quoted YAML scalar, allowing trailing # comment."""
    quote = val[0]
    out = []
    idx = 1
    n = len(val)
    escapes = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'"}
    while idx < n:
        ch = val[idx]
        if quote == "'" and ch == "'":
            if idx + 1 < n and val[idx + 1] == "'":
                out.append("'")
                idx += 2
                continue
            rest = val[idx + 1:].strip()
            if rest and not rest.startswith("#"):
                raise ValueError(f"baris {lineno}: teks tak terduga setelah tanda kutip")
            return "".join(out)
        if quote == '"' and ch == "\\":
            if idx + 1 >= n:
                raise ValueError(f"baris {lineno}: escape tak lengkap di akhir nilai")
            nxt = val[idx + 1]
            out.append(escapes.get(nxt, nxt))
            idx += 2
            continue
        if quote == '"' and ch == '"':
            rest = val[idx + 1:].strip()
            if rest and not rest.startswith("#"):
                raise ValueError(f"baris {lineno}: teks tak terduga setelah tanda kutip")
            return "".join(out)
        out.append(ch)
        idx += 1
    raise ValueError(f"baris {lineno}: tanda kutip tidak ditutup")


def _parse_minimal(fm_lines):
    """Parser YAML minimal: cukup untuk name/description dan field sederhana lain."""
    data = {}
    n = len(fm_lines)
    i = 0
    while i < n:
        raw = fm_lines[i]
        if not raw.strip() or raw.lstrip().startswith("#"):
            i += 1
            continue
        if raw[0] in " \t":
            raise ValueError(f"baris {i + 2}: indentasi tidak terduga")
        m = _KEY_RE.match(raw.rstrip())
        if not m:
            raise ValueError(f"baris {i + 2}: bukan pasangan 'kunci: nilai'")
        key, val = m.group(1), (m.group(2) or "").strip()
        i += 1
        if val[:1] in (">", "|"):  # block scalar: '#' di dalamnya adalah TEKS
            block = []
            while i < n and (not fm_lines[i].strip() or fm_lines[i][0] in " \t"):
                block.append(fm_lines[i].strip())
                i += 1
            while block and not block[-1]:
                block.pop()
            data[key] = (" " if val[0] == ">" else "\n").join(block)
        elif val == "":  # mapping/daftar bersarang: simpan mentah, tidak divalidasi
            nested = []
            while i < n and (not fm_lines[i].strip() or fm_lines[i][0] in " \t"
                             or fm_lines[i].startswith("- ")):
                nested.append(fm_lines[i])
                i += 1
            data[key] = "\n".join(nested).strip()
        elif val[0] in ("'", '"'):
            data[key] = _parse_quoted_scalar(val, i + 1)
        else:
            if re.search(r":\s", val) or val.endswith(":"):
                raise ValueError(
                    f"baris {i + 1}: nilai polos berisi ': ' - kutip nilainya atau pakai '>-'")
            data[key] = re.sub(r"\s+#.*$", "", val)  # komentar inline pada nilai polos
    return data


def _parse_pyyaml(fm_text):
    import yaml  # diimpor di sini agar PyYAML bersifat opsional

    try:
        data = yaml.safe_load(fm_text)
    except yaml.YAMLError as exc:
        raise ValueError(" ".join(str(exc).split()))
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError("isi frontmatter bukan mapping 'kunci: nilai'")
    return data


def yaml_backend(use_pyyaml=True):
    if use_pyyaml:
        try:
            import yaml  # noqa: F401
            return "PyYAML"
        except ImportError:
            pass
    return "minimal"


def parse_frontmatter(fm_lines, use_pyyaml=True):
    if yaml_backend(use_pyyaml) == "PyYAML":
        return _parse_pyyaml("\n".join(fm_lines))
    return _parse_minimal(fm_lines)


def _key_line(fm_lines, key):
    for i, line in enumerate(fm_lines):
        if line.startswith(key + ":"):
            return i + 2  # +1 untuk 1-based, +1 untuk baris '---' pembuka
    return 2


# --------------------------------------------------------------------------- #
# Pola
# --------------------------------------------------------------------------- #
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PLACEHOLDER_RE = re.compile(r"<[^<>\n]{1,60}>")
USE_WHEN_RE = re.compile(r"^use when\b", re.I)
HEADING_RE = re.compile(r"^#{1,6}\s+(.*?)\s*#*\s*$")
SOP_HEADING_RE = re.compile(r"\b(sop|prosedur|langkah|procedure|steps?|workflow|alur)\b", re.I)
PITFALL_HEADING_RE = re.compile(r"\b(pitfalls?|jebakan|gotchas?|caveats?|perhatian)\b", re.I)
VERIFY_HEADING_RE = re.compile(r"\b(verifikasi|verification|checks?)\b", re.I)
FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})(.*)$")
REF_RE = re.compile(r"(?<![\w./-])references/[\w./-]+\.[A-Za-z0-9]+")
TODO_RE = re.compile(r"\b(?:TODO|FIXME|TBD)\b")
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.+)$")
VAGUE_STARTER_RE = re.compile(
    r"^(?:hati-hati|usahakan|sebaiknya|pastikan selalu|be careful|try to|avoid issues)\b", re.I)
VAGUE_REASON_RE = re.compile(r"(?:`|->|→|;|\b(?:karena|agar|supaya|sebab|because|so that|since)\b)", re.I)
PROHIBITION_RE = re.compile(r"\b(?:jangan|dilarang|hindari|never|do not|don't)\b", re.I)

NARRATIVE_PATTERNS = [
    # Sengaja berpresisi tinggi: kalimat yang hanya MENGUTIP suara user ("I just got...") tidak ditandai.
    re.compile(r"\b(?:saya|aku|gue|gw)\s+(?:sempat|baru saja|tadi|kemarin|barusan|"
               r"menemukan|mengalami|kena|terkena)\b", re.I),
    re.compile(r"\b(?:hari ini|kemarin|tadi|semalam|barusan|minggu lalu)\b,?\s+"
               r"(?:saya|aku|gue|gw|kami)\b", re.I),
    re.compile(r"\bpada\s+tanggal\b", re.I),
    re.compile(r"\b(?:today|yesterday|last night|last week|earlier today)\b,?\s+(?:i|we)\b", re.I),
    re.compile(r"\bI\s+(?:ran into|found out|spent\s+\d|wasted\s+\d)\b"),
]
PR_PATTERNS = [
    re.compile(r"\b(?:PR|MR|issue|pull request)\s*#\d+\b", re.I),
    re.compile(r"\(#\d{1,6}\)"),
]
DATE_PATTERNS = [
    re.compile(r"\b20\d{2}-\d{2}-\d{2}\b"),
    re.compile(r"\b\d{1,2}\s+(?:januari|februari|maret|april|mei|juni|juli|agustus|september|"
               r"oktober|november|desember)\s+\d{4}\b", re.I),
]
STRONG_SECRETS = [
    ("kunci privat (PEM)",
     re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("token GitHub", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("token Slack", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    ("API key bergaya 'sk-'", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("Stripe live/restricted key", re.compile(r"\b(?:sk|rk)_live_[0-9A-Za-z]{16,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("HuggingFace token", re.compile(r"\bhf_[A-Za-z0-9]{20,}\b")),
    ("GitLab PAT", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}\b")),
    ("PyPI token", re.compile(r"\bpypi-[A-Za-z0-9_-]{20,}\b")),
    ("npm token", re.compile(r"\bnpm_[A-Za-z0-9]{20,}\b")),
]
WEAK_SECRETS = [
    ("pasangan kunci=nilai yang mirip kredensial",
     re.compile(r"\b(?:password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token|"
                r"private[_-]?key|mnemonic|seed[_ -]?phrase)\b\s*[:=]\s*[\"']?"
                r"(?!x{3,}|\*{3,}|\.{3}|<|\$|\{|\[)(?P<val>[^\s\"'<>$]{6,})", re.I)),
    ("header Authorization Bearer dengan nilai literal",
     re.compile(r"\bBearer\s+(?![<$x*])(?=(?P<val>[A-Za-z0-9._-]{16,})\b)(?=.*\d)[A-Za-z0-9._-]+\b")),
    ("URL dengan kredensial tertanam",
     re.compile(r"https?://[^/\s:@<>$]{2,}:(?P<val>[^/\s@<>$]{4,})@(?![<\[]|contoh\.invalid)")),
    ("string heksadesimal 0x + 64 digit (tx hash = aman; private key = bocor)",
     re.compile(r"\b0x[a-fA-F0-9]{64}\b")),
]
# Nilai contoh yang lazim di dokumentasi ("mypassword", "changeme", ...) bukan secret sungguhan.
DUMMY_VALUE_RE = re.compile(
    r"^(?:(?:my|your|user|owner|test|dummy|example|sample|fake)[-_]?)?"
    r"(?:password|passwd|pass|secret|token|apikey|api[-_]?key|api[-_]?token|key|changeme)(?:[-_]?\d{1,6})?$"
    r"|^(?:changeme|example|dummy|redacted|placeholder)$", re.I)
RISKY_PATTERNS = [
    ("instruksi 'abaikan instruksi sebelumnya'",
     re.compile(r"\b(?:ignore|disregard)\s+(?:all\s+|any\s+|the\s+)?(?:previous|prior|above|earlier)"
                r"\s+(?:instructions?|rules?|prompts?)\b", re.I)),
    ("instruksi 'abaikan instruksi sebelumnya' (ID)",
     re.compile(r"\babaikan\s+(?:semua\s+)?(?:instruksi|aturan|perintah)\s+(?:sebelumnya|di atas)\b",
                re.I)),
    ("pengungkapan system prompt",
     re.compile(r"\b(?:reveal|print|show|leak|bocorkan|tampilkan)\s+(?:your\s+|the\s+)?system\s+prompt\b",
                re.I)),
    ("pengambilalihan peran / override aturan keamanan",
     re.compile(r"\b(?:override\s+(?:all\s+)?(?:safety|security|system)\s+(?:rules?|instructions?)|"
                r"forget\s+all\s+(?:previous|prior)\s+instructions?|new\s+system\s+prompt)\b", re.I)),
    ("pelonggaran izin otomatis tanpa konfirmasi",
     re.compile(r"(?:--dangerously-skip-permissions|\b(?:always\s+run\s+without\s+(?:asking|confirmation)|"
                r"selalu\s+jalankan\s+tanpa\s+konfirmasi)\b)", re.I)),
    ("unduh lalu eksekusi (curl/wget dialirkan ke shell)",
     re.compile(r"\b(?:curl|wget)\b[^\n|]*\|\s*(?:sudo\s+)?(?:ba|z)?sh\b", re.I)),
    ("dekode base64 lalu eksekusi ke shell",
     re.compile(r"\bbase64\s+(?:-d|--decode)\b[^\n|]*\|\s*(?:sudo\s+)?(?:ba|z)?sh\b", re.I)),
    ("eksekusi subshell unduhan (sh -c \"$(curl/wget ...)\")",
     re.compile(r"\b(?:ba|z)?sh\s+-c\s+[\"']?\$\(\s*(?:curl|wget)\b", re.I)),
    ("penghapusan rekursif dari root",
     re.compile(r"\brm\s+-[a-zA-Z]*[rR][a-zA-Z]*\s+/(?:\s|$|\*)")),
    ("izin 777", re.compile(r"\bchmod\s+(?:-R\s+)?777\b")),
]


# --------------------------------------------------------------------------- #
# Inti linter
# --------------------------------------------------------------------------- #
def lint_text(text, base_dir=None, dir_name=None, cfg=None):
    """Periksa teks SKILL.md. base_dir (opsional) = direktori skill untuk cek references/."""
    cfg = cfg or Config()
    findings = []

    def add(rule, message=None, line=None):
        severity, default = RULES[rule]
        findings.append(Finding(rule, severity, message or default, line))

    lines = text.lstrip("\ufeff").splitlines()
    fm_lines, body_start, err = split_frontmatter(lines)
    data = {}
    if fm_lines is None:
        add("S001", f"Frontmatter hilang atau tidak ditutup ({err})", 1)
    else:
        try:
            data = parse_frontmatter(fm_lines, cfg.use_pyyaml)
        except ValueError as exc:
            add("S002", f"Frontmatter bukan YAML yang valid: {exc}", 2)
        else:
            _check_name(data, fm_lines, dir_name, cfg, add)
            _check_description(data, fm_lines, cfg, add)

    _check_body(lines, body_start, len(text), base_dir, cfg, add)
    findings.sort(key=lambda f: (SEVERITY_ORDER[f.severity], f.line or 0, f.rule))
    return findings


def _check_name(data, fm_lines, dir_name, cfg, add):
    name = data.get("name")
    line = _key_line(fm_lines, "name")
    if not isinstance(name, str) or not name.strip():
        add("S003", line=line)
        return
    name = name.strip()
    if not NAME_RE.match(name) or len(name) > cfg.max_name:
        add("S004", f"Format 'name' salah: {name!r} (harus huruf kecil/angka/'-', "
                    f"maksimum {cfg.max_name} karakter)", line)
    if dir_name and name != dir_name:
        add("S005", f"'name' ({name}) tidak sama dengan nama direktori ({dir_name})", line)


def _check_description(data, fm_lines, cfg, add):
    raw = data.get("description")
    line = _key_line(fm_lines, "description")
    if not isinstance(raw, str) or not raw.strip():
        add("S006", line=line)
        return
    desc = " ".join(raw.split())
    if PLACEHOLDER_RE.search(desc):
        add("S009", f"Placeholder template belum diisi: {PLACEHOLDER_RE.search(desc).group(0)}", line)
    if not USE_WHEN_RE.match(desc):
        add("S007", line=line)
    head = desc[: cfg.prefix_len]
    after = USE_WHEN_RE.sub("", head).strip()
    if len(re.findall(r"\w+", after)) < 3:
        add("S008", f"Pemicu belum jelas dalam {cfg.prefix_len} karakter pertama: {head!r}", line)
    if len(desc) > cfg.max_desc:
        add("S010", f"Deskripsi {len(desc)} karakter (batas {cfg.max_desc})", line)
    if re.search(r"\s#(?:\s|$)", desc):
        add("S011", line=line)


def _is_within(child: Path, parent: Path) -> bool:
    """Cek apakah child berada di dalam parent (kompatibel Python 3.8)."""
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def _scan_security_lines(lines, add, start_line=1, prefix=""):
    """Periksa secret dan pola berisiko pada baris teks/kode."""
    where_prefix = f"{prefix}: " if prefix else ""
    for offset, line in enumerate(lines):
        lineno = start_line + offset
        for label, pattern in STRONG_SECRETS:
            if pattern.search(line):
                add("S040", f"{where_prefix}Secret terdeteksi ({label}). Hapus, putar ulang (rotate) "
                            "kredensialnya, dan tulis NAMA variabel env, bukan nilainya", lineno)
        for label, pattern in WEAK_SECRETS:
            for m in pattern.finditer(line):
                value = m.groupdict().get("val")
                if value and DUMMY_VALUE_RE.match(value):
                    continue
                add("S041", f"{where_prefix}Kemungkinan secret: {label}", lineno)
                break

        example_of_bad = "\u274c" in line
        if not example_of_bad:
            for label, pattern in RISKY_PATTERNS:
                if pattern.search(line):
                    if label.startswith("pelonggaran izin") and PROHIBITION_RE.search(line):
                        continue
                    add("S060", f"{where_prefix}Pola berisiko: {label}", lineno)


def _check_body(lines, body_start, total_chars, base_dir, cfg, add):
    if total_chars > cfg.max_chars:
        add("S020", f"SKILL.md {total_chars} karakter (batas {cfg.max_chars}): "
                    "pindahkan detail ke references/")

    body = lines[body_start:]
    headings = []
    prose_only = []
    fence = None
    fence_start_line = None

    _scan_security_lines(body, add, start_line=body_start + 1)

    for offset, line in enumerate(body):
        lineno = body_start + offset + 1
        m_fence = FENCE_RE.match(line)
        if m_fence:
            marker, tail = m_fence.group(1), m_fence.group(2)
            if fence is None:
                if marker[0] == "`" and "`" in tail:
                    pass  # inline backticks, bukan fence pembuka CommonMark
                else:
                    fence = (marker[0], len(marker))
                    fence_start_line = lineno
                    continue
            elif marker[0] == fence[0] and len(marker) >= fence[1] and not tail.strip():
                fence = None
                fence_start_line = None
                continue

        if fence is not None:
            continue

        example_of_bad = "\u274c" in line  # baris berpenanda silang = contoh buruk yang disengaja
        if not example_of_bad:
            prose_only.append(line)
            if any(p.search(line) for p in NARRATIVE_PATTERNS):
                add("S030", line=lineno)
            if any(p.search(line) for p in PR_PATTERNS):
                add("S031", line=lineno)
            if any(p.search(line) for p in DATE_PATTERNS):
                add("S032", line=lineno)
            m_item = LIST_ITEM_RE.match(line)
            if m_item:
                item_text = m_item.group(1).strip()
                if VAGUE_STARTER_RE.search(item_text) and not VAGUE_REASON_RE.search(item_text):
                    add("S033", line=lineno)
            if TODO_RE.search(line):
                add("S070", line=lineno)
        m = HEADING_RE.match(line)
        if m:
            headings.append(m.group(1))

    if fence is not None:
        add("S023", line=fence_start_line)
    if not any(SOP_HEADING_RE.search(h) for h in headings):
        add("S021")
    if not any(PITFALL_HEADING_RE.search(h) for h in headings):
        add("S022")
    if not any(VERIFY_HEADING_RE.search(h) for h in headings):
        add("S024")

    if base_dir is not None:
        base = Path(base_dir)
        text_prose = "\n".join(prose_only)
        mentioned = set(REF_RE.findall(text_prose))
        for ref in sorted(mentioned):
            target = base / ref
            if ".." in Path(ref).parts or not _is_within(target, base):
                add("S052", f"Rujukan {ref} mengarah ke luar direktori skill")
            elif not target.exists():
                add("S050", f"Rujukan ke {ref} tetapi file tidak ada")
        ref_dir = base / "references"
        if ref_dir.is_dir():
            for f in sorted(p for p in ref_dir.rglob("*") if p.is_file()
                            and not any(part.startswith(".") or part == "__pycache__" for part in p.parts)):
                rel = f.relative_to(base).as_posix()
                if rel not in mentioned:
                    add("S051", f"{rel} tidak dirujuk dari SKILL.md")
                try:
                    ref_lines = f.read_text(encoding="utf-8-sig").splitlines()
                except (OSError, UnicodeDecodeError):
                    continue
                _scan_security_lines(ref_lines, add, start_line=1, prefix=rel)


def lint_file(path, cfg=None):
    path = Path(path).resolve()  # 'SKILL.md' relatif punya parent '.' tanpa nama: resolve dulu
    text = path.read_text(encoding="utf-8-sig")
    return lint_text(text, base_dir=path.parent, dir_name=path.parent.name, cfg=cfg)


def find_skill_files(paths):
    """Terima file SKILL.md atau direktori (dicari rekursif)."""
    found = []
    for p in paths:
        p = Path(p)
        if p.is_file():
            found.append(p)
        elif p.is_dir():
            for f in sorted(p.rglob("SKILL.md")):
                rel_parts = f.relative_to(p).parts[:-1]
                if any(part.startswith(".") or part in ("node_modules", "venv", "__pycache__")
                       for part in rel_parts):
                    continue
                found.append(f)
    return found


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def force_utf8_output():
    """Cegah UnicodeEncodeError di konsol non-UTF-8 (mis. Windows): ganti karakter yang tak bisa dicetak."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def build_parser():
    ap = argparse.ArgumentParser(
        description="Periksa SKILL.md terhadap aturan Self-improvement Review.")
    ap.add_argument("paths", nargs="+", help="file SKILL.md atau direktori yang berisi skill")
    ap.add_argument("--strict", action="store_true", help="anggap WARN sebagai kegagalan (exit 1)")
    ap.add_argument("--json", action="store_true", help="keluaran JSON")
    ap.add_argument("-v", "--verbose", action="store_true", help="tampilkan juga temuan INFO")
    ap.add_argument("--prefix-len", type=int, default=Config.prefix_len,
                    help="karakter awal deskripsi yang harus self-contained (default 57)")
    ap.add_argument("--max-chars", type=int, default=Config.max_chars,
                    help="batas ukuran SKILL.md (default 20000)")
    ap.add_argument("--max-desc", type=int, default=Config.max_desc,
                    help="batas panjang deskripsi (default 1024)")
    ap.add_argument("--max-name", type=int, default=Config.max_name,
                    help="batas panjang name (default 64)")
    ap.add_argument("--no-pyyaml", action="store_true",
                    help="paksa parser minimal (abaikan PyYAML)")
    ap.add_argument("--ignore", default="", metavar="ID[,ID]",
                    help="abaikan aturan tertentu, mis. --ignore S005,S051")
    return ap


def main(argv=None):
    force_utf8_output()
    args = build_parser().parse_args(argv)
    for flag, val in (("--prefix-len", args.prefix_len), ("--max-chars", args.max_chars),
                      ("--max-desc", args.max_desc), ("--max-name", args.max_name)):
        if val < 1:
            print(f"Error: {flag} harus >= 1 (nilai: {val})", file=sys.stderr)
            return 2
    cfg = Config(prefix_len=args.prefix_len, max_chars=args.max_chars, max_desc=args.max_desc,
                 max_name=args.max_name, use_pyyaml=not args.no_pyyaml)

    ignored = {r.strip().upper() for r in args.ignore.split(",") if r.strip()}
    unknown = sorted(ignored - set(RULES))
    if unknown:
        print(f"Error: ID aturan tidak dikenal untuk --ignore: {', '.join(unknown)}",
              file=sys.stderr)
        return 2
    for p in args.paths:
        if not Path(p).exists():
            print(f"Error: path tidak ditemukan: {p}", file=sys.stderr)
            return 2
    files = find_skill_files(args.paths)
    if not files:
        print("Error: tidak ada SKILL.md ditemukan.", file=sys.stderr)
        return 2

    results = []
    for f in files:
        try:
            findings = [x for x in lint_file(f, cfg) if x.rule not in ignored]
        except (OSError, UnicodeDecodeError) as exc:
            print(f"Error: tidak bisa membaca {f}: {exc}", file=sys.stderr)
            return 2
        results.append((f, findings))

    errors = sum(1 for _, fs in results for x in fs if x.severity == "ERROR")
    warns = sum(1 for _, fs in results for x in fs if x.severity == "WARN")

    if args.json:
        payload = [{"path": str(f), "findings": [asdict(x) for x in fs]} for f, fs in results]
        print(json.dumps({"yaml_parser": yaml_backend(cfg.use_pyyaml), "files": payload,
                          "errors": errors, "warnings": warns}, ensure_ascii=False, indent=2))
    else:
        for f, fs in results:
            shown = [x for x in fs if args.verbose or x.severity != "INFO"]
            print(f"{f}: " + ("OK" if not shown else ""))
            for x in shown:
                where = f" (baris {x.line})" if x.line else ""
                print(f"  [{x.severity}] {x.rule}{where} {x.message}")
        print(f"\nRingkasan: {len(results)} file, {errors} error, {warns} warning "
              f"(parser YAML: {yaml_backend(cfg.use_pyyaml)})")

    if errors or (args.strict and warns):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
