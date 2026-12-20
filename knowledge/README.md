# 知晴知识点目录

本仓库建库、打包和复核共用此目录。可直接说“按知晴知识点标注”。[topics.jsonl](topics.jsonl) 每行一个知识点，覆盖 13 门学科。[types.toml](types.toml) 提供五类标签、科目、版本和校验值。题目的 `type` 是作答题型，`tags` 内的 `type` 是知识点类型。

| 类型 | 含义 | 知识点数 |
| --- | --- | ---: |
| `conceptual` | 概念 | 1676 |
| `procedural` | 步骤 | 902 |
| `reasoning` | 推理 | 983 |
| `application` | 应用 | 767 |
| `modeling` | 建模 | 94 |

在仓库根目录检索，使用 `--grade` 或 `--type` 可进一步缩小范围。

```shell
python tools/bank.py topics 绝对值 --subject 数学
python tools/bank.py topics cnm_004
python tools/bank.py tags original.json converted.json
```

在源题里写 `"tags": ["cnm_004","cnm_008"]`。运行 `tags` 或图文 `pack` 会自动展开成带 `id`、`name`、`type` 的对象，自动在题库来源中附上目录署名和许可，发布包不需要联网查表。普通文字标签和自有分类可并用。目录缺项时使用自编编号，勿冒用目录编号。详见[建库指南](../docs/FORMAT.md)。

## 数据来源与许可

原作者为 [xiaoyang111222](https://github.com/xiaoyang111222)。数据来自 [cn-math-taxonomy 的固定版本](https://github.com/xiaoyang111222/cn-math-taxonomy/blob/41969a0318c1b48a28129480e7aba90e280f0a74/data/topics.json)，保留 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 署名及非商业使用条件，另见[上游许可](https://github.com/xiaoyang111222/cn-math-taxonomy/blob/41969a0318c1b48a28129480e7aba90e280f0a74/LICENSE)。转换时移除了诊断题字段，补齐默认学科 math，改为 JSON Lines，保留原知识点编号、名称和分类。原始数据不适用本仓库工具的 AGPL v3。引用时请保留原作者、来源链接、许可和修改说明。
