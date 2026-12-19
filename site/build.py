"""Publish just the licensed, attributed exam bank. Never publish the repo root."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

base = Path(__file__).resolve().parents[1]
app = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else base/"player"
out = Path(sys.argv[2]).resolve() if len(sys.argv)>2 else base/"public"
out.mkdir(parents=True, exist_ok=False)
source = base/"xingce/errrc-xingce.zip"
with ZipFile(source) as z:
    bank = json.loads(z.read("bank.json"))
    assert bank["id"]=="errrc-xingce"
    assert bank["license"].encode()==z.read("LICENSE")
    license_text=z.read("LICENSE")
with tempfile.TemporaryDirectory() as temp:
    temp=Path(temp)
    exe=temp/"quiz.exe"
    subprocess.run(["go","build","-tags","server","-o",exe,"."],cwd=app,check=True)
    subprocess.run([exe,"-db",temp/"build.db","-import",source,"-licensed",
                    "-export",bank["id"],"-out",temp],check=True)
    with ZipFile(temp/bank["id"]/"bilibili.zip") as pkg:
        assert pkg.testzip() is None
        assert b"ERRRC/xingcezhenti" in pkg.read("bank.js")
        pkg.extractall(out)
(out/"LICENSE-ERRRC.txt").write_bytes(license_text)
index=out/"index.html"
index.write_text(index.read_text("utf8").replace("知晴 · Go Quiz","行测真题 · 知晴"),encoding="utf8")
app_js=out/"app.js"
text=app_js.read_text("utf8").replace("initToy();","")
text=text.replace("<footer>知晴",'''<footer><a href="https://github.com/guohuiyuan/go-quiz-banks">下载题库</a>　·　<a href="https://github.com/guohuiyuan/go-quiz">知晴源码</a>　·　<a href="./LICENSE-ERRRC.txt">行测原许可</a><br>知晴''')
app_js.write_text(text,encoding="utf8")
assert not list(out.rglob("*.zip"))
