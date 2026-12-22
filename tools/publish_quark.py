"""Stage explicit bank files locally, then publish just those files via gh2pan."""
import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

from bank import load


def digest(path):
    with path.open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def update_readme(path, items):
    text = path.read_text("utf8")
    marker = "<!-- quark-banks:end -->"
    if text.count(marker) != 1:
        raise ValueError(f"未找到唯一的题库目录结束标记 {path}")
    for key, row in items.items():
        if not re.fullmatch(r"[A-Za-z0-9_-]+", key):
            raise ValueError("题库 ID 无效")
        tag = f"<!-- bank:{key} -->"
        name = row["title"].replace("|", r"\|").replace("\n", " ")
        line = f"| {name} | {row['count']:,} | [夸克下载]({row['link']}) | `{row['code']}` | {tag}"
        if tag in text:
            text = re.sub(r"(?m)^.*" + re.escape(tag) + r"$", lambda m: line, text)
        else:
            text = text.replace(marker, line + "\n" + marker)
    path.write_text(text, "utf8", newline="\n")


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("files", nargs="+", type=Path)
    args.add_argument("--gh2pan", type=Path, required=True, help="gh2pan repository root")
    args.add_argument("--archive", type=Path, default=Path.home() / "Documents" / "知晴题库归档")
    args.add_argument("--batch", required=True, help="new folder for this immutable snapshot")
    args.add_argument("--readme", type=Path, action="append", default=[], help="update a marked README after successful upload")
    args.add_argument("--publish", action="store_true", help="upload and create public links with passcodes")
    opt = args.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", opt.batch):
        args.error("批次只用字母、数字、短横线和下划线")
    if any(p.stat().st_size > 64 << 20 or p.suffix not in {".json", ".zip"} for p in opt.files):
        args.error("仅支持单个文件不超过 64 MiB 的 ZIP 和 JSON 题库")
    items = [load(p.resolve()) for p in opt.files]
    if len({i["id"] for i in items}) != len(items):
        args.error("题库 ID 重复")
    if len({i["path"].name.lower() for i in items}) != len(items):
        args.error("同批次文件名不能重复")
    if any(not re.fullmatch(r"[A-Za-z0-9_-]+", i["id"]) for i in items):
        args.error("题库 ID 只支持字母、数字、短横线和下划线")
    base = opt.archive.resolve() / opt.batch
    dest = "/b站分享/guohuiyuan/go-quiz-banks/" + opt.batch
    print(f"{len(items)} 个题库 · {sum(i['path'].stat().st_size for i in items)/1048576:.2f} MiB")
    print(base, dest)
    for item in items:
        print(item["title"], item["unique"], item["path"].name, item["path"].stat().st_size)
    if not opt.publish:
        return
    sys.path.insert(0, str(opt.gh2pan.resolve() / "scripts"))
    from kuakecli import Kuake, KuakeError
    from gh2pan import link_with_pwd
    base.mkdir(parents=True, exist_ok=True)
    report = base / "links.json"
    done = json.loads(report.read_text("utf8")) if report.exists() else {}
    for item in items:
        src = item["path"]
        folder = base / item["id"]
        folder.mkdir(exist_ok=True)
        for path in [src, src.parent / "LICENSE", src.parent / "README.md", src.parent / "info.toml"]:
            if not path.exists():
                continue
            saved = folder / path.name
            if saved.exists() and digest(saved) != digest(path):
                sys.exit("本地已存在不同版本，请换用新批次")
            if not saved.exists():
                shutil.copy2(path, saved)
        item["path"] = folder / src.name
    drive = Kuake()
    step = "登录夸克"
    try:
        drive.user()
        step = "创建目录"
        drive.ensure_dir(dest)
        remote = drive.list_dir(dest)
        for item in items:
            local = item["path"]
            key = item["id"]
            sha = digest(local)
            target = dest + "/" + local.name
            step = "上传 " + local.name
            if local.name not in remote:
                drive.upload(local, target)
                done.pop(key, None)
            info = drive.info(target)
            if int(info.get("size", -1)) != local.stat().st_size:
                sys.exit("远端文件大小不一致，请检查 " + target)
            if info.get("md5") and info["md5"].lower() != hashlib.md5(local.read_bytes(), usedforsecurity=False).hexdigest():
                sys.exit("远端文件内容不一致，请使用新批次")
            if key in done and done[key]["sha256"] != sha:
                sys.exit("已有其他版本的分享记录，请使用新批次")
            if key not in done:
                step = "创建带码分享 " + local.name
                share = drive.share(target, passcode=True)
                code = share.get("passcode")
                url = share.get("share_url")
                if not code or not url or not url.startswith("https://pan.quark.cn/s/"):
                    sys.exit("未取得带提取码的夸克链接 " + local.name)
                done[key] = dict(title=item["title"], count=item["unique"], file=local.name,
                                 sha256=sha, link=link_with_pwd(url, code), code=code)
                tmp = report.with_suffix(".tmp")
                tmp.write_text(json.dumps(done, ensure_ascii=False, indent=2), "utf8")
                tmp.replace(report)
            row = done[key]
            print(f"| {row['title']} | {row['count']:,} | [夸克下载]({row['link']}) | `{row['code']}` |", flush=True)
        catalog = base / "links.md"
        catalog.write_text(f"# 题库归档 · {opt.batch}\n\n夸克目录 `{dest}`\n\n"
                           "| 题库 | 去重题数 | 分享链接 | 提取码 |\n| --- | ---: | --- | --- |\n"
                           "<!-- quark-banks:end -->\n", "utf8")
        update_readme(catalog, done)
        for path in opt.readme:
            update_readme(path, {item["id"]: done[item["id"]] for item in items})
    except KuakeError:
        sys.exit(step + "失败，请运行 gh2pan doctor 检查登录状态和网络。")


if __name__ == "__main__":
    main()
