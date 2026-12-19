# 晴题 · 题库

[打开题库站，在线刷题或下载题库](https://guohuiyuan.github.io/go-quiz-banks/)

配合 [go-quiz](https://github.com/guohuiyuan/go-quiz) 使用。原创题库可独立练习、组卷和打包。授权收录的行测真题另附原许可。

在新版晴题中点击「导入 → 链接导入」，粘贴 `https://github.com/guohuiyuan/go-quiz-banks`，点「一键导入」即可同时安装下面三个题库。无需填写子目录或逐个选择。GitHub 直连不畅时可以切换镜像。若只需要单个文件，可按下文下载。

| 题库 | 题量 | 范围 |
| --- | ---: | --- |
| [行测轻练](aptitude.json) | 24 | 数量关系、判断推理、常识、言语、资料分析 |
| [初中数学](junior-math.json) | 8 | 代数、几何 |
| [行测真题 · ERRRC](xingce/) | 8,418 题次，去重 3,370 题 | 2025–2026 年 72 套卷，含配图和解析 |

**行测真题** 请直接[下载转换版 ZIP](https://raw.githubusercontent.com/guohuiyuan/go-quiz-banks/main/xingce/errrc-xingce.zip) 并在新版晴题导入。该目录适用 [ERRRC 的原许可](xingce/LICENSE)，不适用根目录的 AGPL v3。仅供个人非商业学习，未经另行授权禁止二次分发。

**行测轻练、初中数学** 下载 JSON 后在晴题中点「导入」。也可以在程序仓库运行 `go run . -import 路径 -export 题库ID`。这两套题为原创练习，不是历年考试原卷。

## 新增题库

复制下例，按科目指定稳定的英文 ID，如 `senior-physics`。题目编号在同一套卷中唯一。跨卷共用编号表示同一道题，练习去重并共享统计。同一 ID 重新导入会覆盖旧题库。

```json
{
  "id": "senior-physics",
  "title": "高中物理",
  "source": "https://github.com/guohuiyuan/go-quiz-banks",
  "license": "AGPL-3.0-only",
  "questions": [
    {
      "id": "q1",
      "section": "运动学",
      "rating": 1150,
      "stem": "物体做匀速直线运动，速度为 3 m/s。4 秒内的路程是多少？",
      "options": ["7 m", "12 m", "16 m", "24 m"],
      "answer": "B",
      "explanation": "路程为 3 × 4 = 12 米。"
    }
  ]
}
```

- 顶层 `id` 使用 2–48 位小写字母、数字或短横线，以字母开头。`title`、`source` 和 `license` 必填。题目使用纯文本。
- `rating` 是 800–4000 的整数，越大越难。晴题按 ≤1700、1701–2000、>2000 提供快捷分段，也支持任意闭区间。沿用同一题号的各卷须填写一致的分数。建议按知识点数量、推理步骤和干扰项强度定级。分值为编辑估计，供同一题库内选题，可在本地校准。训练顺序参考[如何科学刷题](https://leetcode.cn/discuss/post/3141566/ru-he-ke-xue-shua-ti-by-endlesscheng-q3yd/)。
- `options` 为 2–8 个非空选项。`answer` 按字母顺序填写，单选如 `B`，多选如 `AC`，判断题可用「正确」「错误」两项。
- 可选 `paper` 标明卷名，`topic` 记录考点，`material` 存放共用阅读材料。为方便移动端阅读，尽量提供简短清楚的解析。

原创题库的外部投稿仅接受有权按 [AGPL v3](LICENSE) 分发的内容。请勿提交禁止二次分发的真题、个人数据库或学习记录。
