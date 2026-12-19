# 晴题 · 原创题库

配合 [go-quiz](https://github.com/guohuiyuan/go-quiz) 使用。每个 JSON 文件是一套可独立练习、组卷和导出作品的题库。

| 题库 | 题量 | 范围 |
| --- | ---: | --- |
| [行测轻练](aptitude.json) | 24 | 数量关系、判断推理、常识、言语、资料分析 |
| [初中数学](junior-math.json) | 8 | 代数、几何 |

下载 JSON 后在晴题中点「导入」。也可以在程序仓库运行 `go run . -import 路径 -export 题库ID`。这两套题为原创练习，不是历年考试原卷。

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
      "level": 2,
      "stem": "物体做匀速直线运动，速度为 3 m/s。4 秒内的路程是多少？",
      "options": ["7 m", "12 m", "16 m", "24 m"],
      "answer": "B",
      "explanation": "路程为 3 × 4 = 12 米。"
    }
  ]
}
```

- 顶层 `id` 使用 2–48 位小写字母、数字或短横线，以字母开头。`title`、`source` 和 `license` 必填。题目使用纯文本。
- `level` 为 1–8 的整数。1–2 基础，3–5 进阶，6–8 挑战。建议按知识点数量、推理步骤和干扰项强度定级。这是编辑建议，允许用户本地校准。
- `options` 为 2–8 个非空选项。`answer` 按字母顺序填写，单选如 `B`，多选如 `AC`，判断题可用「正确」「错误」两项。
- 可选 `paper` 标明卷名，`topic` 记录考点，`material` 存放共用阅读材料。为方便移动端阅读，尽量提供简短清楚的解析。

仅接受有权按 [AGPL v3](LICENSE) 分发的内容。请勿提交禁止二次分发的真题、个人数据库或学习记录。
