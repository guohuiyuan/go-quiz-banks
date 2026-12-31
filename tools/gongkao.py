"""Build personal Go Quiz banks from a pinned, locally downloaded gwy-zhenti archive."""

import argparse
import collections
import hashlib
import html
import json
import posixpath
import re
import zipfile
from pathlib import Path
from urllib.parse import unquote

import bank

REV = "9ebfb7ca9ec8473391445bde3758945d8b3337a8"
SOURCE = "https://github.com/ProfessorZhi/gwy-zhenti/tree/" + REV
LICENSE = (
    "仅供个人学习与研究，不得商用。原题、参考答案、解析和图片权利归相应权利人，"
    "未经许可请勿再分发。资料来自 ProfessorZhi/gwy-zhenti，含粉笔、华图等整理版本及回忆版，"
    "题号采用来源顺序，参考答案并非官方答案。难度为估计值。来源 " + SOURCE
)
AREA = dict(
    zip(
        "国考 北京 天津 河北 山西 内蒙古 辽宁 吉林 黑龙江 上海 江苏 浙江 安徽 福建 江西 山东 河南 湖北 湖南 广东 广州 深圳 广西 海南 重庆 四川 贵州 云南 西藏 陕西 甘肃 青海 宁夏 新疆 新疆兵团 公安招警和公检法".split(),
        "cn bj tj he sx nm ln jl hl sh js zj ah fj jx sd ha hb hn gd gz sz gx hi cq sc gzho yn xz sn gs qh nx xj bt ga".split(),
        strict=True,
    )
)
PIC = re.compile(
    r"""!\[[^\]\n]*\]\(([^)\n]+)\)|<img\b[^>]*?\s+src\s*=\s*(?:"([^"]+)"|'([^']+)')[^>]*>""",
    re.I,
)
HEAD = re.compile(
    r"(?m)^#{2,3} (?:第 *(\d+) *题|材料 *(\d+)|题目|给定材料|未自动迁移的旧版答案|参考作答与范文导读)([^\n]*)\n"
)
SUMMARY = re.compile(r"<details>\s*<summary>第 *(\d+) *题[^<]*</summary>")
OPTION = re.compile(r"(?m)^(?:- +)?(?:\*\*)?([A-H])(?:\*\*)?[.．]\s*")


def replace_pictures(text, assets, path):
    def embed(match):
        return assets(path, match[1] or match[2] or match[3])

    rendered = PIC.sub(embed, text)
    if re.search(r"<img\b", rendered, re.I):
        raise ValueError("配图标签无法识别")
    return rendered


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def digest(s):
    return sha256(s.encode())[:24]


def tidy(s):
    s = re.sub(r"<!--.*?-->|<a [^>]*></a>", "", s, flags=re.S)
    s = re.sub(r"(?m)^> .*original\.txt.*$|^> .*原题块.*$", "", s)
    s = re.sub(r"<ins>(.*?)</ins>", r"【\1】", s, flags=re.S)
    s = re.sub(r"</?(?:u|em|sup|sub|strong|b|p|span)(?: [^>]*)?>", "", s)
    return html.unescape(
        re.sub(r"<br\s*/?>", "\n", s, flags=re.I).replace("**", "").strip()
    )


def tag(name, kind):
    return dict(id="gk-" + digest(kind + name), name=name, type=kind)


def parse(text, row, assets):
    xc = row["subject"] == "行测"
    path = row["path"]
    year = re.search(r"/(\d{4})/", path)[1]
    paper = year + "年" + row["area"] + " · " + Path(path).stem.replace("-", " · ")
    ranges = {}
    for group, start, end in re.findall(
        r"(?m)^\| ([^|\n]+?) \| \d+ \| (\d+)[–—-](\d+)", text
    ):
        for n in range(int(start), int(end) + 1):
            ranges[n] = group.strip()
    appendix = {}
    if not xc:
        sections = re.split(r"(?m)^## (?:参考答案|答案与解析)\s*$", text, maxsplit=1)
        if len(sections) == 2:
            text = sections[0].split("### 参考答案收录情况")[0]
            for det in re.findall(r"<details>.*?</details>", sections[1], re.S):
                match = SUMMARY.search(det)
                if match:
                    appendix.setdefault(int(match[1]), det)
    parts = list(HEAD.finditer(text))
    # Some older papers only mark sections in the question headings.
    boundaries = dict(ranges)
    if xc and not ranges and "题共用" not in text:
        for part in parts:
            section = re.search(r"<sub>([^<]+)</sub>", part[3])
            if part[1] and section and "qid" not in section[1]:
                boundaries[int(part[1])] = section[1].strip()
    mats, tasks, current = {}, [], None
    for i, part in enumerate(parts):
        chunk = text[
            part.end() : parts[i + 1].start() if i + 1 < len(parts) else None
        ].strip()
        if part[2]:
            current = int(part[2])
            start_number = None
            mats[current] = f"材料 {current}\n" + chunk
        elif part[1]:
            if xc and current:
                num = int(part[1])
                if start_number is None:
                    start_number = num
                elif boundaries.get(start_number) != boundaries.get(num):
                    current = None
            tasks.append(
                (
                    int(part[1]),
                    part[3],
                    current,
                    chunk + "\n" + appendix.get(int(part[1]), ""),
                )
            )
            if xc and part[3].strip() and current and "题共用" in text:
                # Legacy documents have explicit common question ranges.
                header = next(p[3] for p in parts if p[2] == str(current))
                nums = re.findall(r"\d+", header)
                if nums and int(part[1]) == int(nums[-1]):
                    current = None
    if len(tasks) != row["question_anchors"]:
        raise ValueError((path, len(tasks), row["question_anchors"]))
    if len({x[0] for x in tasks}) != len(tasks):
        raise ValueError("同卷题号重复 " + path)
    for number, meta, context, block in tasks:
        try:
            match = SUMMARY.search(block)
            if not match or int(match[1]) != number or "</details>" not in block:
                raise ValueError("答案块未对齐")
            prompt = block[: match.start()].strip()
            detail = block[match.end() :].split("</details>", 1)[0].strip()
            points = None
            answer = re.split(
                r"(?m)^\*\*(?:参考答案（[^*\n]*）|答案|同题参考作答|同题作文范文|参考答案)\*\*[：:]?\s*",
                detail,
                maxsplit=1,
            )
            if len(answer) != 2:
                if "题位保留" in prompt:
                    raise ValueError("来源只有缺题占位")
                if (
                    xc
                    or len(detail) < 90
                    or "unknown" in detail
                    or "生成参考范文" in detail
                ):
                    raise ValueError("无可靠参考答案")
                # Older, individually numbered reference blocks have no bold title.
                answer = [
                    "",
                    re.split(
                        r"(?m)^> 来源说明|^\[本题来源记录\]|^第[一二三四五六]题\s*$",
                        detail,
                    )[0],
                ]
            if not xc:
                answer[1] = re.split(r"(?m)^> 来源说明|^\[本题来源记录\]", answer[1])[0]
                answer[1] = re.sub(
                    r"(?m)^参考答案说明[:：]", "**解析**\n参考答案说明：", answer[1]
                )
            key = re.search(r"(?m)^\*\*考点\*\*[:：]\s*([^\n]+)", detail)
            topics = (
                list(dict.fromkeys(re.split(r"[、，,]", key[1])))[:4] if key else []
            )
            topics = [
                s.strip() for s in topics if 0 < len(s.strip()) <= 36 and "!" not in s
            ]
            fields = re.split(
                r"(?m)^\*\*(?:答案性质|官方解析|解析(?:（[^*\n]*）)?|解析状态[^*]*|考点|来源)\*\*",
                answer[1],
                maxsplit=1,
            )
            ans = tidy(fields[0])
            exp = (
                tidy(re.split(r"(?m)^\*\*(?:考点|来源)\*\*", fields[1])[0])
                if len(fields) > 1
                and re.search(
                    r"(?m)^\*\*(?:答案性质|官方解析|解析(?:（[^*\n]*）)?)\*\*",
                    answer[1],
                )
                else ""
            )
            ref = re.search(r"(?m)^关联材料[:：]([^\n]*)", prompt)
            refs = list(map(int, re.findall(r"\d+", ref[1]))) if ref else []
            prompt = re.sub(r"(?m)^关联材料[:：].*\n?", "", prompt).strip()
            opts = []
            if xc:
                group = ranges.get(number, "")
                if not group:
                    group = re.sub(r"<[^>]*>|qid \d+|·", "", meta).strip() or "综合能力"
                if not refs and context:
                    refs = [context]
                if (
                    "天津/2015/行测-选调" in path
                    and 116 <= number <= 140
                    and not OPTION.search(prompt)
                ):
                    prompt += "\nA. 正确\nB. 错误"
                if re.findall(r"(?m)^\| ([ABCD])\. ", prompt) == list("ABCD"):
                    prompt += "\nA. 表中 A 行\nB. 表中 B 行\nC. 表中 C 行\nD. 表中 D 行"
                if "江苏/2012/行测-B类" in path and 51 <= number <= 54:
                    prompt = prompt.replace("\nA. ", "\n符号 A. ", 1)
                if not OPTION.search(prompt) and ans in ("正确", "错误"):
                    prompt += "\nA. 正确\nB. 错误"
                    ans = "A" if ans == "正确" else "B"
                chunks = OPTION.split(prompt)
                opts = [tidy(x) for x in chunks[2::2]]
                if (
                    not 2 <= len(opts) <= 8
                    or chunks[1::2] != list("ABCDEFGH"[: len(opts)])
                    or not all(opts)
                ):
                    raise ValueError("选项不完整")
                stem = tidy(chunks[0])
                if (
                    not re.fullmatch("[A-H]+", ans)
                    or max(ans) >= chr(65 + len(opts))
                    or len(set(ans)) != len(ans)
                ):
                    raise ValueError("答案与选项不匹配")
                ans = "".join(sorted(ans))
                kind = (
                    "boolean"
                    if opts == ["正确", "错误"]
                    else "single"
                    if len(ans) == 1
                    else "multiple"
                )
                level = (
                    1550
                    if "常识" in group or "政治" in group
                    else 1850
                    if re.search("数|资料", group)
                    else 1700
                )
                trait = (
                    "conceptual"
                    if level == 1550
                    else "application"
                    if level == 1850
                    else "reasoning"
                )
                level += (100 if len(stem) > 230 else 0) + (150 if len(ans) > 1 else 0)
            else:
                stem = tidy(prompt)
                if not refs or re.search(
                    "结合全部|全部给定|所有给定|全部资料|全部材料", stem
                ):
                    refs = list(mats)
                if not refs or len(ans) < 12 or "unknown" in ans:
                    raise ValueError("无完整申论参考内容")
                score = re.search(r"[（(]\s*(\d{1,3})\s*分\s*[）)]", stem)
                if score and 0 < int(score[1]) <= 100:
                    points = int(score[1])
                kind = (
                    "essay"
                    if re.search("一篇文章|自拟题目|自拟标题|议论文|大作文", stem)
                    or "文章写作" in topics
                    else "analysis"
                )
                group = "文章写作" if kind == "essay" else "申论"
                level, trait = (
                    (2200, "application") if kind == "essay" else (1850, "reasoning")
                )
            if not stem or not ans:
                raise ValueError("题干或答案为空")
            if any(i not in mats for i in refs):
                raise ValueError("材料编号不存在")
            material = "\n\n".join(tidy(mats[i]) for i in refs)
            if not xc and not material:
                raise ValueError("给定材料不全")
            if not topics and not xc:
                topics = [
                    "文章写作"
                    if kind == "essay"
                    else "提出对策"
                    if re.search("建议|对策|措施", stem)
                    else "公文写作"
                    if re.search("发言|提纲|报告|通知|倡议", stem)
                    else "归纳概括"
                    if re.search("梳理|概括|归纳", stem)
                    else "综合分析"
                ]
            if not topics:
                topics = [group]
            if not xc and "解析视频入口" in ans:
                ans = re.split(r"(?m)^> .*解析视频入口", ans)[0].strip()
            if not exp:
                exp = "来源仅提供参考答案，未提供独立文字解析。"
            if PIC.search(ans):
                exp = "参考答案配图\n" + ans + "\n\n" + exp
                ans = PIC.sub("（配图见解析）", ans)
            stem, material, exp, *opts = [
                replace_pictures(s, assets, path)
                for s in (stem, material, exp, *opts)
            ]
            identity = json.dumps(
                [re.sub(r"\s+", "", s) for s in (stem, material, *opts)],
                ensure_ascii=False,
            )
            q = dict(
                id="gk-" + digest(identity),
                paper=paper,
                ocrSource=path,
                section=group + " · " + topics[0]
                if topics[0] != group
                else group + " · 综合",
                rating=level,
                stem=f"{number}. {stem}",
                type=kind,
                answer=ans,
                explanation=exp,
                tags=[tag(n, trait) for n in dict.fromkeys(topics)],
            )
            if material:
                q["material"] = material
            if opts:
                q["options"] = opts
            if points:
                q["points"] = points
            yield number, q
        except ValueError as e:
            yield number, str(e)


class Pictures:
    def __init__(self, z, root):
        self.z = z
        self.root = root
        self.data = {}
        self.paths = {}

    def __call__(self, path, ref):
        location = posixpath.normpath(
            posixpath.join(posixpath.dirname(path), unquote(ref))
        )
        if location not in self.paths:
            if (
                location.startswith(("/", ".."))
                or self.root + location not in self.z.NameToInfo
            ):
                raise ValueError("配图文件缺失")
            raw = self.z.read(self.root + location)
            ext = ".png" if raw.startswith(b"\x89PNG") else ".jpg"
            name = "images/" + sha256(raw)[:32] + ext
            try:
                bank.check_picture(name, raw)
            except ValueError:
                from PIL import Image
                import io

                with Image.open(io.BytesIO(raw)) as img:
                    img.thumbnail((3600, 3600))
                    buf = io.BytesIO()
                    img.save(buf, format="PNG")
                    raw = buf.getvalue()
                name = "images/" + sha256(raw)[:32] + ".png"
                bank.check_picture(name, raw)
            self.data[name] = raw
            self.paths[location] = name
        return "[img:" + self.paths[location] + "]"


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()


def write_bank(out, slug, title, qs, pictures, source=SOURCE, license_text=LICENSE):
    doc = dict(id=slug, title=title, source=source, license=license_text, questions=qs)
    raw = dump(doc)
    if len(raw) > bank.MAX_BYTES:
        return False
    ratings, used = bank.validate(doc, illustrated=True)
    if len(used) > 19998 or sum(len(pictures[n]) for n in used) + len(raw) + len(
        license_text.encode()
    ) > (256 << 20):
        return False
    folder = out / slug
    folder.mkdir(exist_ok=True, parents=True)
    target = folder / (slug + (".zip" if used else ".json"))
    if used:
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=3) as z:
            z.writestr("bank.json", raw)
            z.writestr("LICENSE", license_text.encode())
            for n in sorted(used):
                z.writestr(n, pictures[n])
    else:
        target.write_bytes(raw)
    if target.stat().st_size > bank.MAX_BYTES:
        target.unlink()
        return False
    total = len({q["paper"] for q in qs})
    desc = f"{total} 份试卷或选录，{len(qs)} 题次，按题目内容去重 {len(ratings)} 题。"
    (folder / "LICENSE").write_text(license_text, "utf8")
    (folder / "README.md").write_text(
        f"# {title}\n\n{desc}\n\n{source}\n\n{license_text}\n", "utf8"
    )
    (folder / "info.toml").write_text(
        f'category = "公务员考试"\nsummary = "{desc}"\n', "utf8"
    )
    return dict(
        id=slug,
        file=target.relative_to(out).as_posix(),
        title=title,
        papers=total,
        questions=len(qs),
        unique=len(ratings),
        images=len(used),
        sha256=sha256(target.read_bytes()),
    )


def build(archive, out):
    out.mkdir(exist_ok=True, parents=True)
    missing, result, audit = [], [], []
    region = {
        "国考": "国考",
        "北京": "华北",
        "天津": "华北",
        "河北": "华北",
        "山西": "华北",
        "内蒙古": "华北",
        "辽宁": "东北",
        "吉林": "东北",
        "黑龙江": "东北",
        "山东": "华东一",
        "江苏": "华东一",
        "上海": "华东一",
        "安徽": "华东二",
        "江西": "华东二",
        "福建": "华东二",
        "浙江": "华东二",
        "湖北": "华中",
        "湖南": "华中",
        "河南": "华中",
        "广西": "华南",
        "广东": "华南",
        "深圳": "华南",
        "广州": "华南",
        "海南": "华南",
        "四川": "西南",
        "重庆": "西南",
        "云南": "西南",
        "贵州": "西南",
        "西藏": "西南",
        "公安招警和公检法": "公安招警和公检法",
    }
    identifiers = dict(
        zip(
            "国考 华北 东北 华东一 华东二 华中 华南 西南 西北 公安招警和公检法".split(),
            "cn north ne east1 east2 central south sw nw ga".split(),
            strict=True,
        )
    )
    with zipfile.ZipFile(archive) as z:
        root = z.namelist()[0]
        if root != f"gwy-zhenti-{REV}/":
            raise ValueError("请使用说明中固定的版本")
        rows = [
            json.loads(line)
            for line in z.read(root + "catalog/manifest.jsonl").splitlines()
        ]
        groups = collections.defaultdict(list)
        for row in rows:
            area = row["area"]
            if row["subject"] == "行测":
                groups["gk-xc-" + AREA[area], area + "行测真题"].append(row)
            else:
                area = region.get(area, "西北")
                groups["gk-sl-" + identifiers[area], area + "申论真题"].append(row)
        for (base, name), rows in sorted(groups.items()):
            assets = Pictures(z, root)
            papers, canon = [], {}
            for row in sorted(
                rows, key=lambda x: (x["path"].split("/")[-2], x["path"])
            ):
                path = row["path"]
                raw = z.read(root + path)
                if sha256(raw) != row["sha256"]:
                    raise ValueError(path + " 版本校验失败")
                questions, seen = [], set()
                for no, q in parse(raw.decode(), row, assets):
                    if isinstance(q, str):
                        missing.append([path, no, q])
                        continue
                    ident = q["id"]
                    if ident in seen:
                        missing.append([path, no, "同卷重复"])
                        continue
                    if ident in canon:
                        old = canon[ident]
                        if "options" in q and old["answer"] != q["answer"]:
                            missing.append(
                                [path, no, "同题异答，另见 " + old["ocrSource"]]
                            )
                            continue
                        q["rating"] = old["rating"]
                    else:
                        canon[ident] = q
                    seen.add(ident)
                    questions.append(q)
                audit.append([path, row["question_anchors"], len(questions)])
                if questions:
                    if len(questions) != row["question_anchors"]:
                        for q in questions:
                            q["paper"] += "（选录）"
                    papers.append(questions)

            def emit(batch, suffix=""):
                if not batch:
                    return
                years = sorted({paper[0]["paper"][:4] for paper in batch})
                title = (
                    name + "（" + "–".join(dict.fromkeys([years[0], years[-1]])) + "）"
                )
                qs = [q for paper in batch for q in paper]
                res = write_bank(out, base + suffix, title, qs, assets.data)
                if res:
                    result.append(res)
                    print(res["id"], res["papers"], len(qs), res["images"], flush=True)
                elif len(batch) > 1:
                    mid = len(batch) // 2
                    emit(batch[:mid], suffix + "-1")
                    emit(batch[mid:], suffix + "-2")
                else:
                    raise ValueError(title + " 单卷过大")

            emit(papers)
    assert sum(x[1] - x[2] for x in audit) == len(missing)
    for filename, data in [("目录", result), ("待复核", missing), ("原卷", audit)]:
        (out / (filename + ".json")).write_text(
            json.dumps(data, ensure_ascii=False, indent=2), "utf8"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists() and any(args.output.iterdir()):
        parser.error("请使用新的输出目录")
    build(args.archive, args.output)
