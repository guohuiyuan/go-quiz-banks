# 知晴题库

[浏览题库书架](https://guohuiyuan.github.io/go-quiz-banks/catalog/) · [下载知晴](https://github.com/guohuiyuan/go-quiz/releases) · [制作题库](docs/FORMAT.md) · [下载建库模板](https://guohuiyuan.github.io/go-quiz-banks/starter.zip)

在书架中按学科、题库名或章节搜索，查看去重题数、试卷与难度分布。在线练习进度按题库保存在当前浏览器。

## 行测真题

[直接练习](https://guohuiyuan.github.io/go-quiz-banks/) · [下载 ZIP](https://github.com/guohuiyuan/go-quiz-banks/raw/refs/heads/main/xingce/errrc-xingce.zip) · [试卷目录与署名](xingce/) · [原许可](xingce/LICENSE)

2025–2026 年共 72 套试卷、8,418 题次，按题号去重 3,370 题。包含 4,595 张配图及公式图，保留材料、选项、答案与解析。实际难度分为 800–3200。

## 导入知晴

GitHub Release 首次启动为空库。点「导入 → 链接导入」，粘贴仓库首页链接，点「一键导入」即可加载全部题库。GitHub 直连不畅时可以切换镜像。

```text
https://github.com/guohuiyuan/go-quiz-banks
```

也可以下载单本题库，在「本地文件」里选择 JSON 或行测 ZIP，无需解压。

## 制作自己的题库仓库

下载[建库模板](https://guohuiyuan.github.io/go-quiz-banks/starter.zip)并解压，照着示例填写，或用以下命令新建。工具只需要 Python 3.11 及以上版本。

```sh
python tools/bank.py new junior-math --title "初中数学" --category "初中" --source "填写作者和题源" --license "填写实际许可"
python tools/bank.py check
```

一本题库一个目录，使用 `<题库ID>.json`、`README.md`、`LICENSE` 和可选的 `info.toml`。完整规则见[题库规范](docs/FORMAT.md)与 [JSON Schema](schema/bank.schema.json)。模板内含原创示例和 GitHub 自动检查，不含行测真题。发布前请替换示例并核对内容授权。

本仓库的 Pages 会为符合规范的每本题库生成练习页与书架条目。首页继续直接打开行测。维护者可在本地运行 `python site/build.py ../go-quiz public`，输出目录须未创建。

## 来源与许可

[ERRRC/xingcezhenti](https://github.com/ERRRC/xingcezhenti) 整理，转换与题库信息见[行测目录](xingce/)。题目与图片沿用 [ERRRC 原许可](xingce/LICENSE)，仅供个人非商业学习，未经另行授权禁止二次分发。工具代码采用 [AGPL v3](LICENSE)。
