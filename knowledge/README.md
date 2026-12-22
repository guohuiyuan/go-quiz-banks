# 知晴知识点目录

本仓库建库、打包和复核共用两份离线目录。每行一个知识点。[中小学目录](topics.jsonl) 覆盖 13 门学科，[大学目录](university.jsonl) 覆盖 15 门数学与计算机课程。[types.toml](types.toml) 提供五类标签、科目、独立版本和校验值。题目的 `type` 是作答题型，`tags` 内的 `type` 是知识点类型。

| 类型 | 含义 | 中小学 | 大学 |
| --- | --- | ---: | ---: |
| `conceptual` | 概念 | 1676 | 605 |
| `procedural` | 步骤 | 902 | 1882 |
| `reasoning` | 推理 | 983 | 1355 |
| `application` | 应用 | 767 | 390 |
| `modeling` | 建模 | 94 | 203 |
| 合计 | | 4422 | 4435 |

在仓库根目录检索，使用 `--grade` 或 `--type` 可进一步缩小范围。

```shell
python tools/bank.py topics 绝对值 --subject 数学
python tools/bank.py topics cnm_004
python tools/bank.py topics 幂集 --subject 离散数学 --grade 13 --type 步骤
python tools/bank.py topics 第二范式 --subject u_db
python tools/bank.py tags original.json converted.json
```

在源题里写 `"tags": ["cnm_004","cnm_008"]`。运行 `tags` 或图文 `pack` 会自动展开成带 `id`、`name`、`type` 的对象，自动在题库来源中附上目录署名和许可，发布包不需要联网查表。普通文字标签和自有分类可并用。目录缺项时使用自编编号，勿冒用目录编号。详见[建库指南](../docs/FORMAT.md)。

## 大学目录的复用

编号如 `cnu_dm002`，由 `cnu_`、课程代码和三位序号构成。课程内按章组织，可分别标注同一对象的不同考查内容，例如“幂集的枚举”和“幂集的包含关系”。选题时按主要解题步骤匹配，避免给一道题堆叠整个章节的标签。目录自编，沿用仓库 [AGPL v3](../LICENSE)，不代表学校教学大纲。学年 `grade` 以 13–16 代表建议开课年级大一至大四，第一版使用 13–15。学期不作细分。`standards` 留空表示未绑定外部标准。

| 课程 | 编号前缀 | 数量 | 课程 | 编号前缀 | 数量 |
| --- | --- | ---: | --- | --- | ---: |
| 离散数学 | cnu_dm | 377 | 数据库系统 | cnu_db | 462 |
| 近世代数 | cnu_aa | 211 | 算法设计与分析 | cnu_al | 361 |
| 高等数学 | cnu_ca | 680 | 数据结构 | cnu_ds | 324 |
| 线性代数 | cnu_la | 325 | 操作系统 | cnu_os | 266 |
| 概率论与数理统计 | cnu_ps | 403 | 计算机组成原理 | cnu_co | 234 |
| 逻辑推理 | cnu_lr | 129 | 计算机网络 | cnu_cn | 223 |
| 程序设计基础 | cnu_pl | 176 | 编译原理 | cnu_cp | 120 |
| 软件工程 | cnu_se | 144 | | | |

新条目用所在课程的下一个未用编号，已被题库引用的编号不重新分配。修改大学目录后更新 `[university]` 下的版本、条数和按 UTF-8、LF 换行计算的 SHA-256。添加课程时同步更新 `[university.subjects]`。校验、查找、标签转换和图文打包均读取这两份目录，按实际引用分别署名。

## 中小学数据来源与许可

原作者为 [xiaoyang111222](https://github.com/xiaoyang111222)。数据来自 [cn-math-taxonomy 的固定版本](https://github.com/xiaoyang111222/cn-math-taxonomy/blob/41969a0318c1b48a28129480e7aba90e280f0a74/data/topics.json)，保留 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 署名及非商业使用条件，另见[上游许可](https://github.com/xiaoyang111222/cn-math-taxonomy/blob/41969a0318c1b48a28129480e7aba90e280f0a74/LICENSE)。转换时移除了诊断题字段，补齐默认学科 math，改为 JSON Lines，保留原知识点编号、名称和分类。原始数据不适用本仓库工具的 AGPL v3。引用时请保留原作者、来源链接、许可和修改说明。
