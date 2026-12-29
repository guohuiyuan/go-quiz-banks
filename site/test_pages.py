"""Check the actual shelf and exported player data before deploying Pages."""
import json
from pathlib import Path
import re
import sys
import unittest

OUT = Path(sys.argv.pop(1) if len(sys.argv) > 1 else "public")


class PublishedSite(unittest.TestCase):
    def test_shelf(self):
        for name in ("index.html", "catalog/index.html"):
            html = (OUT / name).read_text("utf8")
            self.assertNotIn("/practice/esq-", html)
            self.assertEqual(html.count("<article "), 30)
            online = re.findall(r'class="go" href="../practice/([^/]+)/"', html)
            self.assertEqual(len(set(online)), 6)
            for slug in online:
                self.assertTrue((OUT / "practice" / slug / "index.html").exists())
            codes = re.findall(r'class="passcode" value="(\w+)"', html)
            self.assertEqual(len(codes), 24)
            self.assertEqual(codes, re.findall(r'class="go" href="https://pan\.quark\.cn/s/\w+\?pwd=(\w+)"', html))

    def test_english(self):
        for n, old, size in [(1, "0e3c23eb01a6d00cde898de1", 52), (2, "a6de3009b6fe1283f0825854", 48)]:
            slug = f"kaoyan-en{n}"
            folder = OUT / "practice" / slug
            redirect = (folder.parent / ("esq-" + old) / "index.html").read_text("utf8")
            self.assertIn(f'content="0;url=../{slug}/"', redirect)
            script = (folder / "bank.js").read_text("utf8")
            data, _ = json.JSONDecoder().raw_decode(script.split("const packaged=", 1)[1])
            self.assertEqual(data["id"], slug)
            self.assertEqual(len(data["papers"]), 18)
            self.assertEqual(len({q["id"] for q in data["questions"]}), 18 * size)
            for number, paper in enumerate(data["papers"]):
                with self.subTest(paper=paper):
                    self.assertIn(str(2010 + number), paper)
                    qs = [data["questions"][i] for i, p in data["entries"] if p == number]
                    self.assertEqual(len(qs), size)
                    self.assertEqual(len({q["id"] for q in qs}), size)
                    for q in qs[40:45]:
                        self.assertTrue(q.get("unitType") == "part_b" or "Part B" in q["section"])
                    for q in qs[45:-2]:
                        self.assertTrue(q["type"] == "translation" or "翻译" in q["section"])
                    for q in qs[-2:]:
                        self.assertTrue(q["type"] == "essay" or "写作" in q["section"])


if __name__ == "__main__":
    unittest.main()
