"""知晴题库 v1 · Python 3.11+，无需第三方库。"""

import argparse
import hashlib
from functools import lru_cache
import json
from pathlib import Path
import re
import sys
import tomllib
from zipfile import ZipFile, BadZipFile, ZIP_DEFLATED
from tempfile import TemporaryDirectory
import shutil

ROOT = Path(__file__).resolve().parents[1]
EXAM = "errrc-xingce"
MAX_BYTES = 64 << 20
ID = re.compile("[a-z][a-z0-9-]{1,47}")
KEY = re.compile("[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
FIELDS = {"id", "title", "source", "license", "questions"}
QUESTION = {"id", "section", "stem", "rating", "answer", "explanation"}
OPTIONAL = {
    "type",
    "tags",
    "blanks",
    "options",
    "material",
    "topic",
    "paper",
    "ocrSource",
    "points",
    "unit",
    "unitType",
    "topicId",
    "topicType",
}
KNOWLEDGE = ROOT / "knowledge"
CONFIG = tomllib.loads((KNOWLEDGE / "types.toml").read_text("utf8"))
TOPIC_TYPES = set(CONFIG["types"])
SUBJECTS = CONFIG["subjects"] | CONFIG["university"]["subjects"]


@lru_cache(maxsize=1)
def local_catalog():
    school = read_catalog("topics.jsonl", CONFIG["source"], CONFIG["subjects"])
    uni = CONFIG["university"]
    university = read_catalog("university.jsonl", uni, uni["subjects"])
    require(not school.keys() & university.keys(), "知识点目录间编号冲突")
    require(all(key.startswith("cnu_") for key in university), "大学目录编号无效")
    return school | university


def read_catalog(filename, source, subjects):
    raw = (KNOWLEDGE / filename).read_bytes().replace(b"\r\n", b"\n")
    require(
        hashlib.sha256(raw).hexdigest() == source["sha256"], f"{filename} 校验失败"
    )
    items = [json.loads(row) for row in raw.splitlines()]
    index = {t["id"]: t for t in items}
    require(len(items) == len(index) == source["count"], "目录编号重复或数量错误")
    require({t["type"] for t in items} == TOPIC_TYPES, "知识点类型与目录不匹配")
    require(
        {t["subject"] for t in items} == set(subjects), "学科与目录不匹配"
    )
    return index


def find_topics(query="", subject=None, grade=None, kind=None):
    for t in local_catalog().values():
        if subject and subject not in (t["subject"], SUBJECTS[t["subject"]]):
            continue
        if grade and grade != t["grade"]:
            continue
        if kind and kind not in (t["type"], CONFIG["types"][t["type"]]):
            continue
        if query.casefold() in " ".join([t["id"], t["name"], t["chapter"], t["domain"]]).casefold():
            yield t


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def fields(data, required, optional=()):
    require(isinstance(data, dict), "应为 JSON 对象")
    missing = required - data.keys()
    unknown = data.keys() - required - set(optional)
    require(not missing, f"缺少字段 {sorted(missing)}")
    require(not unknown, f"未知字段 {sorted(unknown)}")


CHOICE = {"single", "multiple", "boolean"}
WRITTEN = {
    "fill",
    "short",
    "solution",
    "calculation",
    "proof",
    "essay",
    "analysis",
    "translation",
    "drawing",
    "open",
}


def question_tags(q):
    tags = q.get("tags", [])
    require(isinstance(tags, list), "tags 应为数组")
    if {"topic", "topicId", "topicType"} & q.keys():
        require(not tags, "不能混用 tags 和旧知识点字段")
        if "topicId" in q or "topicType" in q:
            tags = [
                dict(id=q.get("topicId"), name=q.get("topic"), type=q.get("topicType"))
            ]
        elif q["topic"]:
            tags = [q["topic"]]
    return [dict(name=t) if isinstance(t, str) else t for t in tags]


def validate_tags(q, topics):
    seen = set()
    for t in question_tags(q):
        fields(t, {"name"}, {"id", "type"})
        name = t["name"]
        require(nonblank(name) and "[img:" not in name, "知识点名称无效")
        key = "name:" + name.strip()
        if "id" in t or "type" in t:
            key = t.get("id")
            require(
                nonblank(key)
                and KEY.fullmatch(key)
                and nonblank(t.get("type"))
                and t["type"] in TOPIC_TYPES,
                "知识点名称、编号和类型必须配套",
            )
            pair = (name, t["type"])
            if key in local_catalog():
                item = local_catalog()[key]
                require(
                    pair == (item["name"], item["type"]),
                    f"{key} 与本地知识点目录的名称或类型不一致",
                )
            require(
                topics.setdefault(key, pair) == pair, "同一知识点编号的名称或类型不一致"
            )
        require(key not in seen, "知识点重复")
        seen.add(key)


def validate_response(q):
    opts, answer, kind = (
        q.get("options", []),
        q["answer"],
        q.get("type", "single" if len(q["answer"]) == 1 else "multiple"),
    )
    require(isinstance(opts, list), "options 应为数组")
    require(kind == "fill" or "blanks" not in q, "仅填空题可设置 blanks")
    if kind in CHOICE:
        require(
            2 <= len(opts) <= 8 and all(map(nonblank, opts)),
            "options 需有 2–8 个非空选项",
        )
        require(kind != "boolean" or len(opts) == 2, "判断题需要两个选项")
        require((kind == "multiple") == (len(answer) > 1), "答案数量与题型不符")
        require(
            set(answer) <= set("ABCDEFGH"[: len(opts)])
            and answer == "".join(sorted(set(answer))),
            "answer 须为升序大写字母，不可重复",
        )
    else:
        require(kind in WRITTEN and not opts, "题型未知或非选择题带选项")
        if "blanks" in q:
            rows = q["blanks"]
            require(
                isinstance(rows, list)
                and rows
                and all(
                    isinstance(row, list)
                    and row
                    and all(nonblank(a) and "[img:" not in a for a in row)
                    for row in rows
                ),
                "blanks 需按空列出非空答案数组",
            )
    return opts


def validate(bank, exam=False, *, illustrated=False):
    fields(bank, FIELDS, {"paperIndex"} if exam else ())
    for key in FIELDS - {"questions"}:
        require(nonblank(bank[key]), f"{key} 不能为空")
    require(ID.fullmatch(bank["id"]), "题库 id 格式错误")
    if exam:
        require(
            bank["id"] == EXAM
            and bank["source"]
            == "ERRRC/xingcezhenti · https://github.com/ERRRC/xingcezhenti"
            and "ERRRC" in bank["license"],
            "行测来源或许可不完整",
        )
    else:
        require(
            bank["id"] != EXAM and "errrc" not in bank["source"].lower(),
            "行测专用标识，请使用原许可 ZIP",
        )
    questions = bank["questions"]
    require(isinstance(questions, list) and questions, "questions 应为非空数组")
    seen = set()
    ratings = {}
    images = set()
    topics = {}
    for i, q in enumerate(questions, 1):
        try:
            fields(q, QUESTION, OPTIONAL)
            for k in QUESTION - {"options", "rating"}:
                require(nonblank(q[k]), f"{k} 应为非空字符串")
            for k in OPTIONAL - {"options", "tags", "blanks", "points"}:
                require(isinstance(q.get(k, ""), str), f"{k} 应为字符串")
            if "ocrSource" in q:
                value = q["ocrSource"]
                require(nonblank(value) and len(value) <= 512, "ocrSource 须为 1–512 字的资料名")
            if "points" in q:
                value = q["points"]
                require(type(value) in (int, float) and 0 < value <= 1000, "题目分值无效")
            validate_tags(q, topics)
            key = q["id"]
            require(KEY.fullmatch(key) and key != "constructor", "题号格式错误")
            pair = (q.get("paper", ""), key)
            require(pair not in seen, f"同卷题号重复 {key}")
            seen.add(pair)
            rating = q["rating"]
            require(
                type(rating) is int and 800 <= rating <= 4000,
                "rating 必须是 800–4000 的整数",
            )
            require(
                ratings.setdefault(key, rating) == rating, f"题号 {key} 跨卷难度不一致"
            )
            opts = validate_response(q)
            for text in [q["stem"], q["explanation"], q.get("material", ""), *opts]:
                require(
                    exam or illustrated or "[img:" not in text,
                    "含图题库请用 pack 打包成 ZIP",
                )
                names = re.findall(r"\[img:([^\]]+)\]", text)
                require(len(names) == text.count("[img:"), "图片标记不完整")
                prefix = r"(题目图|公式图)" if exam else "images"
                for name in names:
                    require(
                        re.fullmatch(
                            prefix + r"/[A-Za-z0-9_-][A-Za-z0-9_.-]*\.(jpg|jpeg|png)",
                            name,
                        ),
                        "配图路径错误",
                    )
                    images.add(name)
            for key in ("id", "paper", "ocrSource", "section", "topic", "answer"):
                require("[img:" not in q.get(key, ""), "此字段不能使用配图")
        except ValueError as exc:
            raise ValueError(f"第 {i} 题 · {exc}") from exc
    if "paperIndex" in bank:
        check_paper_index(bank, images)
    return ratings, images


def check_paper_index(bank, images):
    parts = bank["paperIndex"]
    require(isinstance(parts, list) and parts, "原卷目录不能为空")
    questions = {q["id"]: q for q in bank["questions"]}
    require(len(questions) == len(bank["questions"]), "原卷目录要求题号唯一")
    seen, primary = set(), set()
    for part in parts:
        fields(part, {"paper", "ocrSource", "ids"}, {"materials"})
        paper, source, ids = part["paper"], part["ocrSource"], part["ids"]
        require(nonblank(paper) and nonblank(source) and len(source) <= 512
                and "[img:" not in source, "原卷出处无效")
        require(isinstance(ids, list) and ids, "原卷题号无效")
        for key in ids:
            require(nonblank(key) and key in questions and (paper, key) not in seen,
                    "原卷引用了未知或重复的题号")
            seen.add((paper, key))
            q = questions[key]
            if q.get("paper") == paper and q.get("ocrSource") == source:
                primary.add(key)
        materials = part.get("materials", {})
        require(isinstance(materials, dict) and materials.keys() <= set(ids), "原卷材料题号无效")
        for value in materials.values():
            require(isinstance(value, str), "原卷材料无效")
            names = re.findall(r"\[img:([^\]]+)\]", value)
            require(len(names) == value.count("[img:") and set(names) <= images,
                    "原卷材料配图无效")
    require(primary == questions.keys() and len(seen) <= 100000, "原卷目录不完整或过大")


def check_picture(name, raw):
    # Keep the text-bank tools dependency-free. Go verifies every image again on import.
    require(0 < len(raw) <= 8 << 20, "配图大小超限")
    if name.endswith(".png"):
        require(
            raw.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
            and raw.endswith(b"IEND\xaeB\x60\x82"),
            f"PNG 格式错误 {name}",
        )
        width = int.from_bytes(raw[16:20], "big")
        height = int.from_bytes(raw[20:24], "big")
    else:
        require(
            raw.startswith(b"\xff\xd8") and raw.endswith(b"\xff\xd9"),
            f"JPEG 格式错误 {name}",
        )
        pos = 2
        width = height = 0
        while pos + 9 <= len(raw) and raw[pos] == 255:
            code = raw[pos + 1]
            if code == 255:
                pos += 1
                continue
            size = int.from_bytes(raw[pos + 2 : pos + 4], "big")
            if size < 2 or pos + 2 + size > len(raw) or code == 218:
                break
            if code in {192, 193, 194} and size >= 8:
                height = int.from_bytes(raw[pos + 5 : pos + 7], "big")
                width = int.from_bytes(raw[pos + 7 : pos + 9], "big")
                break
            pos += 2 + size
    require(
        width > 0 and height > 0 and width * height <= 16_000_000,
        f"图片尺寸无效或超过 1600 万像素 {name}",
    )


def pack(source, root):
    """Compile a private authoring folder into a single importable, checked bank."""
    source = source.resolve()
    obj = json.loads((source / "bank.json").read_text("utf-8-sig"))
    migrate_tags(obj, local_catalog())
    _, names = validate(obj, illustrated=True)
    require(names, "未引用图片，请直接使用纯文字 JSON")
    slug = obj["id"]
    dest = root / slug
    require(
        dest.resolve() != source and not (dest / (slug + ".json")).exists(),
        "请分开源目录和发布目录，勿与同名 JSON 混放",
    )
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root, prefix=".pack-") as tmp:
        stage = Path(tmp) / slug
        stage.mkdir()
        for name in ["LICENSE", "README.md", "info.toml"]:
            if name == "info.toml" and not (source / name).exists():
                continue
            shutil.copyfile(source / name, stage / name)
        filename = slug + ".zip"
        with ZipFile(stage / filename, "w", compression=ZIP_DEFLATED) as archive:
            archive.writestr(
                "bank.json",
                json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode(),
            )
            archive.writestr("LICENSE", obj["license"].encode())
            for name in sorted(names):
                path = source / name
                require(
                    path.resolve().parent == source / "images" and path.is_file(),
                    f"缺少配图或路径越界 {name}",
                )
                require(path.stat().st_size <= 8 << 20, "单个配图超过 8 MiB")
                archive.write(path, name)
        load(stage / filename)
        require((stage / filename).stat().st_size <= MAX_BYTES, "ZIP 超过 64 MiB")
        dest.mkdir(exist_ok=True)
        for item in sorted(stage.iterdir(), key=lambda p: p.name == filename):
            item.replace(dest / item.name)
    return dest / filename


def load(path):
    if path.suffix == ".zip":
        exam = path.stem == EXAM
        with ZipFile(path) as z:
            files = z.infolist()
            require(
                len(files) <= 20000 and sum(f.file_size for f in files) <= 256 << 20,
                "解压大小或条目超限",
            )
            require(
                all(
                    f.file_size <= (MAX_BYTES if f.filename == "bank.json" else 8 << 20)
                    for f in files
                ),
                "单个条目过大",
            )
            require(len(set(z.namelist())) == len(files), "ZIP 条目重名")
            require(
                {"bank.json", "LICENSE"} <= set(z.namelist()),
                "缺少 bank.json 或 LICENSE",
            )
            bank = json.loads(z.read("bank.json"))
            ratings, images = validate(bank, exam, illustrated=True)
            require(bank["id"] == path.stem, "文件名需与题库 id 一致")
            require(exam or images, "图文 ZIP 未引用图片")
            require(z.read("LICENSE") == bank["license"].encode(), "包内许可不一致")
            prefix = "img/" if exam else ""
            require(
                set(z.namelist())
                == {"bank.json", "LICENSE"} | {prefix + v for v in images},
                "配图缺失或 ZIP 含多余文件",
            )
            if not exam:
                for name in images:
                    check_picture(name, z.read(name))
            require(z.testzip() is None, "ZIP 校验失败")
    else:
        bank = json.loads(path.read_text("utf-8-sig"))
        ratings, _ = validate(bank)
        require(path.stem == bank["id"], "文件名需与题库 id 一致")
    folder = path.parent
    require((folder / "README.md").is_file(), "缺少题库 README.md")
    license_text = (folder / "LICENSE").read_text("utf-8-sig").strip()
    require(
        license_text == bank["license"].replace("\r\n", "\n").strip(),
        "目录 LICENSE 与 license 不一致",
    )
    info = folder / "info.toml"
    meta = tomllib.loads(info.read_text("utf-8-sig")) if info.exists() else {}
    fields(meta, set(), {"category", "summary"})
    require(
        all(nonblank(v) for v in meta.values()), "info.toml 中的分类和简介须为非空文字"
    )
    qs = bank["questions"]
    scores = list(ratings.values())
    return dict(
        id=bank["id"],
        title=bank["title"],
        source=bank["source"],
        path=path,
        category=meta.get("category", "综合"),
        summary=meta.get("summary", ""),
        count=len(qs),
        unique=len(scores),
        papers=len({q["paper"] for q in bank.get("paperIndex", qs) if q.get("paper")}),
        sections=list(dict.fromkeys(q["section"] for q in qs)),
        sources=list(dict.fromkeys(q["ocrSource"] for q in bank.get("paperIndex", qs)
                                   if q.get("ocrSource"))),
        low=min(scores),
        high=max(scores),
        bins=[sum(x < a for x in scores) for a in (1701, 2001)],
    )


def scan(root):
    paths = sorted(
        p
        for p in root.glob("*/*")
        if not p.parent.name.startswith(".")
        and p.suffix in {".zip", ".json"}
        and p != root / "schema/bank.schema.json"
        and p != root / "gongkao/expansion.json"  # Source catalog, not an import file.
    )
    require(paths, "未找到题库，请在仓库根目录运行，或使用 new 创建")
    require(
        len(paths) <= 23 and sum(p.suffix == ".zip" for p in paths) <= 16,
        "候选文件过多，请拆分仓库",
    )
    require(sum(p.stat().st_size for p in paths) <= MAX_BYTES, "题库合计超过 64 MiB")
    banks = []
    ids = set()
    folders = set()
    for path in paths:
        try:
            require(
                ID.fullmatch(path.parent.name), "目录名请用小写英文开头的短横线标识"
            )
            item = load(path)
            require(item["id"] not in ids, "仓库内重复题库 id")
            require(path.parent not in folders, "一个目录只放一个题库")
            ids.add(item["id"])
            folders.add(path.parent)
            banks.append(item)
        except (KeyError, ValueError, OSError, BadZipFile) as exc:
            raise ValueError(f"{path.relative_to(root)} · {exc}") from exc
    return banks


def create(root, slug, title, source, license_text, category):
    require(
        ID.fullmatch(slug)
        and slug != EXAM
        and slug not in {"docs", "tools", "schema", "site", "public", "player"},
        "请换一个有效的题库 id",
    )
    bank = dict(
        id=slug,
        title=title,
        source=source,
        license=license_text,
        questions=[
            dict(
                id="linear-01",
                section="代数",
                tags=["一元一次方程"],
                paper="练习一",
                rating=950,
                stem="若 2x + 3 = 11，求 x 的值。",
                options=["3", "4", "5", "6"],
                answer="B",
                explanation="两边先减去 3，再除以 2，得到 x = 4。",
            ),
            dict(
                id="prime-01",
                section="数与运算",
                rating=1250,
                stem="以下哪些数是质数？",
                options=["2", "9", "13", "15"],
                answer="AC",
                explanation="2 和 13 都只有两个正因数，9 和 15 都是 3 的倍数。",
            ),
            dict(
                id="square-01",
                section="代数",
                rating=1450,
                stem="若 x² = 9，则 x 一定等于 3。",
                options=["正确", "错误"],
                answer="B",
                explanation="x 还可以等于 −3。",
            ),
        ],
    )
    validate(bank)
    require(nonblank(category), "分类不能为空")
    folder = root / slug
    folder.mkdir(exist_ok=False)
    (folder / (slug + ".json")).write_text(
        json.dumps(bank, ensure_ascii=False, indent=2) + "\n", "utf8"
    )
    (folder / "LICENSE").write_text(license_text + "\n", "utf8")
    (folder / "README.md").write_text(
        f"# {title}\n\n来源为 {source}。使用范围见 [LICENSE](LICENSE)。\n", "utf8"
    )
    (folder / "info.toml").write_text(
        "category = " + json.dumps(category, ensure_ascii=False) + "\n", "utf8"
    )
    return folder


def migrate_tags(bank, catalog=None):
    """Expand exact IDs and preserve attribution when using the bundled catalog."""
    uses_local = False
    uses_university = False
    for q in bank["questions"]:
        tags = question_tags(q)
        if catalog is not None:
            for i, tag in enumerate(tags):
                require(isinstance(tag, dict), "知识点格式无效")
                key = tag.get("id")
                require(key is None or nonblank(key), "知识点编号无效")
                require("name" not in tag or nonblank(tag["name"]), "知识点名称无效")
                if not key and tag.get("name") in catalog:
                    key = tag["name"]
                    tag = {}
                if (
                    not key
                    and catalog is local_catalog()
                    and re.fullmatch(r"cn[a-z]+_(?:[a-z]+)?\d+", tag.get("name", ""))
                ):
                    raise ValueError(f"目录中找不到 {tag['name']}")
                if not key:
                    # Legacy generated exercises use <taxonomy id>_<three digits>.
                    prefix, _, suffix = q["id"].rpartition("_")
                    if (
                        len(suffix) == 3
                        and suffix.isdigit()
                        and prefix in catalog
                        and catalog[prefix]["name"] == tag.get("name")
                    ):
                        key = prefix
                    else:
                        continue
                if (
                    key not in catalog
                    and catalog is local_catalog()
                    and not re.fullmatch(r"cn[a-z]+_(?:[a-z]+)?\d+", key)
                ):
                    continue
                require(key in catalog, f"目录中找不到 {key}")
                expected = {k: catalog[key][k] for k in ("id", "name", "type")}
                require(
                    all(expected.get(k) == v for k, v in tag.items()),
                    f"{key} 与目录不一致",
                )
                tags[i] = expected
                if catalog is local_catalog():
                    if key.startswith("cnu_"):
                        uses_university = True
                    else:
                        uses_local = True
        for key in ("topicId", "topicType", "topic"):
            q.pop(key, None)
        if tags:
            q["tags"] = tags
    if uses_university and "knowledge/university.jsonl" not in bank.get("source", ""):
        uni = CONFIG["university"]
        bank["source"] = bank.get("source", "") + (
            f" 大学知识点选自 go-quiz-banks/knowledge/university.jsonl"
            f" v{uni['revision']} · {uni['license']}。"
        )
    if uses_local and "cn-math-taxonomy" not in bank.get("source", ""):
        source = CONFIG["source"]
        bank["source"] = bank.get("source", "") + (
            f" 知识点选自 xiaoyang111222/cn-math-taxonomy（仅提取编号、名称和类型）"
            f" {source['repository']}/tree/{source['revision']} · {source['license']} "
            "https://creativecommons.org/licenses/by-nc/4.0/"
        )


def convert_tags(source, dest, topics=None):
    require(dest.suffix == ".json", "输出须为新 JSON 文件")
    bank = json.loads(source.read_text("utf-8-sig"))
    catalog = local_catalog()
    if topics:
        rows = json.loads(topics.read_text("utf-8-sig"))
        require(
            isinstance(rows, list)
            and all(
                isinstance(t, dict)
                and all(nonblank(t.get(k)) for k in ("id", "name", "type"))
                for t in rows
            ),
            "请提供含 id、name、type 的知识点数组",
        )
        catalog = {t["id"]: t for t in rows}
        require(len(catalog) == len(rows), "目录编号重复")
    migrate_tags(bank, catalog)
    validate(bank, illustrated=True)
    with dest.open("x", encoding="utf8") as f:
        json.dump(bank, f, ensure_ascii=False, indent=2)
        f.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    new = sub.add_parser("new", help="在当前仓库中创建题库")
    new.add_argument("id")
    for arg in ("title", "source", "license"):
        new.add_argument("--" + arg, required=True)
    new.add_argument("--category", default="综合")
    build = sub.add_parser(
        "pack", help="把含 bank.json 和 images 的源目录打包为图文题库"
    )
    build.add_argument("source", type=Path)
    build.add_argument("--root", type=Path, default=Path.cwd())
    check = sub.add_parser("check", help="检查整个仓库")
    check.add_argument("root", type=Path, nargs="?", default=Path.cwd())
    tags = sub.add_parser("tags", help="将旧知识点或目录编号转成 tags 数组")
    tags.add_argument("source", type=Path)
    tags.add_argument("dest", type=Path)
    tags.add_argument("--catalog", type=Path)
    lookup = sub.add_parser("topics", help="查询本地知识点编号、名称、学科与分类")
    lookup.add_argument("query", nargs="?", default="")
    lookup.add_argument("--subject")
    lookup.add_argument("--grade", type=int)
    lookup.add_argument("--type")
    args = parser.parse_args()
    try:
        if args.cmd == "topics":
            for t in find_topics(args.query, args.subject, args.grade, args.type):
                print(
                    t["id"],
                    t["name"],
                    SUBJECTS[t["subject"]],
                    t["grade"],
                    t["type"],
                    CONFIG["types"][t["type"]],
                    sep=" · ",
                )
        elif args.cmd == "new":
            print(
                "已建目录，请替换示例题并核对来源和许可",
                create(
                    Path.cwd(),
                    args.id,
                    args.title,
                    args.source,
                    args.license,
                    args.category,
                ),
            )
        elif args.cmd == "tags":
            convert_tags(args.source, args.dest, args.catalog)
            print("已写入", args.dest)
        elif args.cmd == "pack":
            print(pack(args.source, args.root))
        else:
            for item in scan(args.root):
                print(
                    f"{item['id']} · {item['title']} · {item['count']} 题次 · 去重 {item['unique']} 题 · {item['low']}–{item['high']} 分"
                )
    except (ValueError, OSError) as exc:
        sys.exit(f"检查未通过 · {exc}")
