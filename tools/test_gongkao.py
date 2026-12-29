"""Synthetic tests for paper boundaries, attachments and answer alignment."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import bank
from gongkao import parse, write_bank


def question(n, prompt, answer, number=None):
    return (
        f"### 第 {n} 题\n{prompt}\n\n<details><summary>第 {number or n} 题 · 答案与解析</summary>\n"
        f"**参考答案（示例）**\n{answer}\n**解析**\n示例说明\n**考点**：阅读、逻辑\n</details>\n"
    )


def convert(text, num=1, subject="行测"):
    row = dict(
        area="国考",
        path=f"国考/2025/{subject}-示例.md",
        subject=subject,
        question_anchors=num,
    )
    return dict(parse(text, row, lambda path, pic: "[img:images/test.png]"))


class CivilBankTest(unittest.TestCase):
    def test_context_ends_at_section(self):
        text = "| 言语 | 2 | 1–2 |\n| 常识 | 1 | 3–3 |\n## 材料 1\n阅读材料\n"
        text += question(1, "A、B 两组\nA. 甲\nB. 乙", "BA")
        text += question(2, "看图 ![](x.png)\nA. 甲\nB. 乙", "B")
        text += question(3, "常识题\nA. 甲\nB. 乙", "A")
        qs = convert(text, 3)
        self.assertEqual(qs[1]["answer"], "AB")
        self.assertIn("阅读材料", qs[2]["material"])
        self.assertIn("[img:images/test.png]", qs[2]["stem"])
        self.assertNotIn("material", qs[3])
        self.assertNotIn("示例说明", qs[1]["stem"])
        self.assertEqual(qs[1]["explanation"], "示例说明")

    def test_missing_and_mismatched(self):
        text = question(1, "题位保留", "").replace(
            "**参考答案（示例）**", "**答案状态：unknown**"
        )
        text += question(2, "测试\nA. 甲\nB. 乙", "A", 3)
        text += question(3, "测试\nA. 甲\nB. 乙", "C")
        text += question(4, "末题\nA. 甲\nB. 乙", "B")
        q = convert(text, 4)
        self.assertEqual(q[1], "来源只有缺题占位")
        self.assertEqual(q[2], "答案块未对齐")
        self.assertEqual(q[3], "答案与选项不匹配")
        self.assertEqual(q[4]["answer"], "B")

    def test_essay_materials_and_archive(self):
        text = "## 给定材料\n### 材料 1\n无关段落\n### 材料 2\n阅读内容\n## 题目\n"
        text += question(
            1,
            "写一篇文章（40分）\n关联材料：材料 2\n不超过800字。",
            "这是一段用于测试的作答示例，说明观点和论据。",
        )
        q = convert(text, subject="申论")[1]
        self.assertIn("阅读内容", q["material"])
        self.assertNotIn("无关段落", q["material"])
        self.assertEqual(q["type"], "essay")
        self.assertEqual(q["points"], 40)
        self.assertIn("800字", q["stem"])
        with TemporaryDirectory() as tmp:
            item = write_bank(Path(tmp), "gk-sl-test", "申论示例", [q], {})
            self.assertEqual(bank.load(Path(tmp) / item["file"])["count"], 1)


if __name__ == "__main__":
    unittest.main()
