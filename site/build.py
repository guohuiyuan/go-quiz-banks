"""Build an independent practice page per bank, plus a lightweight directory."""

from html import escape
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))
from bank import EXAM, scan  # noqa: E402
from starter import starter  # noqa: E402

REPO = "https://github.com/guohuiyuan/go-quiz-banks"
APP = "https://github.com/guohuiyuan/go-quiz"


def card(item, root):
    title, source, category, summary = (
        escape(item[k]) for k in ("title", "source", "category", "summary")
    )
    path = item["path"].relative_to(root).as_posix()
    link = "../" if item["id"] == EXAM else "../practice/" + item["id"] + "/"
    unique = item["unique"]
    a, b = item["bins"]
    parts = [a, b - a, unique - b]
    segments = "".join(f'<i style="flex:{n}"></i>' for n in parts)
    keys = "".join(
        f"<span>{k} <b>{n:,}</b></span>"
        for k, n in zip(("≤1700", "1701–2000", ">2000"), parts)
    )
    paper = f" · {item['papers']} 套试卷" if item["papers"] else ""
    count = f" · {item['count']:,} 题次" if unique != item["count"] else ""
    sections = escape(" / ".join(item["sections"]))
    return f'''<article data-category="{category}" data-search="{title} {category} {sections} {summary} {source} {item["id"]}">
      <div class="intro">
        <div class="cover" aria-hidden="true"><span>{title[:6]}</span></div>
        <div><small>{category}</small><h2><a href="{link}">{title}</a></h2>
        <strong>{unique:,} 题{count}{paper}</strong>
        <p>{summary}</p></div>
      </div>
      <div class="distribution">
        <div class="label">难度分布 <span>{item["low"]}–{item["high"]} 分</span></div>
        <div class="bar">{segments}</div><div class="keys">{keys}</div>
      </div>
      <details><summary>章节、来源与许可</summary><p>{sections}</p>
      <p>{source} · <a href="{REPO}/blob/main/{item["path"].parent.name}/LICENSE">查看题库许可</a></p></details>
      <div class="actions"><a class="go" href="{link}">开始练习 <span>→</span></a>
      <a href="https://raw.githubusercontent.com/guohuiyuan/go-quiz-banks/main/{path}">下载 {item["path"].suffix[1:].upper()}</a></div>
    </article>'''


def directory(root, items, out):
    dest = out / "catalog"
    dest.mkdir()
    cats = sorted({i["category"] for i in items})
    chips = "".join(
        f'<button aria-pressed="false" value="{escape(c)}">{escape(c)}</button>'
        for c in cats
    )
    content = (BASE / "site/catalog.html").read_text("utf8")
    content = content.replace(
        "<!--counts-->",
        f"{len(items)} 本题库　/　{sum(i['unique'] for i in items):,} 道题",
    )
    content = content.replace("<!--filters-->", chips).replace(
        "<!--cards-->", "\n".join(card(i, root) for i in items)
    )
    (dest / "index.html").write_text(content, "utf8")
    for filename in ("catalog.css", "catalog.js"):
        shutil.copyfile(BASE / "site" / filename, dest / filename)


def player(exe, temp, item, out):
    slug = item["id"]
    source = item["path"]
    official = slug == EXAM
    dest = out if official else out / "practice" / slug
    dest.mkdir(parents=True, exist_ok=True)
    command = [exe, "-db", temp / "build.db", "-import", source]
    if official:
        command.append("-licensed")
    subprocess.run([*command, "-export", slug, "-out", temp], check=True)
    with ZipFile(temp / slug / "bilibili.zip") as pkg:
        if pkg.testzip() is not None or (
            official and b"ERRRC/xingcezhenti" not in pkg.read("bank.js")
        ):
            raise ValueError(f"Invalid export {slug}")
        pkg.extractall(dest)
    license_file = "LICENSE-ERRRC.txt" if official else "LICENSE-bank.txt"
    if official:
        with ZipFile(source) as z:
            (dest / license_file).write_bytes(z.read("LICENSE"))
    else:
        shutil.copyfile(source.parent / "LICENSE", dest / license_file)
    index = dest / "index.html"
    index.write_text(
        index.read_text("utf8").replace(
            "知晴 · Go Quiz", escape(item["title"]) + " · 知晴"
        ),
        encoding="utf8",
    )
    js = dest / "app.js"
    text = js.read_text("utf8").replace("initToy();", "")
    catalog = "./catalog/" if official else "../../catalog/"
    anchor = '<div class="tools">'
    if anchor not in text:
        raise ValueError("未找到题库导航位置")
    text = text.replace(
        anchor,
        anchor
        + f'<a href="{catalog}" style="font-weight:700;color:white;background:#20523f;border-radius:12px;text-decoration:none;white-space:nowrap;padding:8px 12px;font-size:15px">全部题库</a>',
        1,
    )
    text = text.replace(
        "<footer>知晴",
        f'<footer><a href="{REPO}">下载题库</a>　·　<a href="{APP}">知晴源码</a>　·　<a href="./{license_file}">题库原许可</a><br>知晴',
    )
    js.write_text(text, encoding="utf8")


def build(root, app, out):
    items = scan(root)
    out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        exe = temp / "quiz.exe"
        subprocess.run(
            ["go", "build", "-tags", "server", "-o", exe, "."], cwd=app, check=True
        )
        for item in items:
            player(exe, temp, item, out)
    if not any(i["id"] == EXAM for i in items):
        for asset in ("logo.png", "spring.png", "favicon.ico"):
            shutil.copyfile(app / "web" / asset, out / asset)
        (out / "index.html").write_text(
            '<meta charset="utf-8"><meta http-equiv="refresh" content="0;url=./catalog/"><a href="./catalog/">全部题库</a>',
            "utf8",
        )
    directory(root, items, out)
    if list(out.rglob("*.zip")):
        raise ValueError("Do not publish source archives")
    starter(out / "starter.zip")


if __name__ == "__main__":
    build(
        BASE,
        Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else BASE / ".player",
        Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else BASE / "public",
    )
