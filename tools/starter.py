"""Build a clean, portable authoring template from an explicit allowlist."""

from pathlib import Path
import json
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile
from bank import ROOT, create, scan

FILES = [
    "LICENSE",
    "docs/FORMAT.md",
    "knowledge/topics.jsonl",
    "knowledge/university.jsonl",
    "knowledge/types.toml",
    "knowledge/README.md",
    "schema/bank.schema.json",
    "tools/bank.py",
    "tools/test_bank.py",
    ".github/workflows/validate.yml",
]
README = """# 我的知晴题库

`my-math/` 是可导入的格式示例，展示多标签、单选、多选、判断、填空与证明。请在发布前替换示例题、来源和许可，或移走整个示例目录，按[制作指南](docs/FORMAT.md)新建题库。每个目录只放一本。

在本目录运行 `python tools/bank.py check`。校验通过后将本目录内容提交到公开的 GitHub 或 Gitee 仓库。把仓库首页链接粘贴到知晴的「导入 → 链接导入」，即可一次导入所有题库。

[内置知识点目录](knowledge/README.md) 可离线查编号，执行 `python tools/bank.py topics 绝对值` 或 `python tools/bank.py topics 幂集 --subject 离散数学`。中小学目录使用 CC BY-NC 4.0，大学目录与工具代码使用 [AGPL v3](LICENSE)。请分别保留来源和许可。每本题库的使用范围见各自目录中的 LICENSE。
"""


def starter(output):
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        folder = create(
            work,
            "my-math",
            "初中数学",
            "知晴建库示例",
            "示例题可自由使用与修改。",
            "初中",
        )
        path = folder / "my-math.json"
        data = json.loads(path.read_text("utf8"))
        tags = [
            dict(id="line", name="数轴", type="conceptual"),
            dict(id="distance", name="距离计算", type="procedural"),
        ]
        data["questions"].extend(
            [
                dict(
                    id="distance-01",
                    section="有理数",
                    tags=tags,
                    rating=1000,
                    type="fill",
                    stem="数轴上表示 −3 和 4 的点到原点的距离依次为多少？",
                    answer="3；4",
                    blanks=[["3", "三"], ["4", "四"]],
                    explanation="到原点的距离分别为 |−3| 和 |4|。",
                ),
                dict(
                    id="proof-01",
                    section="有理数",
                    tags=[tags[0], "相反数"],
                    rating=1300,
                    type="proof",
                    stem="用数轴证明互为相反数的两个数绝对值相等。",
                    answer="对应的点关于原点对称，到原点的距离相等。",
                    explanation="两数都是零时也成立。绝对值就是对应的点到原点的距离。",
                ),
            ]
        )
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf8")
        scan(work)
        with ZipFile(output, "w", compression=ZIP_DEFLATED) as z:
            z.writestr("README.md", README)
            z.writestr(".gitignore", "__pycache__/\n*.pyc\n")
            for name in FILES:
                z.write(ROOT / name, name)
            for path in sorted(folder.iterdir()):
                z.write(path, path.relative_to(work).as_posix())


if __name__ == "__main__":
    starter(sys.argv[1])
