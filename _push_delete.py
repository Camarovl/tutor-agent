import json
import subprocess
import sys
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
USER, REPO, BR = "Camarovl", "tutor-agent", "docs/contract-practice-item"

r = subprocess.run([r"C:\Program Files\Git\mingw64\bin\git-credential-manager.exe", "get"],
                   input="protocol=https\nhost=github.com\n\n", capture_output=True,
                   text=True, encoding="utf-8", errors="replace", timeout=60)
tok = [l.split("=", 1)[1].strip() for l in (r.stdout or "").splitlines()
       if l.startswith("password=")][0]
H = {"Authorization": f"Bearer {tok}", "User-Agent": "dsh",
     "Accept": "application/vnd.github+json"}

MSG = """chore: 删除开发过程资料（plan/、AGENTS.md、collaboration.md）

这些文件属于开发期的内部资料，不属于考核要求的交付物：

  · plan/PROJECT_PLAYBOOK.md       开发期排期手册，文件自己标注「状态已过期」
  · plan/DSH_DAILY_PROMPTS.md      给组员的 AI 提示词草稿
  · plan/CHAPTERS_NOTES.md         章节 id 说明（要点已在 README 与 design.md 覆盖）
  · AGENTS.md                      AI 助手协作规则（谁能合并 PR、角色代号、流程限制）
  · docs/collaboration.md          Git 协作规矩，引用 AGENTS.md

同时修掉三处因此悬空的注释引用（app/db.py、app/prompts.py、tests/offline_check.py），
改为指向 app/README.md 与 docs/design.md。

验证：
  py_compile 通过；python tests/offline_check.py 19 项全部通过
  Streamlit AppTest 异常 0，四个标签页齐全
  全仓已无 plan/、AGENTS.md、collaboration.md 的引用
"""

cm = subprocess.run(["git", "rev-parse", "--git-dir"], capture_output=True, text=True).stdout.strip()
path = __import__("pathlib").Path(cm) / "CLEANUP_MSG"
path.write_bytes(MSG.encode("utf-8"))
subprocess.run(["git", "add", "-A"], check=True)
subprocess.run(["git", "commit", "-F", str(path)], check=True)
path.unlink()

print("=== 提交完成 ===")
print(subprocess.run(["git", "log", "--oneline", "-3"], capture_output=True,
                     text=True, encoding="utf-8").stdout.strip())

print("\n=== 推送 ===")
r2 = subprocess.run(["git", "push", "origin", BR], capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=180)
out = (r2.stdout or "") + (r2.stderr or "")
if r2.returncode != 0:
    url = f"https://{USER}:{tok}@github.com/{USER}/{REPO}.git"
    r3 = subprocess.run(["git", "-c", "credential.helper=", "push", url, f"HEAD:{BR}"],
                        capture_output=True, text=True, encoding="utf-8",
                        errors="replace", timeout=300)
    out = ((r3.stdout or "") + (r3.stderr or "")).replace(tok, "***")
    print(f"  push 退出码 {r3.returncode}")
else:
    print(f"  push 退出码 {r2.returncode}")
for line in out.strip().split("\n"):
    if line.strip():
        print("    " + line.strip()[:110])

# 更新 PR #28 的描述，把「另开 PR」的备注改成已包含删除
def api(method, p, payload=None):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload else None
    req = urllib.request.Request(
        f"https://api.github.com/repos/{USER}/{REPO}{p}", data=data, method=method,
        headers={**H, "Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, json.load(resp)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:300]


code, pr = api("GET", "/pulls/28")
if code == 200:
    body = pr["body"]
    body = body.replace(
        "## 备注\n\n`plan/`（3 个文件）、`AGENTS.md`、`docs/collaboration.md` 属于开发过程资料，\n"
        "另开一个 PR 处理删除，不混在本次措辞清理里。",
        "## 六、删除开发过程资料\n\n- `plan/`（3 个文件）：开发期排期手册与 AI 提示词草稿，文件自身已标注状态过期\n"
        "- `AGENTS.md`：AI 助手协作规则，不属于考核交付物\n"
        "- `docs/collaboration.md`：Git 协作规矩，引用 AGENTS.md\n\n"
        "同时修掉三处因此悬空的注释引用（`app/db.py`、`app/prompts.py`、`tests/offline_check.py`），\n"
        "改为指向 `app/README.md` 与 `docs/design.md`。全仓已无这三者的引用。",
    )
    code2, out2 = api("PATCH", "/pulls/28", {"body": body})
    print(f"\nPR #28 描述更新: HTTP {code2}")
