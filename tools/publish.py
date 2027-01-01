#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Publish a FuVTT .fup plugin package to the fuvtt-plugins repository.

Usage:
  python tools/publish.py <path/to/plugin.fup> [--file cg-screen.fup]
                          [--enabled|--disabled] [--no-push] [--no-verify]
                          [--verify-timeout 150] [--repo-root DIR]

What it does:
  1. Validates the .fup (zip) and reads plugin.json (id, version, schema, modules).
  2. Copies it to plugins/<name>.fup (default name: plugin id with '_' -> '-').
  3. Updates plugins.json (entry url/sha256/size/version, generated_at UTC).
  4. Commits and pushes (unless --no-push / no remote).
  5. Polls the public relay URL until sha256 matches (edge cache ~60 s).
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
import zipfile

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:  # noqa: BLE001
    pass

RELAY = "https://fuvtt.cardcat.dpdns.org"
SCHEMA = "fus.plugin-sync.manifest.v1"
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,79}\.fup$")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_]*$")


def fail(msg, code=1):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(code)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_package(path):
    if not os.path.isfile(path):
        fail("找不到 .fup 文件: " + path)
    if os.path.getsize(path) > 64 * 1024 * 1024:
        fail(".fup 超过 64 MB 上限")
    if not zipfile.is_zipfile(path):
        fail("不是合法的 .fup（不是 zip）: " + path)
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        if "plugin.json" not in names:
            fail(".fup 缺少 plugin.json")
        if "content.pck" not in names:
            fail(".fup 缺少 content.pck")
        try:
            manifest = json.loads(z.read("plugin.json").decode("utf-8-sig"))
        except Exception as e:  # noqa: BLE001
            fail("plugin.json 解析失败: %s" % e)
    pid = str(manifest.get("id", "")).strip()
    version = str(manifest.get("version", "")).strip()
    if not ID_RE.match(pid):
        fail("plugin.json 的 id 非法（需小写字母/数字/下划线）: %r" % pid)
    if not version or not re.match(r"^[0-9A-Za-z][0-9A-Za-z._+-]*$", version):
        fail("plugin.json 的 version 非法: %r" % version)
    if "-dev" in version.lower():
        print("WARN: version 带 -dev，确认这是要发到公开生产清单的包: " + version)
    return manifest, pid, version


def load_index(root):
    p = os.path.join(root, "plugins.json")
    if not os.path.exists(p):
        return {"schema": SCHEMA, "generated_at": "", "plugins": []}
    with open(p, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    if data.get("schema") != SCHEMA:
        fail("plugins.json 的 schema 不是 %s" % SCHEMA)
    data.setdefault("plugins", [])
    return data


def git(root, *args, check=True):
    r = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        fail("git %s 失败:\n%s\n%s" % (" ".join(args), r.stdout.strip(), r.stderr.strip()))
    return r


def verify_public(name, sha, pid, version, timeout):
    deadline = time.time() + timeout
    last = ""
    while True:
        try:
            url = "%s/%s?t=%d" % (RELAY, name, int(time.time()))
            req = urllib.request.Request(url, headers={"User-Agent": "fuvtt-publish-verify/1.0", "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
            got = hashlib.sha256(data).hexdigest()
            idx = json.loads(urllib.request.urlopen(urllib.request.Request("%s/plugins.json?t=%d" % (RELAY, int(time.time())), headers={"Cache-Control": "no-cache"}), timeout=30).read().decode("utf-8"))
            ent = next((e for e in idx.get("plugins", []) if e.get("id") == pid), None)
            if got == sha and ent and ent.get("version") == version and ent.get("sha256") == sha:
                print("VERIFIED: %s/%s sha256=%s size=%d version=%s (清单与文件一致)" % (RELAY, name, sha, len(data), version))
                return True
            last = "直链 sha=%s len=%d; 清单条目=%s" % (got[:16], len(data), json.dumps(ent, ensure_ascii=False)[:200] if ent else "缺失")
        except Exception as e:  # noqa: BLE001
            last = "%s: %s" % (type(e).__name__, str(e)[:200])
        if time.time() >= deadline:
            print("NOT VERIFIED within %ss: %s" % (timeout, last), file=sys.stderr)
            print("提示：Git 可能已推送成功，Cloudflare 边缘缓存最多约 60 秒；稍后重新运行 --verify-only 或手动 curl 复查。", file=sys.stderr)
            return False
        time.sleep(10)


def main():
    ap = argparse.ArgumentParser(description="Publish a FuVTT .fup to the fuvtt-plugins repository")
    ap.add_argument("fup", nargs="?", help="path to the built .fup file")
    ap.add_argument("--file", help="target filename under plugins/ (default: plugin id with _ -> - plus .fup)")
    ap.add_argument("--enabled", dest="enabled", action="store_true", default=None)
    ap.add_argument("--disabled", dest="enabled", action="store_false")
    ap.add_argument("--no-push", action="store_true", help="update files and commit locally only")
    ap.add_argument("--no-verify", action="store_true", help="skip polling the public relay after push")
    ap.add_argument("--verify-timeout", type=int, default=150)
    ap.add_argument("--repo-root", default="")
    args = ap.parse_args()

    root = os.path.abspath(args.repo_root or os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    if not os.path.isfile(os.path.join(root, "tools", "publish.py")):
        fail("--repo-root 不是 fuvtt-plugins 仓库（缺 tools/publish.py）: " + root)
    if not args.fup:
        ap.error("需要 .fup 路径（或用 --help 查看用法）")

    manifest, pid, version = read_package(args.fup)
    index = load_index(root)
    existing = next((e for e in index["plugins"] if e.get("id") == pid), None)
    other = [e for e in index["plugins"] if e.get("id") != pid]

    if args.file:
        name = args.file.strip()
    elif existing and existing.get("url"):
        name = existing["url"].rstrip("/").split("/")[-1].split("?")[0]
    else:
        name = pid.replace("_", "-") + ".fup"
    if not NAME_RE.match(name):
        fail("目标文件名不合法（小写字母/数字/连字符/点，.fup 结尾）: " + name)
    if existing and existing.get("url", "").rstrip("/").split("/")[-1].split("?")[0] != name:
        fail("插件 %s 已发布为 %s，不能改变文件名；请去掉 --file 或使用原名" % (pid, existing["url"]))
    clash = next((e for e in other if e.get("url") == "%s/%s" % (RELAY, name)), None)
    if clash:
        fail("文件名 %s 已被插件 %s 占用" % (name, clash.get("id")))

    plugins_dir = os.path.join(root, "plugins")
    os.makedirs(plugins_dir, exist_ok=True)
    dest = os.path.join(plugins_dir, name)
    with open(args.fup, "rb") as src, open(dest, "wb") as dst:
        while True:
            chunk = src.read(1 << 20)
            if not chunk:
                break
            dst.write(chunk)
    sha = sha256_file(dest)
    size = os.path.getsize(dest)

    if existing and existing.get("version") == version and existing.get("sha256") == sha and existing.get("enabled") == (True if args.enabled is None else args.enabled):
        print("提示：内容与清单均未变化（%s %s），仍刷新 generated_at 并提交。" % (pid, version))
    entry = {
        "id": pid,
        "version": version,
        "url": "%s/%s" % (RELAY, name),
        "sha256": sha,
        "enabled": True if args.enabled is None else bool(args.enabled),
        "size": size,
    }
    new_entries = [e for e in index["plugins"] if e.get("id") != pid] + [entry]
    new_entries.sort(key=lambda e: e.get("id", ""))
    index["schema"] = SCHEMA
    index["generated_at"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    index["plugins"] = new_entries
    with open(os.path.join(root, "plugins.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("PUBLISHED_LOCAL: id=%s version=%s file=plugins/%s size=%d sha256=%s" % (pid, version, name, size, sha))
    print("               url=%s/%s" % (RELAY, name))
    if manifest.get("schema") not in ("fus.plugin.v2", "fus.desktop-module.v1"):
        print("WARN: 未知的 plugin.json schema: %r" % manifest.get("schema"))

    if args.no_push:
        print("已跳过 git 提交/推送（--no-push）。")
        return 0
    r = git(root, "remote", "get-url", "origin", check=False)
    if r.returncode != 0:
        print("提示：仓库未配置 origin，已跳过 commit/push。配置后执行: git add plugins/%s plugins.json && git commit -m \"publish %s %s\" && git push" % (name, pid, version))
        return 0
    git(root, "add", "--", "plugins/%s" % name, "plugins.json")
    st = git(root, "status", "--porcelain", "--", "plugins/%s" % name, "plugins.json")
    if st.stdout.strip():
        git(root, "commit", "-m", "publish %s %s" % (pid, version))
    else:
        print("git 无改动可提交。")
    pushed = False
    for attempt in range(2):
        pr = git(root, "push", "origin", "HEAD", check=False)
        if pr.returncode == 0:
            pushed = True
            break
        print("push 被拒/失败（第 %d 次）：%s" % (attempt + 1, (pr.stderr or pr.stdout).strip()[:400]))
        rb = git(root, "pull", "--rebase", "--autostash", "origin", "HEAD", check=False)
        if rb.returncode != 0:
            print("git pull --rebase 失败，请人工处理冲突后重跑:\n%s" % ((rb.stderr or rb.stdout).strip()[:600]))
            return 1
    if not pushed:
        print("未能推送到 origin，请检查权限/分支后重跑。", file=sys.stderr)
        return 1
    print("PUSHED: origin/HEAD")
    if args.no_verify:
        print("已跳过公网校验（--no-verify）。")
        return 0
    ok = verify_public(name, sha, pid, version, args.verify_timeout)
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
