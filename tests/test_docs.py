"""Tes integritas dokumen repositori.

Memeriksa: tautan relatif dan anchor, tabel, blok kode, daftar, placeholder yang bisa hilang
sebagai HTML, konsistensi antar-dokumen (P1-P10, Gerbang Pelajaran, ID aturan lint), serta
bahwa SKILL.md dan contoh skill lolos linter milik repositori ini.

Jalankan dari akar repo:  python -m unittest discover -s tests -v
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import lint_skill as ls  # noqa: E402

MD_FILES = sorted(
    p for p in ROOT.rglob("*.md")
    if not any(part.startswith(".") for part in p.relative_to(ROOT).parts)
)

FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
CODE_SPAN_RE = re.compile(r"`[^`\n]*`")
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def read(path):
    return Path(path).read_text(encoding="utf-8")


def prose_lines(text):
    """Hasilkan (nomor_baris, isi) untuk baris di luar blok kode berpagar. Gagal bila tak tertutup."""
    out, fence = [], None
    for n, line in enumerate(text.splitlines(), start=1):
        m = FENCE_RE.match(line)
        if m:
            marker = m.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            continue
        if fence is None:
            out.append((n, line))
    if fence is not None:
        raise AssertionError("blok kode berpagar tidak ditutup")
    return out


def slugify(heading):
    """Meniru algoritma anchor GitHub untuk judul bagian."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = text.replace("`", "").strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def anchors_of(path):
    seen, result = {}, set()
    for _, line in prose_lines(read(path)):
        m = re.match(r"^#{1,6}\s+(.*?)\s*#*\s*$", line)
        if not m:
            continue
        base = slugify(m.group(1))
        count = seen.get(base, 0)
        seen[base] = count + 1
        result.add(base if count == 0 else f"{base}-{count}")
    return result


def section(text, heading_regex, level=2):
    """Ambil isi bagian dari judul yang cocok sampai judul sejajar berikutnya."""
    lines, out, inside = text.splitlines(), [], False
    marker = "#" * level + " "
    for line in lines:
        if line.startswith(marker):
            if inside:
                break
            inside = bool(re.search(heading_regex, line))
            continue
        if inside:
            out.append(line)
    return "\n".join(out)


class LinksAndStructure(unittest.TestCase):
    def test_there_are_markdown_files(self):
        names = {p.name for p in MD_FILES}
        for expected in ("README.md", "SKILL.md", "CHANGELOG.md", "commands.md", "principles.md"):
            self.assertIn(expected, names)

    def test_code_fences_are_balanced(self):
        for path in MD_FILES:
            with self.subTest(file=str(path.relative_to(ROOT))):
                prose_lines(read(path))  # melempar AssertionError bila tak seimbang

    def test_relative_links_and_anchors_resolve(self):
        problems = []
        for path in MD_FILES:
            for n, line in prose_lines(read(path)):
                for target in LINK_RE.findall(CODE_SPAN_RE.sub("", line)):
                    if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):  # http:, mailto:, dst.
                        continue
                    file_part, _, frag = target.partition("#")
                    dest = path if not file_part else (path.parent / file_part).resolve()
                    where = f"{path.relative_to(ROOT)}:{n}"
                    if not dest.exists():
                        problems.append(f"{where}: berkas tidak ada -> {target}")
                    elif frag and dest.is_file() and dest.suffix == ".md":
                        if frag not in anchors_of(dest):
                            problems.append(f"{where}: anchor tidak ada -> {target}")
        self.assertEqual(problems, [], "\n" + "\n".join(problems))

    def test_tables_are_well_formed(self):
        """Setiap baris satu tabel punya jumlah pipa tak ter-escape yang sama (seperti GitHub)."""
        problems = []
        for path in MD_FILES:
            block = []

            def flush():
                if block:
                    counts = {len(re.findall(r"(?<!\\)\|", row)) for _, row in block}
                    if len(counts) != 1:
                        problems.append(f"{path.relative_to(ROOT)}:{block[0][0]}: "
                                        f"jumlah kolom tidak konsisten {sorted(counts)}")
                    block.clear()

            for n, line in prose_lines(read(path)):
                if line.lstrip().startswith("|"):
                    block.append((n, line.strip()))
                else:
                    flush()
            flush()
        self.assertEqual(problems, [], "\n" + "\n".join(problems))

    def test_lists_are_preceded_by_a_blank_line(self):
        """Daftar yang menempel pada paragraf tidak dirender di sebagian renderer Markdown."""
        problems = []
        for path in MD_FILES:
            prev = ""
            for n, line in prose_lines(read(path)):
                if LIST_ITEM_RE.match(line) and prev.strip():
                    prev_is_ok = (LIST_ITEM_RE.match(prev) or prev.startswith((" ", "\t", "|", ">", "#"))
                                  or prev.strip() == "---")
                    if not prev_is_ok:
                        problems.append(f"{path.relative_to(ROOT)}:{n}: daftar tanpa baris kosong di atasnya")
                prev = line
        self.assertEqual(problems, [], "\n" + "\n".join(problems))

    def test_no_bare_angle_placeholders_outside_code(self):
        """<teks> di luar backtick dianggap tag HTML oleh GitHub dan hilang dari tampilan."""
        problems = []
        for path in MD_FILES:
            for n, line in prose_lines(read(path)):
                cleaned = CODE_SPAN_RE.sub("", line)
                for m in re.finditer(r"<[A-Za-z/][^>]*>", cleaned):
                    problems.append(f"{path.relative_to(ROOT)}:{n}: {m.group(0)}")
        self.assertEqual(problems, [], "\n" + "\n".join(problems))

    def test_readme_toc_lists_every_h2_section(self):
        readme = read(ROOT / "README.md")
        toc_targets = {t.split("#", 1)[1] for t in LINK_RE.findall(readme) if t.startswith("#")}
        h2 = [slugify(m.group(1)) for _, ln in prose_lines(readme)
              if (m := re.match(r"^##\s+(.*?)\s*$", ln))]
        missing = [s for s in h2 if s not in toc_targets and s != "daftar-isi"]
        self.assertEqual(missing, [])

    def test_readme_mentions_every_reference_example_and_script(self):
        readme = read(ROOT / "README.md")
        expected = [p.relative_to(ROOT).as_posix() for p in (ROOT / "references").glob("*.md")]
        expected += [p.relative_to(ROOT).as_posix() for p in (ROOT / "scripts").glob("*.py")]
        expected += ["examples/worked-example.md", "examples/skills/"]
        missing = [e for e in expected if e not in readme and Path(e).name not in readme]
        self.assertEqual(missing, [])


class Consistency(unittest.TestCase):
    def test_principles_p1_to_p10_exist_in_order(self):
        text = read(ROOT / "references" / "principles.md")
        ids = [int(m.group(1)) for m in re.finditer(r"^## P(\d+)\. ", text, re.M)]
        self.assertEqual(ids, list(range(1, 11)))

    def test_ten_principles_listed_in_readme_and_skill(self):
        readme_section = section(read(ROOT / "README.md"), r"5\. Prinsip Universal")
        skill_section = section(read(ROOT / "SKILL.md"), r"Prinsip inti")
        for label, body in (("README", readme_section), ("SKILL", skill_section)):
            with self.subTest(doc=label):
                items = re.findall(r"^\d+\. \*\*", body, re.M)
                self.assertEqual(len(items), 10)

    def test_lesson_gate_questions_are_in_every_doc_that_summarizes_them(self):
        questions = ("Berulang?", "Terbukti?", "Imperatif?", "Tempat benar?", "Aman?")
        for rel in ("README.md", "SKILL.md", "references/lesson-writing.md"):
            text = read(ROOT / rel)
            for q in questions:
                with self.subTest(doc=rel, question=q):
                    self.assertIn(q, text)

    def test_lint_rule_ids_documented_exactly(self):
        doc = read(ROOT / "references" / "periodic-review.md")
        documented = set(re.findall(r"`(S\d{3})`", doc))
        self.assertEqual(documented, set(ls.RULES))

    def test_skill_md_references_all_reference_files(self):
        text = read(ROOT / "SKILL.md")
        for f in (ROOT / "references").glob("*.md"):
            with self.subTest(file=f.name):
                self.assertIn(f"references/{f.name}", text)

    def test_original_content_survived(self):
        """Pagar regresi: frasa kunci dari panduan versi awal masih ada."""
        readme = read(ROOT / "README.md")
        for phrase in ("skill = procedural memory", "Reload sebelum patch", "hard-timeout",
                       "Error dua kali = gali akar masalah", "Jangan pernah mengarang hasil",
                       "Simpan resep recovery", "Rate-limit & quota adalah kondisi normal",
                       "forceAck(id, enclaveKey)", "expireForceOpen(id)",
                       "load → kerja → pelajaran → patch"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, readme)
        commands = read(ROOT / "references" / "commands.md")
        for phrase in ("skills_list()", "skill_view(name)", "write_file", "atomik", "rollback"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, commands)


class RepoSkillsPassTheirOwnLinter(unittest.TestCase):
    def test_root_skill_md_is_clean_under_strict_rules(self):
        findings = ls.lint_file(ROOT / "SKILL.md")
        # nama direktori akar repo boleh berbeda dari 'name' (S005); selebihnya harus bersih
        bad = [f for f in findings if f.severity in ("ERROR", "WARN") and f.rule != "S005"]
        self.assertEqual(bad, [], [f"{f.rule}: {f.message}" for f in bad])
        info = [f for f in findings if f.severity == "INFO"]
        self.assertEqual(info, [], [f"{f.rule}: {f.message}" for f in info])

    def test_root_skill_md_stays_under_size_limit(self):
        self.assertLess(len(read(ROOT / "SKILL.md")), ls.Config().max_chars)

    def test_example_skills_are_clean(self):
        files = ls.find_skill_files([ROOT / "examples" / "skills"])
        self.assertGreaterEqual(len(files), 2)
        for f in files:
            with self.subTest(skill=f.parent.name):
                bad = [x for x in ls.lint_file(f) if x.severity in ("ERROR", "WARN")]
                self.assertEqual(bad, [], [f"{x.rule}: {x.message}" for x in bad])

    def test_skill_name_matches_what_install_instructions_say(self):
        text = read(ROOT / "SKILL.md")
        self.assertIn("name: self-improvement-review", text)
        self.assertIn('"name": "self-improvement-review"', read(ROOT / "README.md"))


if __name__ == "__main__":
    unittest.main()
