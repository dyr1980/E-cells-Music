#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小橙子音乐（XiaoChengzi Music）品牌与版本一键套用脚本。

用法（在仓库根目录）：
    1) 先用原作者仓库的全部文件覆盖本仓库（.git 目录不要动）；
    2) 执行：python apply_brand.py --version 2.0.6
    3) 检查 git diff 后提交、打 tag：git tag v2.0.6 && git push origin v2.0.6

脚本只做三类事：
  * 把原作者的品牌 / 仓库地址 / 附件前缀替换成小橙子音乐；
  * 把 App / 安装包 / 脚本里的版本号统一成你指定的版本；
  * 调整 Android 构建工作流的签名步骤，兼容你自己的 Secrets 命名。

不碰：Android 包名 com.muye.ecells.music、Rust crate、Go module、
缓存目录 shiyin_*、数据迁移 key、签名别名默认值 shiyin —— 这些是升级
兼容性的命根子，改了会导致无法覆盖安装或丢数据。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# ============================================================
# 品牌配置（要改品牌只改这里）
# ============================================================
APP_NAME_CN = "小橙子音乐"
APP_NAME_EN = "XiaoChengziMusic"      # 用于 Windows 数据目录 / 安装目录 / exe 名
ASSET_PREFIX = "xcz-music"            # Release 附件前缀（更新器只认后缀，前缀可自定义）
REPO_OWNER = "dyr1980"
REPO_NAME = "E-cells-Music"
REPO_URL = f"https://github.com/{REPO_OWNER}/{REPO_NAME}"
APPID_GUID = "A7D2F4C1-6B3E-4E9A-8C5D-1F2E3A4B6C70"
DEFAULT_VERSION = "2.0.7"

SKIP_DIRS = {".git", "build", "dist", "node_modules", ".dart_tool", ".idea", ".vscode"}
SKIP_NAMES = {"apply_brand.py", "BRAND_SYNC.md", "release.sh", "pubspec.lock", "package-lock.json", "pnpm-lock.yaml", "go.sum"}
BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".icns", ".ttf", ".otf",
    ".woff", ".woff2", ".jar", ".apk", ".exe", ".zip", ".so", ".dll", ".a",
    ".keystore", ".jks", ".pdf", ".mp3", ".mp4", ".wav", ".bin", ".dat",
}

# 顺序有讲究：先长后短、先 URL 后裸串，避免 URL 被误伤。
REPLACEMENTS: list[tuple[str, str]] = [
    # 关于页保留你的专属标语
    ("'懂你的每一首热爱'", "'小橙子，懂你的每一首热爱'"),
    # 仓库地址 / 主页
    ("https://github.com/e-cells/E-cells-Music", REPO_URL),
    ("https://e-cells.github.io/E-cells-Music/", REPO_URL),
    ("https://github.com/ecells-music", REPO_URL),
    ("github.com/e-cells/E-cells-Music", f"github.com/{REPO_OWNER}/{REPO_NAME}"),
    ("e-cells/E-cells-Music", f"{REPO_OWNER}/{REPO_NAME}"),
    ("githubRepoOwner = 'e-cells'", f"githubRepoOwner = '{REPO_OWNER}'"),
    ('GitHubRepoOwner       = "e-cells"', f'GitHubRepoOwner       = "{REPO_OWNER}"'),
    # 中文品牌
    ("易格音乐", APP_NAME_CN),
    ("易格", "小橙子"),
    # 英文品牌 / 类名 / 可执行文件名 / 数据目录
    ("ECells.Music.Windows", "XiaoChengzi.Music.Windows"),
    ("ECellsMusic", APP_NAME_EN),
    ("(E-Cells Music)", f"({APP_NAME_EN.replace('Music', ' Music')})"),
    ("E-Cells Music", APP_NAME_EN.replace("Music", " Music")),
    ("e-cells · GPL-3.0", f"{APP_NAME_CN} · GPL-3.0"),
    # 附件 / 安装包 / 目录前缀（APK 是 e-cells-music-，Windows 是 ecells-music-）
    ("e-cells-music", ASSET_PREFIX),
    ("ecells-music", ASSET_PREFIX),
    # Windows 安装器 AppId（与原版互不覆盖）
    ("8E3C6A2D-5B91-4E7C-9D4A-2F1A8B6E4C01", APPID_GUID),
]


def version_code(version: str) -> int:
    parts = version.strip().lstrip("vV").split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        raise SystemExit(f"版本号格式应为 X.Y.Z，收到：{version}")
    major, minor, patch = (int(p) for p in parts)
    if minor >= 1000 or patch >= 1000:
        raise SystemExit("minor / patch 必须小于 1000（versionCode 规则 major*1000000+minor*1000+patch）")
    return major * 1000000 + minor * 1000 + patch


def iter_text_files(root: Path):
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if path.name in SKIP_NAMES:
            continue
        if path.suffix.lower() in BINARY_EXTS:
            continue
        try:
            data = path.read_bytes()
        except OSError:
            continue
        if b"\x00" in data[:4096]:
            continue
        yield path


def replace_brand(text: str) -> tuple[str, int]:
    changed = 0
    for old, new in REPLACEMENTS:
        if old in text:
            changed += text.count(old)
            text = text.replace(old, new)
    return text, changed


def read_text_keep_newlines(path: Path) -> str:
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def write_text_keep_newlines(path: Path, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def detect_newline(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def to_lf(text: str) -> str:
    return text.replace("\r\n", "\n")


def restore_newlines(text: str, nl: str) -> str:
    return text.replace("\n", nl) if nl != "\n" else text


def sub_once(path: Path, pattern: str, repl: str, flags: int = 0) -> bool:
    if not path.exists():
        return False
    src = read_text_keep_newlines(path)
    nl = detect_newline(src)
    normalized = to_lf(src)
    dst, n = re.subn(pattern, repl, normalized, count=1, flags=flags)
    if n and dst != normalized:
        write_text_keep_newlines(path, restore_newlines(dst, nl))
        return True
    return False


def apply_version(root: Path, version: str) -> list[str]:
    code = version_code(version)
    touched: list[str] = []

    def mark(rel: str, ok: bool):
        if ok:
            touched.append(rel)

    # pubspec.yaml
    rel = "pubspec.yaml"
    mark(rel, sub_once(root / rel, r"(?m)^version:\s*[^\s#]+", f"version: {version}+{code}"))

    # Flutter AppConfig
    rel = "lib/config/app_config.dart"
    p = root / rel
    ok = sub_once(p, r"appVersion\s*=\s*'[^']*'", f"appVersion = '{version}'")
    ok |= sub_once(p, r"appVersionCode\s*=\s*'[^']*'", f"appVersionCode = '{code}'")
    ok |= sub_once(
        p,
        r"semverToCode 与 docs/release-process\.md）。[0-9.]+ → [0-9]+。",
        f"semverToCode 与 docs/release-process.md）。{version} → {code}。",
    )
    mark(rel, ok)

    # Windows config.go
    rel = "windows-app/internal/config/config.go"
    p = root / rel
    ok = sub_once(p, r'AppVersion\s*=\s*"[^"]*"', f'AppVersion     = "{version}"')
    ok |= sub_once(p, r"AppVersionCode\s*=\s*\d+", f"AppVersionCode = {code}")
    mark(rel, ok)

    # PowerShell 构建脚本默认版本
    for rel in (
        "windows-app/scripts/build_windows.ps1",
        "windows-app/scripts/build_installer.ps1",
    ):
        mark(rel, sub_once(root / rel, r'\[string\]\$Version = "[^"]*"', f'[string]$Version = "{version}"'))

    # Inno Setup
    rel = "windows-app/installer/setup.iss"
    p = root / rel
    ok = sub_once(p, r'#define AppVersion "[^"]*"', f'#define AppVersion "{version}"')
    ok |= sub_once(p, r"/DAppVersion=[0-9.]+", f"/DAppVersion={version}")
    ok |= sub_once(p, r"[a-z-]+-v[0-9.]+-windows-x64\.exe", f"{ASSET_PREFIX}-v{version}-windows-x64.exe")
    mark(rel, ok)

    # NSIS
    rel = "windows-app/installer/setup.nsi"
    p = root / rel
    ok = sub_once(p, r'!define VERSION "[^"]*"', f'!define VERSION "{version}"')
    ok |= sub_once(p, r"/DVERSION=[0-9.]+", f"/DVERSION={version}")
    ok |= sub_once(p, r"[a-z-]+-v[0-9.]+-windows-x64\.exe", f"{ASSET_PREFIX}-v{version}-windows-x64.exe")
    mark(rel, ok)

    # Windows manifest 版本
    rel = "windows-app/scripts/gen_win_icon.go"
    mark(rel, sub_once(root / rel, r'version="[0-9]+\.[0-9]+\.[0-9]+\.0"', f'version="{version}.0"'))

    # Windows 前端 package.json 版本（仅展示/元数据）
    rel = "windows-app/frontend/package.json"
    mark(rel, sub_once(root / rel, r'("version":\s*)"[^"]*"', rf'\g<1>"{version}"'))

    # 前端关于页兜底版本号
    rel = "windows-app/frontend/src/pages/LibraryViews.tsx"
    mark(rel, sub_once(root / rel, r"(appMeta\?\.version \|\| ')[^']*(')", rf"\g<1>{version}\g<2>"))

    return touched


SIGNING_STEP = """      - name: Prepare release signing
        env:
          KEYSTORE_B64: ${{ secrets.RELEASE_KEYSTORE_BASE64 }}
          KEYSTORE_PASSWORD: ${{ secrets.RELEASE_KEYSTORE_PASSWORD }}
          STORE_PASSWORD: ${{ secrets.RELEASE_STORE_PASSWORD }}
          KEY_ALIAS: ${{ secrets.RELEASE_KEY_ALIAS }}
        run: |
          PW="${KEYSTORE_PASSWORD:-$STORE_PASSWORD}"
          ALIAS="${KEY_ALIAS:-}"
          if [ -n "$KEYSTORE_B64" ] && [ -n "$PW" ]; then
            echo "$KEYSTORE_B64" | base64 -d > android/app/release.keystore
            if [ -z "$ALIAS" ]; then
              ALIAS=$(keytool -J-Duser.language=en -list -keystore android/app/release.keystore -storepass "$PW" 2>/dev/null | awk -F, '/PrivateKeyEntry/ {print $1; exit}' | xargs || true)
            fi
            [ -n "$ALIAS" ] || ALIAS=shiyin
            cat > android/key.properties <<EOF
          storeFile=release.keystore
          storePassword=$PW
          keyAlias=$ALIAS
          keyPassword=$PW
          EOF
            echo "Using release keystore from secrets (alias=$ALIAS)."
          else
            echo "RELEASE_KEYSTORE_BASE64/PASSWORD not set; falling back to debug signing."
          fi

"""


DOC_VERSION_FILES = [
    "README.md",
    "RELEASE.md",
    "docs/release-process.md",
    "docs/index.html",
    "windows-app/README.md",
]


def sync_docs_version(root: Path, upstream_version: str, version: str) -> list[str]:
    """把文档里的「上游当前版本号」换成你的版本号（历史旧版本号保持不动）。"""
    if not upstream_version or upstream_version == version:
        return []
    touched: list[str] = []
    for rel in DOC_VERSION_FILES:
        p = root / rel
        if not p.exists():
            continue
        src = read_text_keep_newlines(p)
        if upstream_version not in src:
            continue
        write_text_keep_newlines(p, src.replace(upstream_version, version))
        touched.append(rel)
    return touched


def patch_workflow(root: Path) -> list[str]:
    """让原作者的 build-android.yml 兼容本仓库的 Secrets 命名。"""
    rel = ".github/workflows/build-android.yml"
    p = root / rel
    if not p.exists():
        print(f"!! 缺少 {rel}，请确认已用原作者文件覆盖。", file=sys.stderr)
        return []
    raw = read_text_keep_newlines(p)
    nl = detect_newline(raw)
    src = to_lf(raw)

    # 已经是兼容版本就跳过
    if "RELEASE_STORE_PASSWORD" in src and "keytool -J-Duser.language=en" in src:
        return []

    pattern = re.compile(
        r"      - name: Prepare release signing\n.*?(?=      - name: Build release APK)",
        re.S,
    )
    dst, n = pattern.subn(lambda _m: SIGNING_STEP, src, count=1)
    if n == 1:
        write_text_keep_newlines(p, restore_newlines(dst, nl))
        return [rel]
    print(f"!! {rel} 中未找到原始的签名步骤，请手动检查。", file=sys.stderr)
    return []


# ============================================================
# 追加到 build-android.yml 的云端任务（极小 cherries 定制）
#   * create-draft-release：tag 推送后自动建草稿 Release（已存在则跳过）
#   * build-windows：在 GitHub 的 Windows 机器上打 PC 端 6 个安装包/便携包，
#     生成 .sha256 后上传到草稿 Release
# 这样作者无需本地装 gh / Inno Setup，推 tag 即可自动出齐 23 个附件；
# 全绿后由原作者 publish-release.yml 自动把草稿转正。
# ============================================================
RELEASE_EXTRAS_JOBS = """
  # ===== 小橙子音乐追加：云端打 Windows 包 + 自动建草稿 Release =====
  create-draft-release:
    name: Create draft Release (if missing)
    if: startsWith(github.ref, 'refs/tags/')
    runs-on: ubuntu-latest
    steps:
      - name: Ensure draft Release exists
        env:
          GH_TOKEN: ${{ github.token }}
        run: |
          set -euo pipefail
          tag="${GITHUB_REF_NAME}"
          if gh release view "$tag" -R "$GITHUB_REPOSITORY" >/dev/null 2>&1; then
            echo "Release $tag already exists"
          else
            gh release create "$tag" -R "$GITHUB_REPOSITORY" --draft --verify-tag \\
              --title "小橙子音乐 $tag" --notes "小橙子音乐 $tag"
          fi

  build-windows:
    name: Build Windows PC packages
    if: startsWith(github.ref, 'refs/tags/')
    needs: create-draft-release
    runs-on: windows-latest
    timeout-minutes: 90
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Setup Go 1.20.14
        uses: actions/setup-go@v5
        with:
          go-version: '1.20.14'
          cache: false

      - name: Setup Node
        uses: actions/setup-node@v4
        with:
          node-version: '20'

      - name: Install Inno Setup 6
        shell: pwsh
        run: choco install innosetup -y --no-progress

      - name: Build Windows packages
        shell: pwsh
        run: |
          $tag = "${{ github.ref_name }}"
          if ($tag -notmatch '^v([0-9]+\\.[0-9]+\\.[0-9]+)') { Write-Error "tag 必须是 vX.Y.Z"; exit 1 }
          $v = $Matches[1]
          $pub = Select-String -Path pubspec.yaml -Pattern '^version:\\s*([0-9]+\\.[0-9]+\\.[0-9]+)' | Select-Object -First 1
          if (-not $pub -or $pub.Matches[0].Groups[1].Value -ne $v) { Write-Error "pubspec.yaml 版本与 tag v$v 不一致"; exit 1 }
          pwsh -NoLogo -NoProfile -ExecutionPolicy Bypass -File "windows-app\\scripts\\build_windows.ps1" -Version $v -UseSystemGo
          if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

      - name: Generate SHA256 sidecars
        shell: pwsh
        run: |
          $v = "${{ github.ref_name }}".TrimStart('v')
          $dist = "windows-app\\dist"
          foreach ($arch in @("x86","x64","arm64")) {
            foreach ($name in @("xcz-music-v$v-windows-$arch-setup.exe","xcz-music-v$v-windows-$arch-portable.zip")) {
              $f = Join-Path $dist $name
              if (-not (Test-Path $f)) { Write-Error "missing $f"; exit 1 }
              $h = (Get-FileHash -Path $f -Algorithm SHA256).Hash.ToLower()
              [System.IO.File]::WriteAllText((Join-Path $dist "$name.sha256"), "$h  $name`n")
            }
          }
          Get-ChildItem $dist | Select-Object Name, Length

      - name: Upload Windows assets to draft Release
        shell: bash
        env:
          GH_TOKEN: ${{ github.token }}
        run: |
          set -euo pipefail
          tag="${GITHUB_REF_NAME}"
          v="${tag#v}"
          dist="windows-app/dist"
          files=()
          for arch in x86 x64 arm64; do
            for name in "xcz-music-v${v}-windows-${arch}-setup.exe" "xcz-music-v${v}-windows-${arch}-portable.zip"; do
              files+=("$dist/$name" "$dist/$name.sha256")
            done
          done
          files+=("$dist/checksums.txt")
          [ -f "$dist/checksums.txt" ] || { echo "::error::missing $dist/checksums.txt"; exit 1; }
          gh release upload "$tag" "${files[@]}" -R "$GITHUB_REPOSITORY" --clobber

"""


def patch_release_extras(root: Path) -> list[str]:
    """往 build-android.yml 追加云端 Windows 打包与自动建草稿 Release 任务。

    1. 在 publish-release job 前插入 create-draft-release / build-windows；
    2. 把 publish-release 的 `needs: build-apk` 改成
       `needs: [build-apk, create-draft-release]`，避免上传 APK 时草稿还没建。
    幂等：已包含标记就跳过；上游改版找不到锚点会打印 !! 提示。
    """
    rel = ".github/workflows/build-android.yml"
    p = root / rel
    if not p.exists():
        return []
    raw = read_text_keep_newlines(p)
    nl = detect_newline(raw)
    src = to_lf(raw)
    changed = False

    if "create-draft-release:" not in src or "build-windows:" not in src:
        m = re.search(r"(?m)^  publish-release:\n", src)
        if not m:
            print(f"!! {rel} 中未找到 publish-release job，无法追加云端 Windows 打包，请手动检查。", file=sys.stderr)
            return []
        src = src[: m.start()] + RELEASE_EXTRAS_JOBS + src[m.start():]
        changed = True

    idx = src.find("  publish-release:\n")
    if idx != -1:
        hit = src.find("\n    needs: build-apk\n", idx)
        if hit != -1:
            src = (
                src[:hit]
                + "\n    needs: [build-apk, create-draft-release]\n"
                + src[hit + len("\n    needs: build-apk\n"):]
            )
            changed = True
        elif (
            "needs: [build-apk, create-draft-release]" not in src
            and "needs: [prepare-release, build-apk, create-draft-release]" not in src
        ):
            print(f"!! {rel} 的 publish-release job 未找到可识别的 needs 依赖，请手动检查。", file=sys.stderr)
    else:
        print(f"!! {rel} 中未找到 publish-release job，无法设置依赖。", file=sys.stderr)

    if changed:
        write_text_keep_newlines(p, restore_newlines(src, nl))
        return [rel]
    return []


CHECKSUMS_STEP = """      - name: Regenerate checksums.txt (include .sha256)
        shell: pwsh
        run: |
          $dist = "windows-app/dist"
          $lines = Get-ChildItem -Path $dist -File |
            Where-Object { $_.Name -ne "checksums.txt" } |
            Sort-Object Name |
            ForEach-Object {
              $h = (Get-FileHash -Path $_.FullName -Algorithm SHA256).Hash.ToLower()
              $mb = [math]::Round($_.Length / 1MB, 2)
              "$h  $($_.Name)  ($mb MB)"
            }
          $lines | Set-Content -Path (Join-Path $dist "checksums.txt") -Encoding utf8BOM
          Get-Content (Join-Path $dist "checksums.txt")

"""


def patch_windows_checksums(root: Path) -> list[str]:
    """让云端生成的 checksums.txt 也覆盖 .sha256 与裸 exe，条目与原作者一致（15 条）。

    build_windows.ps1 在生成 .sha256 之前就写好 checksums.txt（9 条）；原作者本机
    dist 里留有上次的 .sha256，所以重新汇总成了 15 条。云端是干净环境，需在
    sidecar 生成后再汇总一次。幂等：已含标记步骤就跳过。
    """
    rel = ".github/workflows/build-android.yml"
    p = root / rel
    if not p.exists():
        return []
    raw = read_text_keep_newlines(p)
    nl = detect_newline(raw)
    src = to_lf(raw)
    if "Regenerate checksums.txt (include .sha256)" in src:
        return []
    anchor = "      - name: Upload Windows assets to draft Release\n"
    if anchor not in src:
        print(f"!! {rel} 中未找到 Upload Windows assets 步骤，无法补齐 checksums.txt，请手动检查。", file=sys.stderr)
        return []
    src = src.replace(anchor, CHECKSUMS_STEP + anchor, 1)
    write_text_keep_newlines(p, restore_newlines(src, nl))
    return [rel]


def patch_windows_script(root: Path) -> list[str]:
    """让云端 Windows 构建跳过依赖声卡的音频播放测试。

    GitHub 的 windows-latest 没有音频输出设备，internal/audio 的播放用例会因
    waveOutOpen 失败而超时，导致整个 Windows 打包任务失败；其余包照常跑测试。
    幂等：已含 $TestPkgs 就跳过；上游改写测试命令时打印 !! 提示。
    """
    rel = "windows-app/scripts/build_windows.ps1"
    p = root / rel
    if not p.exists():
        return []
    raw = read_text_keep_newlines(p)
    nl = detect_newline(raw)
    src = to_lf(raw)
    if "$TestPkgs" in src:
        return []

    pattern = r"(?m)^([ \t]*)& \$GoBin test -v \./internal/\.\.\.[ \t]*$"
    m = re.search(pattern, src)
    if not m:
        print(f"!! {rel} 中未找到 `go test ./internal/...` 行，无法跳过云端无声卡测试，请手动检查。", file=sys.stderr)
        return []
    indent = m.group(1)
    repl = (
        f"{indent}# 云端构建机没有声卡：跳过 internal/audio 播放测试（waveOutOpen 无法打开），其余包照常测试。\n"
        f"{indent}$TestPkgs = & $GoBin list ./internal/... | Where-Object {{ $_ -notmatch '/audio$' }}\n"
        f"{indent}& $GoBin test -v @TestPkgs"
    )
    dst = src[: m.start()] + repl + src[m.end():]
    write_text_keep_newlines(p, restore_newlines(dst, nl))
    return [rel]


ONE_CLICK_PREPARE_JOB = r'''  # ===== 小橙子音乐：网页点 Run workflow 也能一键发版 =====
  # 手动触发时：先用 apply_brand.py 套品牌/版本（不改则跳过），提交 main，
  # 自动取下一个可用版本号打 tag，再走下面同一套打包与上传流程。
  prepare-release:
    name: Apply brand & create release tag
    if: github.event_name == 'workflow_dispatch'
    runs-on: ubuntu-latest
    outputs:
      tag: ${{ steps.prep.outputs.tag }}
      sha: ${{ steps.prep.outputs.sha }}
    steps:
      - name: Checkout main
        uses: actions/checkout@v4
        with:
          ref: main
          fetch-depth: 0

      - name: Apply brand, commit and push tag
        id: prep
        run: |
          set -euo pipefail
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          BASE=$(python3 - <<'PY'
          import re
          src = open("apply_brand.py", encoding="utf-8").read()
          m = re.search(r'^DEFAULT_VERSION\s*=\s*["\']([0-9]+\.[0-9]+\.[0-9]+)["\']', src, re.M)
          print(m.group(1) if m else "")
          PY
          )
          [ -n "$BASE" ] || { echo "::error::apply_brand.py 里没有 DEFAULT_VERSION，无法确定版本号"; exit 1; }
          VERSION="$BASE"
          while git ls-remote --exit-code --tags origin "refs/tags/v$VERSION" >/dev/null 2>&1; do
            VERSION=$(python3 - "$VERSION" <<'PY'
          import sys
          a, b, c = map(int, sys.argv[1].split("."))
          print(f"{a}.{b}.{c + 1}")
          PY
          )
          done
          TAG="v$VERSION"
          echo "==> 目标版本：$TAG"
          python3 apply_brand.py --version "$VERSION"
          git add -A
          if git diff --cached --quiet; then
            echo "代码无新增改动，沿用当前 main"
          else
            git commit -m "release: $TAG"
          fi
          git pull --rebase origin main
          git push origin HEAD:main
          git tag -a "$TAG" -m "小橙子音乐 $TAG"
          git push origin "$TAG"
          echo "tag=$TAG" >> "$GITHUB_OUTPUT"
          echo "sha=$(git rev-parse HEAD)" >> "$GITHUB_OUTPUT"
          echo "已推送 tag：$TAG"

'''

ONE_CLICK_FINALIZE_JOB = r'''
  # ===== 小橙子音乐：手动触发流程全部成功后，把草稿转正 =====
  finalize-release:
    name: Publish Release (manual run)
    needs: [prepare-release, build-apk, create-draft-release, build-windows, publish-release]
    if: ${{ !cancelled() && github.event_name == 'workflow_dispatch' && needs.prepare-release.result == 'success' && needs.publish-release.result == 'success' && needs.build-windows.result == 'success' }}
    runs-on: ubuntu-latest
    steps:
      - name: Edit release from draft to published
        env:
          GH_TOKEN: ${{ github.token }}
          TAG: ${{ needs.prepare-release.outputs.tag }}
        run: |
          set -euo pipefail
          gh release edit "$TAG" -R "$GITHUB_REPOSITORY" --draft=false
          echo "已正式发布 $TAG"
'''


def patch_one_click_release(root: Path) -> list[str]:
    """让网页上点 Run workflow（workflow_dispatch）也能一键完成发版。

    原始工作流的手动触发只编译、不建 Release；这里新增 prepare-release：
      * 读 apply_brand.py 的 DEFAULT_VERSION，若该 tag 已存在则 patch +1；
      * 跑 apply_brand.py 套品牌/版本/界面品牌标，提交并推送 main；
      * 推送 tag，再把 tag 传给后续 Android / Windows / 上传任务；
      * 全部成功后 finalize-release 把草稿转正。
    tag 推送（发布脚本）触发的旧流程保持不变。
    幂等：已包含 prepare-release 就跳过。
    """
    rel = ".github/workflows/build-android.yml"
    p = root / rel
    if not p.exists():
        return []
    raw = read_text_keep_newlines(p)
    nl = detect_newline(raw)
    src = to_lf(raw)
    if "  prepare-release:\n" in src:
        return []

    anchor = "  build-apk:\n"
    if anchor not in src:
        print(f"!! {rel} 中未找到 build-apk job，无法加入网页一键发布。", file=sys.stderr)
        return []
    dst = src.replace(anchor, ONE_CLICK_PREPARE_JOB + anchor, 1)

    dst = dst.replace(
        """  build-apk:
    name: Build ${{ matrix.abi }} release APK (${{ matrix.flavor }})
    runs-on: ubuntu-latest
""",
        """  build-apk:
    name: Build ${{ matrix.abi }} release APK (${{ matrix.flavor }})
    needs: prepare-release
    if: ${{ !cancelled() && (github.event_name != 'workflow_dispatch' || needs.prepare-release.result == 'success') }}
    runs-on: ubuntu-latest
""",
        1,
    )
    dst = dst.replace(
        """      - name: Checkout
        uses: actions/checkout@v4
""",
        """      - name: Checkout
        uses: actions/checkout@v4
        with:
          ref: ${{ needs.prepare-release.outputs.sha || github.sha }}
""",
    )
    dst = dst.replace(
        """  create-draft-release:
    name: Create draft Release (if missing)
    if: startsWith(github.ref, 'refs/tags/')
    runs-on: ubuntu-latest
""",
        """  create-draft-release:
    name: Create draft Release (if missing)
    needs: prepare-release
    if: ${{ !cancelled() && ((github.event_name == 'workflow_dispatch' && needs.prepare-release.result == 'success') || startsWith(github.ref, 'refs/tags/')) }}
    runs-on: ubuntu-latest
""",
        1,
    )
    dst = dst.replace(
        """  build-windows:
    name: Build Windows PC packages
    if: startsWith(github.ref, 'refs/tags/')
    needs: create-draft-release
    runs-on: windows-latest
""",
        """  build-windows:
    name: Build Windows PC packages
    needs: [create-draft-release, prepare-release]
    if: ${{ !cancelled() && needs.create-draft-release.result == 'success' && ((github.event_name == 'workflow_dispatch' && needs.prepare-release.result == 'success') || startsWith(github.ref, 'refs/tags/')) }}
    runs-on: windows-latest
""",
        1,
    )
    dst = dst.replace(
        """  publish-release:
    name: Attach APKs to Release (impeller-arm64 first)
    needs: [build-apk, create-draft-release]
    if: startsWith(github.ref, 'refs/tags/')
    runs-on: ubuntu-latest
""",
        """  publish-release:
    name: Attach APKs to Release (impeller-arm64 first)
    needs: [prepare-release, build-apk, create-draft-release]
    if: ${{ !cancelled() && needs.build-apk.result == 'success' && needs.create-draft-release.result == 'success' && ((github.event_name == 'workflow_dispatch' && needs.prepare-release.result == 'success') || startsWith(github.ref, 'refs/tags/')) }}
    runs-on: ubuntu-latest
""",
        1,
    )

    dst = dst.replace("${{ github.ref_name }}", "${{ needs.prepare-release.outputs.tag || github.ref_name }}")
    dst = dst.replace("${GITHUB_REF_NAME}", "${{ needs.prepare-release.outputs.tag || github.ref_name }}")

    if "  finalize-release:\n" not in dst:
        if not dst.endswith("\n"):
            dst += "\n"
        dst += ONE_CLICK_FINALIZE_JOB
    write_text_keep_newlines(p, restore_newlines(dst, nl))
    return [rel]


def patch_ui_brand_mark(root: Path) -> list[str]:
    """把界面里写死的单字旧品牌标「易」换成「小橙子」并适配宽度。

    涉及两处界面：
      * lib/ui/widgets/car_left_player_panel.dart（车机/横屏左栏标题）
      * lib/ui/widgets/touch_sidebar.dart（平板/横屏触屏侧栏，含展开与紧凑两种）
    标记是代码里的 Text('易')，不是图片；客户端已安装的旧图标资源无需处理。
    """
    targets = [
        "lib/ui/widgets/car_left_player_panel.dart",
        "lib/ui/widgets/touch_sidebar.dart",
    ]
    changed: list[str] = []

    # 28x28 的旧单字方块 -> 44x28 的三字品牌标（字号 14 -> 10）
    normal_re = re.compile(
        r"width: 28,(\s*\n\s*height: 28,\s*\n(?:[^\n]*\n){0,10}?\s*"
        r"child: const Text\(\s*\n\s*)'易'(,\s*\n\s*style: TextStyle\(\s*\n\s*"
        r"color: Colors\.white,\s*\n\s*fontWeight: FontWeight\.w800,\s*\n\s*"
        r"fontSize: )14"
    )
    normal_repl = r"width: 44,\g<1>'小橙子'\g<2>10"

    # 32x32 的紧凑侧栏方块 -> 46x32（字号 15 -> 11）
    compact_re = re.compile(
        r"width: 32,(\s*\n\s*height: 32,\s*\n(?:[^\n]*\n){0,10}?\s*"
        r"child: const Text\(\s*\n\s*)'易'(,\s*\n\s*style: TextStyle\(\s*\n\s*"
        r"color: Colors\.white,\s*\n\s*fontWeight: FontWeight\.w800,\s*\n\s*"
        r"fontSize: )15"
    )
    compact_repl = r"width: 46,\g<1>'小橙子'\g<2>11"

    for rel in targets:
        p = root / rel
        if not p.exists():
            continue
        raw = read_text_keep_newlines(p)
        nl = detect_newline(raw)
        src = to_lf(raw)
        dst = src
        for pat, rep in (
            (compact_re, compact_repl),
            (normal_re, normal_repl),
            # 兜底：若上游改了排版导致上面的版式未命中，至少把文字换掉
            (re.compile(r"'易'"), "'小橙子'"),
        ):
            dst = pat.sub(rep, dst)
        if dst != src:
            write_text_keep_newlines(p, restore_newlines(dst, nl))
            changed.append(rel)
    return changed


def ensure_gitattributes(root: Path) -> list[str]:
    """保证 *.sh / *.py 按 LF 检出。

    Windows 上 core.autocrlf=true 会把 release.sh 检出成 CRLF，bash 直接报
    `$'\r': command not found`。在仓库级 .gitattributes 里显式声明后与个人
    配置无关；上游每次覆盖 .gitattributes 后本函数会自动补回来。
    """
    rel = ".gitattributes"
    p = root / rel
    raw = read_text_keep_newlines(p) if p.exists() else ""
    nl = detect_newline(raw)
    src = to_lf(raw)
    lines = src.splitlines()
    needed = ["*.sh text eol=lf", "*.py text eol=lf"]
    missing = [line for line in needed if line not in [l.strip() for l in lines]]
    if not missing:
        return []
    addition = "\n# 小橙子音乐：脚本统一按 LF 检出（Windows 下 CRLF 会导致 bash 无法执行）。\n" + "\n".join(missing) + "\n"
    if src and not src.endswith("\n"):
        src += "\n"
    write_text_keep_newlines(p, restore_newlines(src + addition, nl))
    return [rel]


def check_required_files(root: Path) -> list[str]:
    required = [
        "pubspec.yaml",
        "lib/config/app_config.dart",
        "lib/ui/pages/about_page.dart",
        "windows-app/internal/config/config.go",
        ".github/workflows/publish-release.yml",
        ".github/workflows/build-android.yml",
    ]
    return [rel for rel in required if not (root / rel).exists()]


def main() -> int:
    parser = argparse.ArgumentParser(description="套用小橙子音乐品牌 / 版本 / 更新仓库")
    parser.add_argument("--version", default=DEFAULT_VERSION, help=f"应用版本 X.Y.Z（默认 {DEFAULT_VERSION}）")
    parser.add_argument("--root", default=".", help="仓库根目录（默认当前目录）")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    missing = check_required_files(root)
    if missing:
        print("缺少以下文件，请先把原作者仓库的全部文件复制过来（保留 .git）：", file=sys.stderr)
        for rel in missing:
            print(f"  - {rel}", file=sys.stderr)
        return 1

    version = args.version.strip().lstrip("vV")

    upstream_version = ""
    pubspec = root / "pubspec.yaml"
    if pubspec.exists():
        m = re.search(r"(?m)^version:\s*([0-9]+\.[0-9]+\.[0-9]+)", read_text_keep_newlines(pubspec))
        if m:
            upstream_version = m.group(1)

    changed_files: list[str] = []
    total_replacements = 0

    for path in iter_text_files(root):
        try:
            src = read_text_keep_newlines(path)
        except (UnicodeDecodeError, OSError):
            continue
        dst, count = replace_brand(src)
        if count and dst != src:
            write_text_keep_newlines(path, dst)
            changed_files.append(str(path.relative_to(root)))
            total_replacements += count

    version_files = apply_version(root, version)
    doc_files = sync_docs_version(root, upstream_version, version)
    workflow_files = patch_workflow(root)
    extras_files = patch_release_extras(root)
    checksum_files = patch_windows_checksums(root)
    oneclick_files = patch_one_click_release(root)
    script_files = patch_windows_script(root)
    badge_files = patch_ui_brand_mark(root)
    attr_files = ensure_gitattributes(root)

    print(f"版本：v{version}（versionCode {version_code(version)}）")
    print(f"品牌替换：{total_replacements} 处，涉及 {len(changed_files)} 个文件")
    for rel in changed_files:
        print(f"  ~ {rel}")
    if version_files:
        print("版本文件：")
        for rel in version_files:
            print(f"  ~ {rel}")
    if doc_files:
        print("文档版本号：")
        for rel in doc_files:
            print(f"  ~ {rel}")
    if workflow_files:
        print("签名兼容：")
        for rel in workflow_files:
            print(f"  ~ {rel}")
    if extras_files:
        print("云端打包（Windows / 自动草稿）：")
        for rel in extras_files:
            print(f"  ~ {rel}")
    if checksum_files:
        print("Windows 校验清单：")
        for rel in checksum_files:
            print(f"  ~ {rel}")
    if oneclick_files:
        print("网页一键发布（Run workflow 自动发版）：")
        for rel in oneclick_files:
            print(f"  ~ {rel}")
    if script_files:
        print("Windows 云端测试兼容：")
        for rel in script_files:
            print(f"  ~ {rel}")
    if badge_files:
        print("界面品牌标（易 -> 小橙子）：")
        for rel in badge_files:
            print(f"  ~ {rel}")
    if attr_files:
        print("换行规则：")
        for rel in attr_files:
            print(f"  ~ {rel}")
    print("\n完成。请检查 git diff，确认无误后提交并打 tag。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
