#!/usr/bin/env bash
# 重建已发布/缺失附件的 v2.0.6：不改版本号，重新在云端打 Android + Windows 全部 23 个附件
# 用法：把本脚本和最新 apply_brand.py 放到仓库根目录，执行：
#   bash rebuild-v2.0.6.sh
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

fail() { echo "错误：$*" >&2; exit 1; }
info() { echo "==> $*"; }

[ -d .git ] || fail "请在仓库根目录运行（能看到 .git）"
[ -f apply_brand.py ] || fail "缺少 apply_brand.py"
grep -q "patch_windows_checksums" apply_brand.py || fail "apply_brand.py 还是旧版，请先用本次附件里的新版覆盖根目录同名文件"

if command -v python >/dev/null 2>&1; then PY=(python)
elif command -v python3 >/dev/null 2>&1; then PY=(python3)
elif command -v py >/dev/null 2>&1; then PY=(py -3)
else fail "未找到 Python"; fi

info "同步远端 main..."
git fetch origin main
git merge --ff-only origin/main || fail "本地 main 与远端不一致，请先处理本地改动后再试"

info "应用品牌与版本 2.0.6（同时把 checksums.txt 补成 15 条的云端步骤写入工作流）..."
"${PY[@]}" apply_brand.py --version 2.0.6

info "提交并推送 main..."
git add -A
if ! git diff --cached --quiet; then
  git commit -m "fix: v2.0.6 云端重建（Windows 附件 + checksums 15 条）"
else
  echo "没有需要提交的改动"
fi
git push origin main

info "重新创建并推送 v2.0.6 tag（保留版本号，触发云端全量重打）..."
git tag -d v2.0.6 >/dev/null 2>&1 || true
if git ls-remote --exit-code --tags origin "refs/tags/v2.0.6" >/dev/null 2>&1; then
  git push origin :refs/tags/v2.0.6
fi
git tag -a v2.0.6 -m "小橙子音乐 v2.0.6"
git push origin v2.0.6

echo
echo "已推送。云端约 15 分钟完成："
echo "  · 3 个 Android APK + 5 个别名/校验 = 10 个"
echo "  · 6 个 Windows 安装包/便携包 + 6 个 .sha256 = 12 个"
echo "  · checksums.txt 15 条 = 1 个"
echo "  · 共 23 个附件，全绿后自动转正发布"
echo "查看进度: https://github.com/dyr1980/E-cells-Music/actions"
echo "查看发布: https://github.com/dyr1980/E-cells-Music/releases/tag/v2.0.6"
