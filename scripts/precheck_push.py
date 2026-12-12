"""Kiểm trước khi push: main có mới hơn không, có xung đột với main/nhánh khác không, test có xanh không.

    python -m scripts.precheck_push              # kiểm nhánh hiện tại
    python -m scripts.precheck_push --no-tests   # chỉ kiểm git (nhanh)

Không sửa gì, không push. Cần git ≥ 2.38 (git merge-tree --write-tree).
Các bước:
 1. git fetch origin
 2. main trên GitHub có commit mới so với gốc nhánh mình không → nếu có: rebase trước.
 3. Thử merge (không đụng thư mục làm việc) với origin/main → phải sạch.
 4. Thử merge với từng nhánh đồng đội CHƯA vào main; chỉ báo file xung đột MỚI do mình
    (bỏ qua nhánh cũ vốn đã xung đột với main).
 5. ruff check + pytest -q + (nếu có node_modules) npm run build.
"""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(*args, check=True):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=False)
    if check and r.returncode not in (0, 1):
        sys.exit(f"git {' '.join(args)} lỗi: {r.stderr.strip()}")
    return r


def conflicts(a, b):
    r = git("merge-tree", "--write-tree", "--name-only", "--no-messages", a, b)
    return set(r.stdout.splitlines()[1:]) if r.returncode == 1 else set()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-tests", action="store_true")
    a = ap.parse_args(argv)
    ok = True
    print("1) git fetch origin …")
    git("fetch", "-q", "--prune", "origin")
    branch = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if git("status", "--porcelain").stdout.strip():
        print("   ⚠ còn thay đổi chưa commit (git status) — commit hoặc stash trước khi push")
        ok = False

    behind = int(git("rev-list", "--count", "HEAD..origin/main").stdout.strip())
    print(f"2) Nhánh {branch}: main trên GitHub mới hơn gốc nhánh {behind} commit")
    if behind:
        print("   → chạy: git rebase origin/main  (sửa xung đột nếu có, rồi chạy lại script này)")
        ok = False

    main_conf = conflicts("HEAD", "origin/main")
    print(f"3) Merge thử với origin/main: {'SẠCH' if not main_conf else 'XUNG ĐỘT ' + ', '.join(sorted(main_conf))}")
    ok &= not main_conf

    print("4) Merge thử với nhánh đồng đội chưa vào main:")
    remotes = [b.strip() for b in git("branch", "-r").stdout.splitlines() if "->" not in b]
    found = False
    for rb in remotes:
        if rb in ("origin/main",) or rb == f"origin/{branch}":
            continue
        if not any(line.startswith("+") for line in git("cherry", "origin/main", rb).stdout.splitlines()):
            continue  # mọi commit đã có trong main (kể cả merge kiểu squash/cherry-pick)
        new = conflicts("HEAD", rb) - conflicts("origin/main", rb)
        if new:
            found = True
            print(f"   - {rb}: {', '.join(sorted(new))}")
    if not found:
        print("   không có xung đột mới do nhánh này")
    else:
        print(
            "   → không chặn push; báo người sở hữu nhánh đó, ai merge SAU thì giải (xem docs/internal/P2_PHASE3_HANDOFF.md mục 6)"
        )

    if not a.no_tests:
        print("5) ruff + pytest + build web")
        for cmd, cwd in (
            ([sys.executable, "-m", "ruff", "check", "."], ROOT),
            ([sys.executable, "-m", "pytest", "-q"], ROOT),
        ):
            r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", check=False)
            last = (r.stdout.strip().splitlines() or [""])[-1]
            print(f"   {' '.join(cmd[2:])}: {'OK' if r.returncode == 0 else 'LỖI'} · {last}")
            ok &= r.returncode == 0
        web = ROOT / "web"
        if (web / "node_modules").exists():
            r = subprocess.run(
                "npm run build", cwd=web, shell=True, capture_output=True, text=True, encoding="utf-8", check=False
            )
            print(f"   npm run build: {'OK' if r.returncode == 0 else 'LỖI'}")
            ok &= r.returncode == 0
        else:
            print("   (bỏ qua build web: chưa npm ci)")
    print("\nKẾT LUẬN:", "push được ✅" if ok else "CHƯA nên push ❌ — xem các dòng ⚠/LỖI ở trên")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
