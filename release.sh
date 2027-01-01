#!/usr/bin/env bash
# 小橙子音乐 · 一键发版脚本（Windows Git Bash / Linux / macOS 通用）
#
# 用法:
#   bash release.sh 2.0.7
#   bash release.sh 2.0.7 --notes "修复了xxx，优化了yyy"
#   bash release.sh 2.0.7 --android-only        # 跳过 Windows 打包（只发 Android）
#   bash release.sh 2.0.7 --no-wait             # 上传完就退出，不等待 Android 构建
#
# 脚本做的事（全自动，无需网页操作）:
#   1. 校验：工作区干净、本地领先远端、版本号一致、tag/release 未被占用
#   2. 在 Windows 上构建 PC 端 6 个产物（3 架构 setup.exe + 3 架构 portable.zip）
#   3. 生成 6 个 .sha256 与 checksums.txt
#   4. 打 tag 并推送 → 触发 GitHub Actions 的 Android 构建
#   5. 立刻创建草稿 Release 并上传 Windows 附件
#   6. 等待 Android 流水线全绿（约 8 分钟），Publish Release 自动把草稿转正
#   7. 核对最终附件数（应为 23 个）
#
# 依赖: git、gh（已 gh auth login）、python（仅用于版本一致性提示，可无）、
#       Windows 上需装 Inno Setup 6（PC 端安装包）；--android-only 时不需要。

set -euo pipefail

APP_NAME="小橙子音乐"
REPO_SLUG="dyr1980/E-cells-Music"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

VERSION=""
NOTES=""
ANDROID_ONLY=0
NO_WAIT=0

usage() {
  sed -n '2,26p' "$0" | sed 's/^# \{0,1\}//'
  exit 0
}

info() { printf '\033[36m%s\033[0m\n' "$*"; }
ok()   { printf '\033[32m%s\033[0m\n' "$*"; }
warn() { printf '\033[33m%s\033[0m\n' "$*" >&2; }
fail() { printf '\033[31m错误: %s\033[0m\n' "$*" >&2; exit 1; }

while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) usage ;;
    --notes) [ $# -ge 2 ] || fail "--notes 后面要跟更新说明"; NOTES="$2"; shift 2 ;;
    --notes=*) NOTES="${1#*=}"; shift ;;
    --android-only) ANDROID_ONLY=1; shift ;;
    --no-wait) NO_WAIT=1; shift ;;
    -v|--version) VERSION="$2"; shift 2 ;;
    -*) fail "未知参数: $1（用 --help 查看用法）" ;;
    *)
      if [ -z "$VERSION" ]; then VERSION="$1"; else fail "多余参数: $1"; fi
      shift ;;
  esac
done

[ -n "$VERSION" ] || { echo "用法: bash release.sh <版本号> [--notes \"更新内容\"] [--android-only] [--no-wait]" >&2; exit 1; }
VERSION="${VERSION#v}"
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail "版本号格式应为 X.Y.Z，例如 2.0.7"
TAG="v$VERSION"
[ -n "$NOTES" ] || NOTES="$APP_NAME $TAG"

# ---------- 0. 环境检查 ----------
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || fail "当前目录不是 git 仓库"
command -v gh >/dev/null 2>&1 || fail "未找到 gh（GitHub CLI）。请先安装: winget install GitHub.cli，然后执行 gh auth login"
gh auth status >/dev/null 2>&1 || fail "gh 尚未登录。请先执行: gh auth login"

[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || warn "当前不在 main 分支（在 $(git rev-parse --abbrev-ref HEAD)），tag 将指向当前提交"

[ -z "$(git status --porcelain)" ] || fail "工作区有未提交的改动。请先 git add -A && git commit -m \"release: v$VERSION\" && git push origin main"

git fetch origin main --quiet
[ "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" ] || fail "本地 main 与 origin/main 不一致，请先 git pull --rebase origin main 并推送后再运行"

pub_ver="$(grep -m1 -E '^version:' pubspec.yaml | sed -E 's/^version:[[:space:]]*([0-9]+\.[0-9]+\.[0-9]+).*/\1/' || true)"
[ "$pub_ver" = "$VERSION" ] || fail "pubspec.yaml 版本是 $pub_ver，不是 $VERSION。请先执行: python apply_brand.py --version $VERSION，提交推送后再发版"
app_ver="$(grep -m1 "static const appVersion" lib/config/app_config.dart | sed -E "s/.*'([0-9.]+)'.*/\1/" || true)"
[ "$app_ver" = "$VERSION" ] || fail "lib/config/app_config.dart 的 appVersion 是 $app_ver，不是 $VERSION，请先运行 apply_brand.py --version $VERSION"

git rev-parse -q --verify "refs/tags/$TAG" >/dev/null && fail "本地已存在 tag $TAG。如需重发请先删除旧 tag 与 Release"
git ls-remote --exit-code --tags origin "refs/tags/$TAG" >/dev/null 2>&1 && fail "远端已存在 tag $TAG（可能已发布过）"
gh release view "$TAG" -R "$REPO_SLUG" >/dev/null 2>&1 && fail "已存在 Release $TAG，请先删除或换版本号"

# ---------- 1. Windows 端构建 ----------
DIST="windows-app/dist"
WIN_FILES=()
if [ "$ANDROID_ONLY" -eq 0 ]; then
  info "[1/5] 构建 Windows 端三架构产物（前端 + Go 交叉编译 + Inno Setup，约 3~5 分钟）..."
  command -v powershell.exe >/dev/null 2>&1 || fail "找不到 powershell.exe，无法构建 Windows 产物。请在 Windows 的 Git Bash 中运行，或加 --android-only 只发 Android"
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "windows-app/scripts/build_windows.ps1" -Version "$VERSION"

  [ -d "$DIST" ] || fail "Windows 构建未生成 $DIST 目录"
  for a in x86 x64 arm64; do
    for kind in setup portable; do
      if [ "$kind" = "setup" ]; then
        f="$DIST/xcz-music-v$VERSION-windows-$a-setup.exe"
      else
        f="$DIST/xcz-music-v$VERSION-windows-$a-portable.zip"
      fi
      [ -f "$f" ] || fail "缺少 Windows 产物: $f（setup.exe 缺失多半是没装 Inno Setup 6，可到 https://jrsoftware.org/isdl.php 安装后重跑）"
    done
  done

  info "生成 6 个 .sha256 校验文件..."
  for a in x86 x64 arm64; do
    for f in "$DIST/xcz-music-v$VERSION-windows-$a-setup.exe" "$DIST/xcz-music-v$VERSION-windows-$a-portable.zip"; do
      (cd "$DIST" && sha256sum "$(basename "$f")" > "$(basename "$f").sha256")
    done
  done

  [ -f "$DIST/checksums.txt" ] || fail "缺少 $DIST/checksums.txt（Windows 构建脚本未生成）"
  WIN_FILES=(
    "$DIST/xcz-music-v$VERSION-windows-x86-setup.exe"
    "$DIST/xcz-music-v$VERSION-windows-x86-setup.exe.sha256"
    "$DIST/xcz-music-v$VERSION-windows-x64-setup.exe"
    "$DIST/xcz-music-v$VERSION-windows-x64-setup.exe.sha256"
    "$DIST/xcz-music-v$VERSION-windows-arm64-setup.exe"
    "$DIST/xcz-music-v$VERSION-windows-arm64-setup.exe.sha256"
    "$DIST/xcz-music-v$VERSION-windows-x86-portable.zip"
    "$DIST/xcz-music-v$VERSION-windows-x86-portable.zip.sha256"
    "$DIST/xcz-music-v$VERSION-windows-x64-portable.zip"
    "$DIST/xcz-music-v$VERSION-windows-x64-portable.zip.sha256"
    "$DIST/xcz-music-v$VERSION-windows-arm64-portable.zip"
    "$DIST/xcz-music-v$VERSION-windows-arm64-portable.zip.sha256"
    "$DIST/checksums.txt"
  )
  for f in "${WIN_FILES[@]}"; do [ -f "$f" ] || fail "缺少待上传文件: $f"; done
  ok "Windows 产物就绪（6 个安装包/便携包 + 6 个 .sha256 + checksums.txt）"
else
  info "[1/5] --android-only 已启用，跳过 Windows 构建"
fi

# ---------- 2. 打 tag 并推送（触发 Android 构建） ----------
info "[2/5] 打 tag $TAG 并推送（触发 Android 流水线）..."
git tag -a "$TAG" -m "$APP_NAME $TAG"
git push origin "$TAG"

# ---------- 3. 创建草稿 Release ----------
info "[3/5] 创建草稿 Release $TAG..."
gh release create "$TAG" -R "$REPO_SLUG" --draft --verify-tag \
  --title "$APP_NAME $TAG" --notes "$NOTES"

# ---------- 4. 上传 Windows 附件 ----------
if [ "${#WIN_FILES[@]}" -gt 0 ]; then
  info "[4/5] 上传 Windows 附件到草稿 Release..."
  gh release upload "$TAG" -R "$REPO_SLUG" --clobber "${WIN_FILES[@]}"
else
  info "[4/5] 无 Windows 附件，跳过上传"
fi

if [ "$NO_WAIT" -eq 1 ]; then
  ok "已完成 tag、草稿 Release 与附件上传（--no-wait，不等待 Android 构建）。"
  echo "查看进度: gh run list -R $REPO_SLUG --limit 5"
  echo "查看发布: gh release view $TAG -R $REPO_SLUG --web"
  exit 0
fi

# ---------- 5. 等待 Android 构建 ----------
info "[5/5] 等待 Android 构建（通常 7~10 分钟，请勿关闭窗口）..."
deadline=$((SECONDS + 60 * 60))
RUN_ID=""
RUN_URL=""
RUN_CONCLUSION=""
while [ $SECONDS -lt $deadline ]; do
  row="$(gh run list -R "$REPO_SLUG" --workflow "build-android.yml" --limit 30 \
    --json databaseId,headBranch,status,conclusion,url \
    --jq ".[] | select(.headBranch==\"$TAG\") | [.databaseId, .status, (.conclusion // \"\"), .url] | @tsv" | head -1 || true)"
  if [ -n "$row" ]; then
    IFS=$'\t' read -r RUN_ID RUN_STATUS RUN_CONCLUSION RUN_URL <<<"$row"
    if [ "$RUN_STATUS" = "completed" ]; then break; fi
    printf '  当前状态: %s  (%s)\n' "$RUN_STATUS" "$RUN_URL"
  else
    printf '  等待流水线创建...\n'
  fi
  sleep 20
done

if [ -z "$RUN_ID" ] || [ "${RUN_STATUS:-}" != "completed" ]; then
  fail "等待超时，Android 流水线未完成。请打开 Actions 页面查看：https://github.com/$REPO_SLUG/actions"
fi

if [ "$RUN_CONCLUSION" != "success" ]; then
  warn "Android 流水线未通过（$RUN_CONCLUSION）。查看失败日志："
  echo "  gh run view $RUN_ID -R $REPO_SLUG --log-failed"
  warn "修复后请删除旧 tag 与草稿 Release 再重新执行本脚本："
  echo "  gh release delete $TAG -R $REPO_SLUG --yes"
  echo "  git push origin :refs/tags/$TAG && git tag -d $TAG"
  exit 1
fi
ok "Android 流水线通过（$RUN_URL）"

# 等 Publish Release 自动把草稿转正
info "等待自动转正发布..."
deadline=$((SECONDS + 10 * 60))
IS_DRAFT="true"
while [ $SECONDS -lt $deadline ]; do
  IS_DRAFT="$(gh release view "$TAG" -R "$REPO_SLUG" --json isDraft --jq '.isDraft' 2>/dev/null || echo true)"
  if [ "$IS_DRAFT" = "false" ]; then break; fi
  sleep 10
done
[ "$IS_DRAFT" = "false" ] || warn "Release 仍是草稿（Publish Release 可能还在排队）。可在 https://github.com/$REPO_SLUG/releases 查看"

COUNT="$(gh release view "$TAG" -R "$REPO_SLUG" --json assets --jq '.assets | length' 2>/dev/null || echo 0)"
EXPECTED=$([ "$ANDROID_ONLY" -eq 0 ] && echo 23 || echo 10)
if [ "$COUNT" = "$EXPECTED" ]; then
  ok "发布完成！附件数 $COUNT/$EXPECTED，链接: https://github.com/$REPO_SLUG/releases/tag/$TAG"
else
  warn "发布状态：草稿转正=${IS_DRAFT}，当前附件 $COUNT 个（预期 $EXPECTED）。请运行 gh release view $TAG -R $REPO_SLUG 核对"
fi
echo
echo "版本 $TAG 已结束流程。"
