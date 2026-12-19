"""Build a clean, portable authoring template from an explicit allowlist."""

from pathlib import Path
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile
from bank import ROOT, create, scan

FILES = [
    "LICENSE",
    "docs/FORMAT.md",
    "schema/bank.schema.json",
    "tools/bank.py",
    "tools/test_bank.py",
    ".github/workflows/validate.yml",
]
README = """# 我的知晴题库

`my-math/` 是可导入的格式示例，展示单选、多选与判断。请在发布前替换示例题、来源和许可，或移走整个示例目录，按[制作指南](docs/FORMAT.md)新建题库。每个目录只放一本。

在本目录运行 `python tools/bank.py check`。校验通过后将本目录内容提交到公开的 GitHub 或 Gitee 仓库。把仓库首页链接粘贴到知晴的「导入 → 链接导入」，即可一次导入所有题库。

工具代码使用 [AGPL v3](LICENSE)，每本题库的许可由各自目录中的 LICENSE 说明。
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
