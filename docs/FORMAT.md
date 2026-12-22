# 知晴题库规范 v1

一个公开的 GitHub 或 Gitee 仓库可以放多本题库。读者只需粘贴仓库首页链接。知晴从默认分支识别文件，无需清单、子目录选择或服务器。

## 从模板开始

[下载空白仓库模板和原创示例](https://guohuiyuan.github.io/go-quiz-banks/starter.zip)，解压后进入含 `README.md` 的根目录。使用 Python 3.11 或更新版本，工具只用标准库。也可以手写 JSON，直接在知晴中测试。

```sh
python tools/bank.py new junior-physics --title "初中物理" --category "初中" --source "作者姓名和题源" --license "填写实际授权范围"
python tools/bank.py check
```

1. 编辑 `junior-physics/junior-physics.json`，替换全部示例题。修改分类和简介时编辑 `info.toml`。
2. 填写真实署名及许可。题库目录中的 `LICENSE` 和 JSON 的 `license` 保存同一份声明，根目录 `LICENSE` 只管工具代码。
3. 发布前移走不需要的 `my-math/` 示例目录。再次执行 `check`，再用知晴「本地文件」试做。
4. 将根目录内容提交到公开仓库，包括隐藏的 `.github/`。GitHub 会在推送与 PR 时自动校验，Gitee 可以在本地校验。将仓库首页链接填入知晴「导入 → 链接导入」，点「一键导入」。

## 目录约定

```text
README.md
LICENSE
junior-physics/
  junior-physics.json
  README.md
  LICENSE
  info.toml
senior-math/
  senior-math.json
  README.md
  LICENSE
  info.toml
```

每本题库用一个顶层目录，推荐与题库 ID 同名。纯文字文件名使用 `<id>.json`，图文包使用 `<id>.zip`。`README.md` 说明覆盖范围、作者和版本。可选 `info.toml` 为书架提供文字，省略时分类为「综合」，章节、题量与难度由程序计算。

```toml
category = "初中"
summary = "以力学、光学和电路为主，按章节练习。"
```

仓库校验器检查上面的标准布局。知晴仍兼容旧目录结构，会递归扫描整个仓库。不要把草稿、备份、示例 JSON 或投稿 ZIP 放入发布分支。请将仓库压缩下载量及候选文件总量分别控制在 64 MiB 以内。兼容 Gitee 目录回退时，建议每个仓库最多 23 本，为 Schema 预留一个文件位置。

## 最小 JSON 示例

文件名为 `junior-physics.json`，使用 UTF-8 和标准 JSON，换行写作 `\n`。在编辑器里可关联 [JSON Schema](../schema/bank.schema.json)，再用 `check` 检查跨题、文件名和许可的一致性。

```json
{
  "id": "junior-physics",
  "title": "初中物理",
  "source": "知晴建库示例",
  "license": "示例题可自由使用与修改。",
  "questions": [
    {
      "id": "motion-001",
      "paper": "单元练习一",
      "section": "机械运动",
      "tags": ["速度", "单位换算"],
      "rating": 1050,
      "material": "一辆小车匀速行驶，5 秒通过 20 米。",
      "stem": "小车的速度是多少？",
      "options": ["2 m/s", "4 m/s", "5 m/s", "10 m/s"],
      "answer": "B",
      "explanation": "路程除以时间，20 ÷ 5 = 4 m/s。"
    }
  ]
}
```

| 字段 | 约定 |
| --- | --- |
| `id`（题库） | 2–48 位，小写字母开头，仅小写字母、数字与短横线。建议带作者前缀，避免和别人的题库冲突 |
| `title`、`source`、`license` | 展示名、题源及署名、内容许可，均为非空文字 |
| `questions` | 非空题目数组，按原卷顺序排列 |
| `id`（题目） | 1–64 位，英文字母或数字开头，可含短横线和下划线，保留字 `constructor` 除外 |
| `section`、`stem`、`explanation` | 章节、题干、解析，均为非空文字 |
| `tags` | 知识点数组，可写名称字符串或带有 `id`、`name`、`type` 的对象 |
| `ocrSource` | 原始资料或原题包内的试卷路径，非空文本，最多 512 字 |
| `unit`、`unitType` | 篇目名称和类型，例如 `reading`、`cloze`、`part_b` |
| `points` | 分值，可用小数，大于 0 且不超过 1000 |
| `paper`、`material` | 试卷名、公共材料。共用材料要写入每个相关题目 |
| `type` | 作答题型。旧选择题可省略，填空与主观题必填 |
| `rating` | 800–4000 的整数，越大越难。书架按 ≤1700、1701–2000、>2000 分组 |
| `options` | 选择题和判断题填写 2–8 个非空字符串，不用写 A、B 前缀。判断题使用 `["正确","错误"]` |
| `answer` | 单选用 `"B"`，多选用 `"AC"`，判断用 `"A"` 或 `"B"`。按字母升序，不重复，不超过选项数。其他题填写文本参考答案 |
| `blanks` | 仅填空可用，按空排列，每空列出可接受的文本答案 |

同一题库内，`paper` 与题目 `id` 的组合必须唯一。跨卷复用同一题号时难度必须相同，进度、错题和收藏会共享。不要用旧题号指代新题。更新同一本题库应保持题库 ID 不变，替换题库前请注意知晴的历史试卷和进行中练习提示。

## 作答题型

| `type` | 录入与评分 |
| --- | --- |
| `single`、`multiple`、`boolean` | 单选、多选、判断。判断题固定两个选项。旧题无 `type` 时，多字母答案按多选判分，常见正误选项对按判断，其余按单选 |
| `fill` | 单空可直接用 `answer`。多空或有不同可接受写法时用 `blanks`，全部空命中才算正确 |
| `short`、`solution`、`calculation`、`proof` | 简答、解答、计算、证明 |
| `essay`、`analysis`、`translation`、`drawing`、`open` | 写作、材料分析、翻译、作图、其他开放题 |

填空和主观题省略 `options`。填空判分忽略首尾空白及全角英数符号差异，区分大小写，不做代数等价推导。主观题在 `answer` 填参考答案，在 `explanation` 写分步解法或自评依据，配图可放在解析里。对照答案自评正确或错误，待评题暂不进入正确率。材料题、阅读理解和完形填空按可单独评分的小问建题，复用 `material` 并分配不同题号。

```json
{
  "id": "distance-1", "section": "有理数", "type": "fill", "rating": 1000,
  "tags": ["数轴", "绝对值"],
  "stem": "数轴上表示 −3 和 4 的点到原点的距离依次为多少？",
  "answer": "3；4", "blanks": [["3", "三"], ["4", "四"]],
  "explanation": "到原点的距离分别为 |−3| 和 |4|。"
}
```

## 知识点类型

每题的 `tags` 是数组。普通标签可以只写名称，例如 `["数轴","绝对值"]`。分类标签用对象表示，编号以英文字母或数字开头，允许英文字母、数字、短横线和下划线，最长 64 个字符。同一题中不能重复编号，同一题库内同一编号的名称与类型必须一致。题目外层的 `type` 是作答题型，标签内部的 `type` 是知识点类型。

旧版 `topic` 或 `topic`、`topicId`、`topicType` 三字段仍可导入，按单标签处理，不与新数组混用。用下面的命令转换副本。默认使用[知晴知识点目录](../knowledge/README.md)。运行 `python tools/bank.py topics 数轴 --subject 数学` 检索。可在输入中直接写 `"tags": ["cnm_004", "cnm_007"]`，工具会按目录编号展开并检查名称和类型。未匹配的普通名称仍作为文本标签。导入应用时不联网查目录，标准分类请使用展开后的对象。

```sh
python tools/bank.py tags original.json converted.json
```

需要其他目录时可加 `--catalog topics.json` 指定 JSON 数组。引用时在题库 `source` 和 `license` 保留作者、版本与 CC BY-NC 4.0 说明。图文题库转换后使用新 JSON 作为源文件 `bank.json` 再打包。

| 类型值 | 展示名 |
| --- | --- |
| `conceptual` | 概念 |
| `procedural` | 步骤 |
| `reasoning` | 推理 |
| `application` | 应用 |
| `modeling` | 建模 |

大学题可运行 `python tools/bank.py topics 幂集 --subject 离散数学 --type 步骤`。在源题写 `"tags": ["cnu_dm002"]`，通过 `tags` 或 `pack` 后得到 `"tags": [{"id":"cnu_dm002","name":"幂集的枚举","type":"procedural"}]`。应用可直接使用展开后的标签。大学知识点使用仓库自编的 [大学目录](../knowledge/university.jsonl)，可与中小学编号混用，工具会按实际引用补充来源。

以下字段展示了按 [cn-math-taxonomy](https://github.com/xiaoyang111222/cn-math-taxonomy/tree/41969a0318c1b48a28129480e7aba90e280f0a74) 设置的数学知识点。使用该目录时应保留原始署名与许可。制作自己的题库时也可采用自有编号。

```json
{
  "section": "数学 · 有理数",
  "type": "proof",
  "tags": [
    {"id": "cnm_004", "name": "数轴", "type": "conceptual"},
    {"id": "cnm_008", "name": "绝对值的化简与计算", "type": "procedural"}
  ],
  "rating": 950
}
```

「知识点与难度组卷」可以叠加章节、知识点类型、标签、题型与难度区间。选多个标签时，「匹配任一」取并集，「全部匹配」要求同一道题包含所有已选标签。一次命中多个标签仍只入卷一次。`rating` 必须是 800 至 4000 的整数，表示预计难度，知识点类型不决定分数。

## 图文题库

纯文字题库使用原来的 `<id>.json`，图文题库发布为一个 `<id>.zip`。打开支持图文包的知晴，在「导入 → 本地文件」选择整个 ZIP。阅读材料、题干、选项和解析中的图片均可离线查看。纯图片选项点图选择，点「放大」预览。仓库链接也支持图文包。

### 准备源文件

在工作区或仓库之外准备以下文件。源文件不要与正式题库一起发布，以免把未打包的 JSON 也识别成候选题库。

```text
source/
  bank.json
  LICENSE
  README.md
  info.toml
  images/
    triangle.png
    result.jpg
```

`bank.json` 沿用上文的题库字段。将 `[img:images/文件名]` 写在需要插图的位置，同一张图可以多次引用。例如以下为一道题的部分字段。

```json
{
  "stem": "图中与直角相对的边是哪条？\n[img:images/triangle.png]",
  "options": ["AB", "BC", "AC"],
  "explanation": "直角的对边是斜边。\n[img:images/result.jpg]"
}
```

图片选项可写成 `"[img:images/a.png]"`。每个选项单独放一张图，去掉原卷上的 A、B、C、D 字母，便于打乱顺序。共用图片写入每道相关题的 `material`，包内只保存一份。

- 仅使用本地 PNG 或 JPEG，后缀为小写 `.png`、`.jpg` 或 `.jpeg`。文件名以英文字母、数字、下划线或短横线开始，其余字符还可以用点号。只允许 `images/` 下的直接子文件。
- 单图最多 8 MiB、1600 万像素，整包解压后最多 256 MiB、2 万个文件。仓库继续遵守总量 64 MiB、最多 23 本及 16 个 ZIP 的限制。
- `LICENSE` 和 JSON 内的 `license` 保持一致。`info.toml` 可选。保留配图来源和授权说明。原行测专包 `errrc-xingce.zip` 继续使用原有路径与许可。

### 打包并校验

在题库仓库根目录运行。将 `../source` 换成自己的源目录。

```sh
python tools/bank.py pack ../source
python tools/bank.py check
```

工具仅打包实际引用的文件。生成的目录为 `<id>/`，包含 `<id>.zip`、`README.md`、`LICENSE` 和可选的 `info.toml`。ZIP 根目录只有 `bank.json`、`LICENSE` 和引用的 `images/` 文件。再次执行会更新同名包。可追加 `--root 目标目录` 指定输出位置。导入时知晴会解码校验图片。

自建离线版可将已校验的 JSON 或图文 ZIP 放入知晴源码的 `banks/`，执行 `go build -tags bundled .`。发布作品前请确认题目和图片的授权范围。
