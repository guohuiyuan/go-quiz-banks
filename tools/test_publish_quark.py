"""Verify the cloud-only release workflow without accessing a real account."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace

from publish_quark import main


class Publishing(unittest.TestCase):
    def test_preview_publish_and_resume(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            book = root / "demo.json"
            book.write_text("{}", "utf8")
            item = dict(id="demo", path=book, title="练习", unique=1)
            readmes = [root / "banks.md", root / "app.md"]
            for doc in readmes:
                doc.write_text("# 目录\n<!-- quark-banks:end -->\n", "utf8")
            archive = root / "archive"
            args = ["publish_quark.py", str(book), "--batch", "snap", "--gh2pan",
                    str(root), "--archive", str(archive)]
            for doc in readmes:
                args.extend(["--readme", str(doc)])
            drive = Mock()
            drive.list_dir.side_effect = [{}, {"demo.json": {}}]
            drive.info.return_value = {"size": 2}
            drive.share.return_value = {"share_url": "https://pan.quark.cn/s/abcdef", "passcode": "aB12"}
            modules = dict(kuakecli=SimpleNamespace(Kuake=lambda: drive, KuakeError=RuntimeError),
                           gh2pan=SimpleNamespace(link_with_pwd=lambda url, pwd: url + "?pwd=" + pwd))
            with patch("sys.argv", args), patch("sys.path", sys.path.copy()), \
                    patch.dict(sys.modules, modules), patch("publish_quark.load", return_value=item):
                main()
                self.assertFalse(archive.exists())
                drive.user.assert_not_called()
                args.append("--publish")
                main()
                main()
            drive.share.assert_called_once()
            drive.upload.assert_called_once()
            saved = archive / "snap"
            self.assertEqual((saved / "demo" / book.name).read_bytes(), book.read_bytes())
            row = json.loads((saved / "links.json").read_text("utf8"))["demo"]
            self.assertEqual(row["code"], "aB12")
            for doc in [*readmes, saved / "links.md"]:
                self.assertEqual(doc.read_text("utf8").count(row["link"]), 1)


if __name__ == "__main__":
    unittest.main()
