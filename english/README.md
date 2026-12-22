# 考研英语客观题

| 题库 | 年份 | 套数 | 题数 |
| --- | --- | ---: | ---: |
| [考研英语一](../english-one/) | 2002、2010–2026 | 18 | 805 |
| [考研英语二](../english-two/) | 2010–2025 | 16 | 720 |

两套题库来自 [wssfk12138 的英语刷题机](https://github.com/wssfk12138/android-english-multiple-choice-practice-machine)。在知晴「导入 → 链接导入」选择英语一或英语二即可。题库页可按「资料出处」选择年份文件，并用「阅读理解」等关键词缩小范围。

[篇目表](passages.tsv)按试卷、年份记录中文主题，依次为完形填空、四篇阅读和 Part B。2002 年英语一没有 Part B。每篇对应一个练习专题，标题仅用于导航。

上游题包标注 `NOASSERTION`，原有内容不适用本项目代码许可。两套题库经确认可在本仓库公开提供，保留原许可和署名。下载者应遵守各题库的许可条件。原版许可分别见[英语一](../english-one/LICENSE.txt)、[英语二](../english-two/LICENSE.txt)。本项目由 guohuiyuan 独立创作并有权授权的转换工具、整理与说明采用 [AGPL v3](../LICENSE)。

## 复核转换结果

在 go-quiz-banks 根目录使用支持 ESQ 和资料出处的知晴程序运行以下命令。脚本核对[上游题包的 SHA-256](sources.toml)，在临时数据库中转换并比较两份 JSON。不会覆盖已有改动。

```powershell
python tools/english.py "C:\路径\知晴.exe"
```

已下载原始 ESQ 文件时，可追加 `--files "C:\题包目录"` 离线复核。
