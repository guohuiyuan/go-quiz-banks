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

每本题库用一个顶层目录，推荐与题库 ID 同名。文件名必须是 `<id>.json`。`README.md` 说明覆盖范围、作者和版本。可选 `info.toml` 为书架提供文字，省略时分类为「综合」，章节、题量与难度由程序计算。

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
      "topic": "速度",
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
| `paper`、`topic`、`material` | 可选，分别表示试卷名、知识点与公共材料。共用材料要写入每个相关题目 |
| `rating` | 800–4000 的整数，越大越难。书架按 ≤1700、1701–2000、>2000 分组 |
| `options` | 2–8 个非空字符串，不用写 A、B 前缀。判断题使用 `["正确","错误"]` |
| `answer` | 单选用 `"B"`，多选用 `"AC"`，判断用 `"A"` 或 `"B"`。按字母升序，不重复，不超过选项数 |

同一题库内，`paper` 与题目 `id` 的组合必须唯一。跨卷复用同一题号时难度必须相同，进度、错题和收藏会共享。不要用旧题号指代新题。更新同一本题库应保持题库 ID 不变，替换题库前请注意知晴的历史试卷和进行中练习提示。

## 图文与发布

普通题库使用纯文本 JSON。`errrc-xingce` 和带图 ZIP 为现有行测专用格式，带有完整原许可和配图，不能把普通 JSON 直接压成 ZIP。模板不包含行测、个人数据或 Pages 发布配置。

自建离线版可把已校验的 JSON 放入 [知晴源码的 banks 目录](https://github.com/guohuiyuan/go-quiz/tree/main/banks)，执行 `go build -tags bundled .`。GitHub Release 默认空库。要单独导出作品，在知晴「题库 → 按平台打包」选择有权发布的内容。
