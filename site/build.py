"""Build an independent practice page per bank, plus a lightweight directory."""

from html import escape
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))
from bank import CONFIG, EXAM, scan  # noqa: E402
from starter import starter  # noqa: E402

REPO = "https://github.com/guohuiyuan/go-quiz-banks"
APP = "https://github.com/guohuiyuan/go-quiz"
CATEGORIES = ("公考", "考研", "初中", "高中", "小学")
SCHOOL = ("语文", "数学", "英语", *CONFIG["subjects"].values())
SUBJECTS = {
    "公考": ("行测", "申论", "面试", "公共基础知识"),
    "考研": (
        "英语一",
        "英语二",
        "英语统考",
        "数学一",
        "数学二",
        "数学三",
        "思想政治理论",
        "计算机408",
        "计算机复试",
    ),
}


def classify(item):
    category = {"公务员考试": "公考", "考研英语": "考研"}.get(
        item["category"], item["category"]
    )
    if item["id"] == "hit-cs-retest":
        return "考研", ["计算机复试"]
    if item.get("subcategories"):
        return category, item["subcategories"]
    # Older school and combined banks use the subject in the title or section prefix.
    groups = {s.split(" · ", 1)[0] for s in item["sections"]}
    names = SUBJECTS.get(category, SCHOOL)
    matches = [s for s in dict.fromkeys(names) if s in item["title"] or s in groups]
    return category, matches or ["综合"]


def card(item, root):
    title, source, summary = (escape(item[k]) for k in ("title", "source", "summary"))
    category, subjects = classify(item)
    label = escape(category + " · " + "、".join(subjects))
    keywords = [category + s for s in subjects]
    if category == "公考":
        keywords.append("公务员考试")
    if item["id"] == "hit-cs-retest":
        keywords.append("大学计算机")
    cloud = item.get("quark")
    if item["id"] in ("kaoyan-en1", "kaoyan-en2"):
        keywords.extend(["作文", "写作", "翻译", "七选五", "新题型", "Part B"])
    link = cloud or "../practice/" + item["id"] + "/"
    if cloud:
        credit = "下载后在知晴中选择「本地文件」导入，请遵守题库内的来源与许可。"
        actions = (f'<a class="go" href="{cloud}">夸克下载 ↗</a>'
                   f'<button class="passcode" value="{item["code"]}" title="复制提取码">提取码 {item["code"]}</button>')
    else:
        branch = "pages-english" if item["id"] in ("kaoyan-en1", "kaoyan-en2") else "main"
        path = item["path"]
        file = f"{path.parent.name}/{path.name}"
        raw = f"https://raw.githubusercontent.com/guohuiyuan/go-quiz-banks/{branch}/{file}"
        credit = f'{source} · <a href="{REPO}/blob/{branch}/{path.parent.name}/LICENSE">查看题库许可</a>'
        actions = (f'<a class="go" href="{link}">开始练习 <span>→</span></a>'
                   f'<a href="{raw}">下载 {path.suffix[1:].upper()}</a>')
    unique = item["unique"]
    a, b = item["bins"]
    parts = [a, b - a, unique - b]
    segments = "".join(f'<i style="flex:{n}"></i>' for n in parts)
    keys = "".join(
        f"<span>{k} <b>{n:,}</b></span>"
        for k, n in zip(("≤1700", "1701–2000", ">2000"), parts)
    )
    is_exam = item["id"] == EXAM or (
        category == "考研" and item["id"] != "hit-cs-retest"
    )
    unit = "套试卷" if is_exam else "个来源分组"
    if cloud:
        unit = "组试卷或练习"
    paper = f" · {item['papers']} {unit}" if item["papers"] else ""
    count = f" · {item['count']:,} 题次" if unique != item["count"] else ""
    sources = escape(" ".join(item.get("sources", [])))
    sections = escape(" / ".join(item["sections"]))
    return f'''<article data-category="{escape(category)}" data-subjects="{escape(json.dumps(subjects, ensure_ascii=False))}"
      data-search="{title} {escape(" ".join(keywords))} {sections} {sources} {summary} {source} {item["id"]}">
      <div class="intro">
        <div class="cover" aria-hidden="true"><span>{title[:8]}</span></div>
        <div><small>{label}</small><h2><a href="{link}">{title}</a></h2>
        <strong>{unique:,} 题{count}{paper}</strong>
        <p>{summary}</p></div>
      </div>
      <div class="distribution">
        <div class="label">难度分布 <span>{item["low"]}–{item["high"]} 分</span></div>
        <div class="bar">{segments}</div><div class="keys">{keys}</div>
      </div>
      <details><summary>简介、章节、来源与许可</summary><p>{sections}</p>
      <p>{credit}</p></details>
      <div class="actions">{actions}</div>
    </article>'''


def directory(root, items, out):
    dest = out / "catalog"
    dest.mkdir()
    cats = [
        *CATEGORIES,
        *sorted({classify(i)[0] for i in items}.difference(CATEGORIES)),
    ]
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
    # Serve the same shelf at the project root without loading any bank data.
    (out / "index.html").write_text(
        content.replace("<head>", '<head>\n  <base href="./catalog/">', 1), "utf8"
    )
    for filename in ("catalog.css", "catalog.js"):
        shutil.copyfile(BASE / "site" / filename, dest / filename)


def player(exe, temp, item, out):
    slug = item["id"]
    source = item["path"]
    official = slug == EXAM
    dest = out / "practice" / slug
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
    catalog = "../../"
    anchor = '<div class="tools">'
    if anchor not in text:
        raise ValueError("未找到题库导航位置")
    text = text.replace(
        anchor,
        anchor
        + f'<a href="{catalog}" style="font-weight:700;color:white;background:var(--action);border-radius:12px;text-decoration:none;white-space:nowrap;padding:8px 12px;font-size:15px">全部题库</a>',
    )
    text = text.replace(
        "<footer>知晴",
        f'<footer><a href="{REPO}">下载题库</a>　·　<a href="{APP}">知晴源码</a>　·　<a href="./{license_file}">题库原许可</a><br>知晴',
    )
    js.write_text(text, encoding="utf8")


ENGLISH = {
    "esq-0e3c23eb01a6d00cde898de1": "kaoyan-en1",
    "esq-a6de3009b6fe1283f0825854": "kaoyan-en2",
}


def cloud_catalog(root):
    # Publish metadata only. Keep the passcode and download URL in the README.
    readme = (root / "README.md").read_text("utf8")
    pattern = (r"\| ([\d,]+) \| \[夸克下载\]\((https://pan\.quark\.cn/s/[a-zA-Z0-9]+\?pwd=([a-zA-Z0-9]{4}))\)"
               r" \| `\3` \| <!-- bank:(kaoyan-[a-z0-9]+) -->")
    links = {key: (int(n.replace(",", "")), url, code) for n, url, code, key in re.findall(pattern, readme)}
    for line in (root / "site/subjects.jsonl").read_text("utf8").splitlines():
        item = json.loads(line)
        total, url, code = links[item["id"]]
        if total != item["count"]:
            raise ValueError("请更新分科题量 " + item["id"])
        topics = "、".join(item["sections"][:3])
        item.update(unique=total, category="考研", subcategories=[item["subject"]],
                    summary=f'{item["years"]} 年 · {topics}等。', source="夸克网盘",
                    quark=url, code=code)
        yield item


def build(root, app, out, english):
    items = sorted(scan(root), key=lambda item: item["id"] != EXAM)
    exams = scan(english)
    if {i["id"] for i in exams} != set(ENGLISH.values()):
        raise ValueError("英语分科包不完整")
    items[1:1] = exams
    out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        exe = temp / "quiz.exe"
        subprocess.run(
            ["go", "build", "-tags", "server", "-o", exe, "."], cwd=app, check=True
        )
        for item in items:
            player(exe, temp, item, out)
    for asset in ("logo.png", "spring.png", "favicon.ico"):
        shutil.copyfile(app / "web" / asset, out / asset)
    for old, new in ENGLISH.items():
        dest = out / "practice" / old
        dest.mkdir()
        url = f"../{new}/"
        (dest / "index.html").write_text(
            f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={url}">'
            f'<title>新版英语题库</title><a href="{url}">打开新版英语题库</a>', "utf8"
        )
    items.extend(cloud_catalog(root))
    if len({i["id"] for i in items}) != len(items):
        raise ValueError("书架出现重复题库")
    directory(root, items, out)
    if list(out.rglob("*.zip")):
        raise ValueError("Do not publish source archives")
    starter(out / "starter.zip")


if __name__ == "__main__":
    build(
        BASE,
        Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else BASE / ".player",
        Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else BASE / "public",
        Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else BASE / ".english",
    )
