from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from bank import create, scan, validate, pack, load
from base64 import b64decode
from zipfile import ZipFile


class DirectoryTest(unittest.TestCase):
    def test_xingce_paper_index(self):
        root = Path(__file__).resolve().parents[1]
        with ZipFile(root / "xingce/errrc-xingce.zip") as archive:
            bank = json.loads(archive.read("bank.json"))
        questions, parts = bank["questions"], bank["paperIndex"]
        self.assertEqual(len(questions), 3370)
        self.assertEqual(len({q["id"] for q in questions}), len(questions))
        self.assertEqual(len({part["paper"] for part in parts}), 72)
        self.assertEqual(len({part["ocrSource"] for part in parts}), 431)
        self.assertEqual(sum(len(part["ids"]) for part in parts), 8418)
        self.assertEqual(sum(len(part.get("materials", {})) for part in parts), 206)
        validate(bank, exam=True)
        parts[0]["ids"].append(parts[0]["ids"][0])
        with self.assertRaisesRegex(ValueError, "重复"):
            validate(bank, exam=True)

    def test_english_downloads(self):
        root = Path(__file__).resolve().parents[1]
        readme = (root / "README.md").read_text("utf8")
        self.assertNotIn("/practice/esq-", readme)
        for n, name in enumerate(("english-one", "english-two"), 1):
            self.assertFalse(list((root / name).glob("esq-*.json")))
            self.assertEqual(readme.count(f"<!-- bank:kaoyan-en{n} -->"), 1)
            self.assertIn(f"/practice/kaoyan-en{n}/", readme)

    def test_published_sections(self):
        import hashlib
        from collections import Counter

        root = Path(__file__).resolve().parents[1]
        for folder in ("huanggang", "junior-picks", "xingce"):
            with self.subTest(folder=folder):
                path = root / folder
                doc = (path / "README.md").read_text("utf8")
                archive = next(path.glob("*.zip"))
                self.assertIn(hashlib.sha256(archive.read_bytes()).hexdigest(), doc)
                with ZipFile(archive) as z:
                    bank = json.loads(z.read("bank.json"))
                sections = {}
                for q in bank["questions"]:
                    self.assertTrue(q["ocrSource"].strip())
                    self.assertIn(" · ", q["section"])
                    self.assertEqual(sections.setdefault(q["id"], q["section"]), q["section"])
                counts = Counter(sections.values())
                self.assertIn(f"共 {len(counts)} 个专题。", doc)
                for label, count in counts.items():
                    group, topic = label.split(" · ", 1)
                    table = doc.split(f"<summary>{group} · ", 1)[1].split("</details>", 1)[0]
                    self.assertIn(f"| {topic} | {count} |", table)


class BankTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        folder = create(self.root, "math", "数学", "老师", "仅限练习", "初中")
        self.file = folder / "math.json"
        self.bank = json.loads(self.file.read_text("utf8"))

    def test_source_catalog_is_not_a_bank(self):
        folder = self.root / "gongkao"
        folder.mkdir()
        (folder / "expansion.json").write_text('{"books":[]}', "utf8")
        self.assertEqual([x["id"] for x in scan(self.root)], ["math"])
        (folder / "incomplete.json").write_text("{}", "utf8")
        with self.assertRaisesRegex(ValueError, "incomplete.json"):
            scan(self.root)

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
            "ocrSource": [[], "  ", "[img:x]", "a" * 513],
            "unit": [1], "unitType": [[]], "points": [-1, 1001, True],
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

    def test_illustrated(self):
        src = self.root / "source"
        (src / "images").mkdir(parents=True)
        image = b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
        )
        (src / "images/one.png").write_bytes(image)
        (src / "images/private.png").write_bytes(b"do not export")
        (src / "LICENSE").write_text(self.bank["license"], "utf8")
        (src / "README.md").write_text("图文题库", "utf8")
        token = "[img:images/one.png]"
        q = self.bank["questions"][0]
        q.update(material=token, stem=token, explanation=token, options=["甲", token])

        def build():
            (src / "bank.json").write_text(json.dumps(self.bank), "utf8")
            return pack(src, self.root / "dist")

        out = build()
        self.assertEqual(scan(self.root / "dist")[0]["count"], 3)
        with ZipFile(out) as z:
            self.assertEqual(
                set(z.namelist()), {"LICENSE", "bank.json", "images/one.png"}
            )
            self.assertEqual(z.read("images/one.png"), image)
        before = out.read_bytes()
        for text in [
            "[img:images/missing.png]",
            "[img:../secret.png]",
            "[img:images/one.png",
            "[img:images/private.png]",
            "[img:https://example.org/a.jpg]",
            "[img:images/a.svg]",
        ]:
            q["stem"] = text
            with self.assertRaises(ValueError):
                build()
            self.assertEqual(before, out.read_bytes())
        with ZipFile(out, "a") as z:
            z.writestr("unrelated.txt", "extra")
        with self.assertRaises(ValueError):
            load(out)

    def test_knowledge_types(self):
        q = self.bank["questions"][0]
        q.pop("tags", None)
        q.update(topicId="cnm_008", topicType="procedural", topic="绝对值的化简与计算")
        validate(self.bank)
        for part in (
            {"topicId": ""},
            {"topicType": "判断"},
            {"topic": ""},
            {"topicId": "../file"},
        ):
            with self.assertRaises(ValueError):
                validate({**self.bank, "questions": [{**q, **part}]})
        q2 = {**q, "id": "q2", "topicType": "reasoning"}
        with self.assertRaisesRegex(ValueError, "类型不一致"):
            validate({**self.bank, "questions": [q, q2]})

    def test_tags_and_written(self):
        from bank import convert_tags

        q = self.bank["questions"][0]
        q.pop("options")
        q.update(
            type="fill", answer="4，5", blanks=[["4", "四"], ["5"]], tags=["a", "b"]
        )
        catalog = self.root / "topics.json"
        rows = [dict(name=k.upper(), id=k, type="conceptual") for k in q["tags"]]
        catalog.write_text(json.dumps(rows))
        self.file.write_text(json.dumps(self.bank))
        dest = self.root / "out.json"
        convert_tags(self.file, dest, catalog)
        self.assertEqual(
            json.loads(dest.read_text("utf8"))["questions"][0]["tags"], rows
        )
        for patch in (
            dict(blanks=[[]]),
            dict(tags=[rows[0]] * 2),
            dict(tags=[{}]),
            dict(type="proof"),
            dict(tags=[dict(name="错", id="bad")]),
        ):
            with self.assertRaises(ValueError):
                validate({**self.bank, "questions": [{**q, **patch}]})
        q.pop("blanks")
        q.update(type="proof", answer="略")
        validate(self.bank)

    def test_published_catalog_identity(self):
        q = self.bank["questions"][0]
        q["tags"] = [dict(id="cnm_004", name="数轴", type="conceptual")]
        validate(self.bank)
        q["tags"][0]["name"] = "相反数"
        with self.assertRaisesRegex(ValueError, "本地知识点目录"):
            validate(self.bank)

    def test_local_catalog(self):
        from bank import find_topics, local_catalog, convert_tags

        self.assertEqual(sum(not k.startswith("cnu_") for k in local_catalog()), 4422)
        self.assertIn(
            "cnm_008", [t["id"] for t in find_topics("绝对值", "数学", 7, "步骤")]
        )
        self.bank["questions"][0]["tags"] = ["cnm_004", "cnm_008", "普通标签"]
        self.file.write_text(json.dumps(self.bank))
        dest = self.root / "converted.json"
        convert_tags(self.file, dest)
        tags = json.loads(dest.read_text("utf8"))["questions"][0]["tags"]
        self.assertEqual(
            [t.get("type") for t in tags], ["conceptual", "procedural", None]
        )
        obj = json.loads(dest.read_text("utf8"))
        from bank import migrate_tags

        migrate_tags(obj, local_catalog())
        self.assertEqual(obj["source"].count("CC BY-NC 4.0"), 1)
        self.assertIn("xiaoyang111222/cn-math-taxonomy", obj["source"])
        self.bank["questions"][0]["tags"] = ["cnm_999999"]
        self.file.write_text(json.dumps(self.bank))
        with self.assertRaisesRegex(ValueError, "找不到"):
            convert_tags(self.file, self.root / "bad.json")

    def test_university_tags(self):
        from bank import find_topics, local_catalog, migrate_tags

        catalog = local_catalog()
        topics = [t for k, t in catalog.items() if k.startswith("cnu_")]
        self.assertGreater(len(topics), 4000)
        self.assertEqual(len({t["name"] for t in topics}), len(topics))
        self.assertTrue(all(13 <= t["grade"] <= 16 for t in topics))
        self.assertIn("cnu_dm002", [t["id"] for t in find_topics("幂集", "离散数学", 13, "步骤")])
        q = self.bank["questions"][0]
        q["tags"] = ["cnu_dm002"]
        migrate_tags(self.bank, catalog)
        self.assertEqual(q["tags"][0], dict(id="cnu_dm002", name="幂集的枚举", type="procedural"))
        self.assertNotIn("cn-math-taxonomy", self.bank["source"])
        q["tags"].append("cnm_004")
        for _ in range(2):
            migrate_tags(self.bank, catalog)
        self.assertEqual(self.bank["source"].count("university.jsonl"), 1)
        self.assertEqual(self.bank["source"].count("CC BY-NC 4.0"), 1)
        q["tags"] = ["cnu_dm99999"]
        with self.assertRaisesRegex(ValueError, "找不到"):
            migrate_tags(self.bank, catalog)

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
