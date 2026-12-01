#!/usr/bin/env python3
"""Link portraits in this repo to the EDUText character directory.

Inputs
  portrait-links.json                      hand-kept map: PNG file -> edutext ID / status
  <edutext>/character-names_EN.txt         gentaron/edutext character directory (C001...)

Outputs
  characters.json   machine-readable manifest for consumers (edu etc.)
  COVERAGE.md       which EDUText characters have portraits, and which portraits have no ID

Usage
  python3 scripts/sync_edutext.py --edutext ../edutext          # regenerate outputs
  python3 scripts/sync_edutext.py --edutext ../edutext --check  # validate only, exit 1 on drift
  python3 scripts/sync_edutext.py --check --offline             # no edutext clone: files, statuses, IDs vs characters.json
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINKS = ROOT / "portrait-links.json"
MANIFEST = ROOT / "characters.json"
COVERAGE = ROOT / "COVERAGE.md"
RAW_BASE = "https://raw.githubusercontent.com/gentaron/image/main/"
STATUSES = {"linked", "needs-decision", "not-in-edutext", "creature"}
ROW = re.compile(r"^\| (C\d+) \|")
FORMAL = re.compile(r"^(C\d+)\s+Formal name:\s*(.*?)\s*/\s*(.*)$")


def parse_directory(path: Path) -> "OrderedDict[str, dict]":
    people: "OrderedDict[str, dict]" = OrderedDict()
    formal: dict[str, tuple[str, str]] = {}
    section = ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
        elif ROW.match(line):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            first, middle, familiar, last = (v if v != "—" else "" for v in c[2:6])
            people[c[0]] = {
                "id": c[0], "call": c[1], "first": first, "middle": middle,
                "familiar": familiar, "last": last, "settingStatus": c[6],
                "narrativeSource": c[7], "section": section,
            }
        else:
            m = FORMAL.match(line)
            if m:
                formal[m.group(1)] = (m.group(2), m.group(3))
    for cid, p in people.items():
        en, ja = formal.get(cid, (" ".join(x for x in (p["first"], p["middle"], p["last"]) if x), ""))
        p["formalEn"], p["formalJa"] = en, ja
    return people


def edutext_commit(repo: Path) -> str | None:
    try:
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True, text=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def validate(links: dict, people: dict | None) -> list[str]:
    """people=None (offline) skips checks that need the EDUText directory."""
    errors = []
    pngs = {p.name for p in ROOT.glob("*.png")}
    for f in sorted(pngs - links.keys()):
        errors.append(f"{f}: PNG has no entry in portrait-links.json")
    for f in sorted(links.keys() - pngs):
        errors.append(f"{f}: listed in portrait-links.json but the file does not exist")
    seen: dict[str, str] = {}
    for f, e in links.items():
        st, cid = e.get("status"), e.get("edutextId")
        if st not in STATUSES:
            errors.append(f"{f}: unknown status {st!r}")
        if st == "linked":
            if not isinstance(cid, str) or not re.fullmatch(r"C\d+", cid):
                errors.append(f"{f}: linked portraits need an edutextId like C001")
            elif people is not None and cid not in people:
                errors.append(f"{f}: {cid} is not in the EDUText directory")
            elif cid in seen:
                errors.append(f"{f}: {cid} is already linked to {seen[cid]}")
            else:
                seen[cid] = f
        elif cid is not None:
            errors.append(f"{f}: status {st} must have edutextId null")
        m = re.match(r"^(C\d+)[A-Z]", f)
        if m and m.group(1) != cid:
            errors.append(f"{f}: filename prefix {m.group(1)} does not match edutextId {cid}")
        lid = e.get("eduLocalId")
        if lid is not None and (st == "linked" or not re.fullmatch(r"W\d{4}", str(lid))):
            errors.append(f"{f}: eduLocalId must look like W0001 and is only for unlinked portraits")
        if st != "linked" and not e.get("note"):
            errors.append(f"{f}: unlinked portraits need a note")
    return errors


def build(links: dict, people: dict, source: dict) -> tuple[str, str]:
    portraits = []
    for f in sorted(links):
        e = links[f]
        p = people.get(e.get("edutextId") or "")
        item = {"file": f, "url": RAW_BASE + f, "status": e["status"], "edutextId": e.get("edutextId")}
        if e.get("eduLocalId"):
            item["eduLocalId"] = e["eduLocalId"]
        if p:
            item.update({"formalEn": p["formalEn"], "formalJa": p["formalJa"], "call": p["call"],
                         "familiar": p["familiar"], "section": p["section"]})
        if e.get("note"):
            item["note"] = e["note"]
        portraits.append(item)
    by_id = {x["edutextId"]: x["file"] for x in portraits if x["status"] == "linked"}
    status_count = Counter(x["status"] for x in portraits)
    manifest = {
        "source": source,
        "counts": {"portraits": len(portraits), **{k: status_count.get(k, 0) for k in sorted(STATUSES)},
                   "edutextCharacters": len(people), "edutextCharactersWithPortrait": len(by_id)},
        "byEdutextId": dict(sorted(by_id.items(), key=lambda kv: int(kv[0][1:]))),
        "portraits": portraits,
    }

    lines = [
        "# EDUText 名簿との対応状況",
        "",
        "`scripts/sync_edutext.py` が生成するファイル。手で編集しない（直すときは `portrait-links.json`）。",
        "",
        f"- 名簿: `gentaron/edutext/{source['file']}` @ `{(source.get('commit') or 'unknown')[:7]}`（{len(people)} 人）",
        f"- 画像: {len(portraits)} 枚 — 紐づけ済み {status_count['linked']} / 要判断 {status_count['needs-decision']}"
        f" / 名簿外の人物 {status_count['not-in-edutext']} / 敵・クリーチャー {status_count['creature']}",
        "",
        "## 区分ごとのカバー率",
        "",
        "| 区分 | 人数 | 画像あり |",
        "| --- | ---: | ---: |",
    ]
    sections: "OrderedDict[str, list[str]]" = OrderedDict()
    for cid, p in people.items():
        sections.setdefault(p["section"], []).append(cid)
    for sec, ids in sections.items():
        lines.append(f"| {sec} | {len(ids)} | {sum(1 for c in ids if c in by_id)} |")
    lines += ["", "## 名簿に ID がない画像", "", "| ファイル | 状態 | edu ローカルID | メモ |", "| --- | --- | --- | --- |"]
    for x in portraits:
        if x["status"] != "linked":
            lines.append(f"| {x['file']} | {x['status']} | {x.get('eduLocalId', '')} | {x.get('note', '')} |")
    lines += ["", "## 画像がない主要キャスト（E528 人口拡張を除く）", ""]
    missing = [cid for sec, ids in sections.items() if not sec.startswith("E528") for cid in ids if cid not in by_id]
    for cid in missing:
        p = people[cid]
        lines.append(f"- {cid} {p['formalEn']}（{p['call']}）")
    return json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--edutext", type=Path, default=ROOT.parent / "edutext", help="local clone of gentaron/edutext")
    ap.add_argument("--check", action="store_true", help="validate and compare with committed outputs; write nothing")
    ap.add_argument("--offline", action="store_true", help="with --check: run without the edutext clone")
    args = ap.parse_args()
    links = json.loads(LINKS.read_text(encoding="utf-8"))["portraits"]

    if args.offline:
        if not args.check:
            print("error: --offline only works with --check", file=sys.stderr)
            return 2
        errors = validate(links, None)
        committed = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {"portraits": []}
        keys = ("file", "status", "edutextId", "eduLocalId", "note")
        have = [{k: x.get(k) for k in keys} for x in committed["portraits"]]
        want = [{"file": f, **{k: links[f].get(k) for k in keys[1:]}} for f in sorted(links)]
        if have != want:
            errors.append("characters.json does not match portrait-links.json; run scripts/sync_edutext.py")
        for e in errors:
            print("error:", e, file=sys.stderr)
        if not errors:
            print(f"ok (offline): {len(links)} portraits match portrait-links.json and characters.json")
        return 1 if errors else 0

    names = args.edutext / "character-names_EN.txt"
    if not names.exists():
        print(f"error: {names} not found (clone gentaron/edutext and pass --edutext)", file=sys.stderr)
        return 2
    people = parse_directory(names)
    errors = validate(links, people)
    source = {"repo": "gentaron/edutext", "file": names.name, "commit": edutext_commit(args.edutext), "entries": len(people)}
    manifest, coverage = build(links, people, source)

    if args.check:
        for path, text in ((MANIFEST, manifest), (COVERAGE, coverage)):
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                errors.append(f"{path.name} is out of date; run scripts/sync_edutext.py")
    else:
        MANIFEST.write_text(manifest, encoding="utf-8")
        COVERAGE.write_text(coverage, encoding="utf-8")

    for e in errors:
        print("error:", e, file=sys.stderr)
    if not errors:
        print(f"ok: {len(links)} portraits, {sum(1 for e in links.values() if e['status'] == 'linked')} linked to EDUText IDs")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
