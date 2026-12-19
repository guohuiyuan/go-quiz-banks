from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from bank import create, scan, validate


class BankTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        folder = create(self.root, "math", "数学", "老师", "仅限练习", "初中")
        self.file = folder / "math.json"
        self.bank = json.loads(self.file.read_text("utf8"))

    def test_multiple(self):
        create(self.root, "science", "科学", "老师", "仅限练习", "高中")
        self.assertEqual([x["id"] for x in scan(self.root)], ["math", "science"])
        with self.assertRaises(FileExistsError):
            create(self.root, "math", "重复", "老师", "仅限练习", "高中")

    def test_duplicate_or_conflicting_rating(self):
        q = self.bank["questions"][0]
        copy = q.copy()
        self.bank["questions"].append(copy)
        with self.assertRaisesRegex(ValueError, "同卷"):
            validate(self.bank)
        copy["paper"] = "练习二"
        self.assertEqual(len(validate(self.bank)[0]), 3)
        copy["rating"] = 1700
        with self.assertRaisesRegex(ValueError, "跨卷"):
            validate(self.bank)

    def test_question(self):
        q = self.bank["questions"][0]
        for field, values in {
            "answer": ["BA", "AA", "a", "E", ""],
            "rating": [799, 4001, 980.0, "900"],
            "options": [[], ["", "A"]],
            "id": ["constructor", "a/b"],
            "stem": ["[img:foo]", "  "],
        }.items():
            for bad in values:
                with (
                    self.subTest(field=field, bad=bad),
                    self.assertRaisesRegex(ValueError, "第 1 题"),
                ):
                    validate({**self.bank, "questions": [{**q, field: bad}]})

    def test_mismatch(self):
        (self.file.parent / "LICENSE").write_text("different", "utf8")
        with self.assertRaisesRegex(ValueError, "LICENSE"):
            scan(self.root)

    def test_ranges(self):
        for q, r in zip(self.bank["questions"], [1700, 1701, 2001]):
            q["rating"] = r
        self.file.write_text(json.dumps(self.bank), "utf8")
        self.assertEqual(scan(self.root)[0]["bins"], [1, 2])

    def test_identity(self):
        for key, value in [
            ("source", "ERRRC"),
            ("id", "errrc-xingce"),
            ("license", ""),
            ("questions", []),
        ]:
            with self.assertRaises(ValueError):
                validate({**self.bank, key: value})


if __name__ == "__main__":
    unittest.main()
