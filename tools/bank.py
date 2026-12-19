"""知晴题库 v1 · Python 3.11+，无需第三方库。"""

import argparse
import json
from pathlib import Path
import re
import sys
import tomllib
from zipfile import ZipFile, BadZipFile

ROOT = Path(__file__).resolve().parents[1]
EXAM = "errrc-xingce"
MAX_BYTES = 64 << 20
ID = re.compile("[a-z][a-z0-9-]{1,47}")
KEY = re.compile("[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
FIELDS = {"id", "title", "source", "license", "questions"}
QUESTION = {"id", "section", "stem", "rating", "options", "answer", "explanation"}
OPTIONAL = {"material", "topic", "paper"}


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


def validate(bank, exam=False):
    fields(bank, FIELDS)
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
    for i, q in enumerate(questions, 1):
        try:
            fields(q, QUESTION, OPTIONAL)
            for k in QUESTION - {"options", "rating"}:
                require(nonblank(q[k]), f"{k} 应为非空字符串")
            for k in OPTIONAL:
                require(isinstance(q.get(k, ""), str), f"{k} 应为字符串")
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
            opts = q["options"]
            require(
                isinstance(opts, list)
                and 2 <= len(opts) <= 8
                and all(map(nonblank, opts)),
                "options 需有 2–8 个非空选项",
            )
            answer = q["answer"]
            require(
                set(answer) <= set("ABCDEFGH"[: len(opts)])
                and answer == "".join(sorted(set(answer))),
                "answer 须为选项范围内的升序大写字母，不可重复",
            )
            for text in [q["stem"], q["explanation"], q.get("material", ""), *opts]:
                require(exam or "[img:" not in text, "普通 JSON 题库仅支持纯文本")
                images.update(re.findall(r"\[img:([^\]]+)\]", text))
        except ValueError as exc:
            raise ValueError(f"第 {i} 题 · {exc}") from exc
    return ratings, images


def load(path):
    if path.suffix == ".zip":
        require(path.name == EXAM + ".zip", "ZIP 仅用于行测专包")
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
            bank = json.loads(z.read("bank.json"))
            ratings, images = validate(bank, True)
            require(z.read("LICENSE") == bank["license"].encode(), "包内许可不一致")
            require(
                set(z.namelist())
                == {"bank.json", "LICENSE"} | {"img/" + v for v in images},
                "配图缺失或 ZIP 含多余文件",
            )
            require(
                all(
                    re.fullmatch(
                        r"(题目图|公式图)/[A-Za-z0-9_-][A-Za-z0-9_.-]*\.(jpg|jpeg|png)",
                        v,
                    )
                    for v in images
                ),
                "配图路径错误",
            )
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
        papers=len({q["paper"] for q in qs if q.get("paper")}),
        sections=list(dict.fromkeys(q["section"] for q in qs)),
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
                topic="一元一次方程",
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    new = sub.add_parser("new", help="在当前仓库中创建题库")
    new.add_argument("id")
    for arg in ("title", "source", "license"):
        new.add_argument("--" + arg, required=True)
    new.add_argument("--category", default="综合")
    check = sub.add_parser("check", help="检查整个仓库")
    check.add_argument("root", type=Path, nargs="?", default=Path.cwd())
    args = parser.parse_args()
    try:
        if args.cmd == "new":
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
        else:
            for item in scan(args.root):
                print(
                    f"{item['id']} · {item['title']} · {item['count']} 题次 · 去重 {item['unique']} 题 · {item['low']}–{item['high']} 分"
                )
    except (ValueError, OSError) as exc:
        sys.exit(f"检查未通过 · {exc}")
