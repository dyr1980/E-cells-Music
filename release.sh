#!/usr/bin/env bash
# 小橙子音乐 · 一键发版（Windows Git Bash / Linux / macOS 通用，不需要 gh、不需要 Inno Setup）
#
# 用法:
#   bash release.sh 2.0.7
#
# 它只做三件事：
#   1. 运行 apply_brand.py，把品牌 / 版本号同步成 2.0.7（同步原作者后也照常用这一条）
#   2. 提交并推送 main
#   3. 打 tag 并推送 -> GitHub Actions 云端自动完成：
#        建草稿 Release -> 打 3 个 Android APK + Windows 6 个 PC 包
#        -> 上传 23 个附件 -> 全绿后自动转正发布
#
# 你不需要：打开网页点任何按钮、gh login、安装 Inno Setup、本地打包。
# 发完后等约 15 分钟，去 Releases 看 vX.Y.Z 即可；想改更新说明就发布后在网页编辑正文。

set -euo pipefail

APP_NAME="小橙子音乐"
REPO_SLUG="dyr1980/E-cells-Music"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

VERSION="${1:-}"
if [ -z "$VERSION" ] || [ "$VERSION" = "-h" ] || [ "$VERSION" = "--help" ]; then
  sed -n '2,18p' "$0" | sed 's/^# \{0,1\}//'
  exit 0
fi

fail() { printf '\033[31m错误: %s\033[0m\n' "$*" >&2; exit 1; }
info() { printf '\033[36m%s\033[0m\n' "$*"; }
ok()   { printf '\033[32m%s\033[0m\n' "$*"; }

VERSION="${VERSION#v}"
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail "版本号格式应为 X.Y.Z，例如 2.0.7"
TAG="v$VERSION"

git rev-parse --is-inside-work-tree >/dev/null 2>&1 || fail "当前目录不是 git 仓库"
[ -f apply_brand.py ] || fail "未找到 apply_brand.py，请确认在仓库根目录运行"

# ---------- 1. 套用品牌与版本号 ----------
info "[1/4] 应用品牌 / 版本号（apply_brand.py --version $VERSION）..."
if command -v python >/dev/null 2>&1; then
  PY=(python)
elif command -v python3 >/dev/null 2>&1; then
  PY=(python3)
elif command -v py >/dev/null 2>&1; then
  PY=(py -3)
else
  fail "未找到 Python（python / python3 / py 都不可用）。请安装 Python 或手动运行 apply_brand.py"
fi
"${PY[@]}" apply_brand.py --version "$VERSION"

# ---------- 2. 提交并推送 main ----------
info "[2/4] 提交并推送 main..."
git add -A
if ! git diff --cached --quiet; then
  git commit -m "release: $TAG" >/dev/null
  ok "已提交 release: $TAG"
else
  info "没有需要提交的改动"
fi

git fetch origin main --quiet
if ! git merge-base --is-ancestor origin/main HEAD; then
  fail "本地 main 落后于 origin/main，请先执行 git pull --rebase origin main 再重试"
fi

# ---------- 3. 检查 tag 是否被占用 ----------
git rev-parse -q --verify "refs/tags/$TAG" >/dev/null && fail "本地已存在 tag $TAG，请换版本号或先删除旧 tag"
git ls-remote --exit-code --tags origin "refs/tags/$TAG" >/dev/null 2>&1 && fail "远端已存在 tag $TAG，请换版本号"

git push origin main

# ---------- 4. 打 tag 触发云端自动打包与发布 ----------
info "[3/4] 打 tag $TAG..."
git tag -a "$TAG" -m "$APP_NAME $TAG"
info "[4/4] 推送 tag（触发 GitHub Actions 自动打包与发布）..."
git push origin "$TAG"

echo
ok "完成！云端已开始自动打包："
echo "  · 3 个 Android APK（约 8 分钟）"
echo "  · 6 个 Windows 安装包/便携包 + 校验文件（约 10~15 分钟）"
echo "  · 全绿后自动转正发布，共 23 个附件"
echo
echo "查看进度: https://github.com/$REPO_SLUG/actions"
echo "查看发布: https://github.com/$REPO_SLUG/releases/tag/$TAG"
echo "（若想自定义更新弹窗文案，可等发布后在网页编辑该 Release 正文）"
