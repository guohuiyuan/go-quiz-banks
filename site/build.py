"""Only publish the listed original banks. Leave licensed archives in GitHub."""
from html import escape
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

base = Path(__file__).resolve().parents[1]
app = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else base/"player"
out = Path(sys.argv[2]).resolve() if len(sys.argv)>2 else base/"public"
out.mkdir(parents=True, exist_ok=False)
for asset in ("logo.png", "spring.png"):
    shutil.copyfile(app/"web"/asset, out/asset)
shutil.copyfile(app/"LICENSE",out/"LICENSE")
cards=[]
with tempfile.TemporaryDirectory() as temp:
    temp=Path(temp)
    exe=temp/"quiz.exe"
    subprocess.run(["go","build","-tags","server","-o",exe,"."],cwd=app,check=True)
    for path in ("aptitude.json","junior-math.json"):
        data=json.loads((base/path).read_text("utf8"))
        slug=data["id"]
        assert slug==Path(path).stem
        subprocess.run([exe,"-db",temp/"build.db","-import",base/path,
                        "-export",slug,"-out",temp],check=True)
        with ZipFile(temp/slug/"bilibili.zip") as pkg:
            pkg.extractall(out/slug)
        shutil.copyfile(base/path, out/path)
        topics=" · ".join(dict.fromkeys(q["section"] for q in data["questions"]))
        cards.append(f'''<article><small>原创练习　·　{len(data["questions"])} 题</small>
          <h2>{escape(data["title"])}</h2><p>{escape(topics)}</p>
          <nav><a class="go" href="./{slug}/">在线刷题　→</a>
          <a href="./{path}" download>下载 JSON</a></nav></article>''')
with ZipFile(base/"xingce"/"errrc-xingce.zip") as z:
    qs=json.loads(z.read("bank.json"))["questions"]
    count=len(qs)
    unique=len({q["id"] for q in qs})
    papers=len({q["paper"] for q in qs})
template=(base/"site/index.html").read_text("utf8")
index=template.replace("<!-- originals -->","".join(cards)).replace("<!-- size -->",
       f"{papers} 套卷 · {count:,} 题次 · 去重 {unique:,} 题")
(out/"index.html").write_text(index,encoding="utf8")
assert not list(out.rglob("*.zip"))
