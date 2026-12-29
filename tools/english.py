"""Convert the two pinned upstream ESQs to go-quiz JSON files.

SPDX-License-Identifier: AGPL-3.0-only
"""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import tomllib

from bank import ROOT, load, require


def label_passages(bank, edition):
    """Keep a complete cloze, reading passage or Part B exercise together."""
    titles = {}
    for line in (ROOT / "english/passages.tsv").read_text("utf8").splitlines():
        book, year, *names = line.split("\t")
        if book == edition:
            require(year not in titles and len(names) == (5 if year == "2002" else 6)
                    and all(names), f"篇目表有误 {book} {year}")
            titles[year] = names
    units = {"完型填空": "完形填空", **{f"阅读 Text {i}": f"阅读理解 {i}" for i in range(1, 5)},
             "阅读 Part B": "Part B"}
    for q in bank["questions"]:
        year, unit = q["paper"][:4], q["unit"]
        title = titles[year][list(units).index(unit)]
        q["section"] = f"{year} · {units[unit]} · {title}"
    require(len({q["section"] for q in bank["questions"]}) == sum(map(len, titles.values())),
            "篇目表和题库不匹配")


def prepare(quiz, files):
    root = ROOT / "english"
    catalog = tomllib.loads((root / "sources.toml").read_text("utf8"))
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        for entry in catalog["books"]:
            name = entry["file"]
            source = files / name if files else temp / name
            if not files:
                url = f"https://raw.githubusercontent.com/{catalog['repository']}/main/frontend/public/{name}"
                subprocess.run(["curl", "-fsSL", "--max-time", "90", "-o", source, url], check=True)
            require(hashlib.sha256(source.read_bytes()).hexdigest() == entry["sha256"],
                    f"{name} 已变化，请先核实新版出处及许可")
            db = temp / (entry["folder"] + ".db")
            subprocess.run([quiz, "-db", db, "-import", source], check=True)
            con = sqlite3.connect(db)
            try:
                (raw,), = con.execute("select body from banks").fetchall()
            finally:
                con.close()
            bank = json.loads(raw)
            folder = ROOT / ("english-" + entry["folder"])
            bank["title"] = entry["title"] + "真题"
            bank["source"] += f" · https://github.com/{catalog['repository']}/blob/main/frontend/public/{name}"
            license_text = (root / "ESQ-LICENSE.txt").read_text("utf8").strip()
            require(license_text.startswith(bank["license"].strip()), "上游许可已变更")
            bank["license"] = license_text
            # A name-only tag has a compact, semantically identical string representation.
            for question in bank["questions"]:
                if question.get("tags"):
                    question["tags"] = [
                        tag["name"] if isinstance(tag, dict) and set(tag) == {"name"} else tag
                        for tag in question["tags"]
                    ]
            label_passages(bank, entry["folder"])
            path = ROOT / ".quiz-work" / "esq" / (bank["id"] + ".json")
            path.parent.mkdir(parents=True, exist_ok=True)
            stage = temp / entry["folder"]
            stage.mkdir()
            (stage / "LICENSE").write_text(license_text, "utf8")
            for filename in ("README.md", "info.toml"):
                (stage / filename).write_bytes((folder / filename).read_bytes())
            target = stage / path.name
            target.write_text(json.dumps(bank, ensure_ascii=False, separators=(",", ":")), "utf8")
            report = load(target)
            sources = {q.get("ocrSource") for q in bank["questions"]}
            require(None not in sources and report["count"] == entry["count"] and
                    report["papers"] == len(sources) == entry["papers"],
                    "题量、卷数或资料出处与上游索引不符，请检查知晴版本")
            if path.exists() and json.loads(path.read_bytes()) != bank:
                raise ValueError(f"本地副本已有改动，请先备份 {path}")
            if not path.exists():
                with path.open("xb") as out:
                    out.write(target.read_bytes())
            print(path, report["count"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("quiz", type=Path, help="知晴程序路径")
    parser.add_argument("--files", type=Path, help="已有两个 ESQ 文件的目录，可离线转换")
    args = parser.parse_args()
    prepare(args.quiz.resolve(), args.files)
