# 小橙子音乐 · 上游同步与发版说明

本仓库是 `e-cells/E-cells-Music` 的品牌分支。**除品牌、版本号、更新仓库地址、签名 Secrets 命名外，其余代码与原作者保持一致。**

## 一、以后同步原作者更新（3 步）

1. 用原作者仓库的全部文件覆盖本仓库（保留 `.git`、根目录的 `apply_brand.py` 和本文件）。
2. 在仓库根目录执行：

   ```bash
   python apply_brand.py --version 2.0.7
   ```

   （`--version` 写你要发的版本号；不写默认用脚本里的 `DEFAULT_VERSION`。）
3. 检查 `git diff`，确认无误后提交并推送 `main`。

脚本会自动完成：

- 品牌替换：`易格音乐` → `小橙子音乐`、`ECellsMusic` → `XiaoChengziMusic`、附件前缀 `e-cells-music` / `ecells-music` → `xcz-music`、仓库地址 → `dyr1980/E-cells-Music`。
- 版本号同步：`pubspec.yaml`、`lib/config/app_config.dart`、Windows `config.go`、安装器/构建脚本、manifest、文档下载链接、前端兜底文案。
- 恢复并适配工作流：`publish-release.yml` 必须存在（原样保留）；`build-android.yml` 的签名步骤兼容 `RELEASE_KEYSTORE_PASSWORD` 与 `RELEASE_STORE_PASSWORD`，别名优先取 `RELEASE_KEY_ALIAS`，没配则用 keytool 自动识别 keystore 别名，最后兜底 `shiyin`。
- 保留你关于页的专属标语「小橙子，懂你的每一首热爱」。

## 二、品牌 / 版本 / 自动更新真正涉及的源码文件

| 类别 | 文件 | 改什么 |
|---|---|---|
| 全局配置（Android 更新源） | `lib/config/app_config.dart` | `appName`、`appVersion`、`appVersionCode`、`githubRepoOwner`、UA |
| 版本（Android） | `pubspec.yaml` | `version: X.Y.Z+N`、`description`、`homepage` |
| 应用名 | `android/app/src/main/AndroidManifest.xml` | `android:label` |
| 关于页 | `lib/ui/pages/about_page.dart` | 仓库链接、显示名、标语 |
| 全局配置（Windows 更新源） | `windows-app/internal/config/config.go` | `AppName`、`AppNameEn`、`AppVersion`、`AppVersionCode`、4 个 GitHub 地址、UA |
| Windows 安装器 | `windows-app/installer/setup.iss`、`setup.nsi` | 应用名、exe 名、输出文件名、AppId |
| Windows 构建脚本 | `windows-app/scripts/build_windows.ps1`、`build_installer.ps1` | 默认版本、产物前缀、文案 |
| Windows 界面文案 | `frontend/index.html`、`src/App.tsx`、`src/pages/LibraryViews.tsx`、`internal/win32/*.go` | 标题、托盘、提示、关于页 |
| 发版工作流 | `.github/workflows/build-android.yml`、`publish-release.yml` | **两个都要保留**；前者已加签名兼容 |

其余 80 多个文件只是注释、日志前缀、测试断言里的品牌字样，由脚本统一替换，不需要手工维护。

## 三、不能改的东西（改了会无法覆盖安装或丢数据）

- Android 包名 `com.muye.ecells.music`、`namespace`（改了不能覆盖安装旧版）
- Release 签名 keystore 与别名（沿用原签名才能覆盖升级；别名默认 `shiyin`）
- `shiyin_music`（pubspec name）、`shiyin_cache` / `shiyin_downloads` / `shiyin_play_cache` 目录、`legacy_migration` 的数据 key（改了老用户数据丢失）
- Rust crate 名、Go module 名 `ecellsmusic`、`cmd/ecellsmusic` 目录（纯内部标识，不影响品牌显示）
- 附件命名后缀 `-{flavor}-{abi}.apk`、`-windows-{x64,x86,arm64}-setup.exe` / `-portable.zip`（应用内更新按后缀选包；前缀 `xcz-music` 可换）

## 四、发版流程（与原作者一致，Android + Windows 双端）

1. 改版本号并同步：本地跑 `python apply_brand.py --version X.Y.Z`，或手动改上表两处核心配置。确保 `pubspec.yaml` 的 `version` 与 tag 一致，`appVersionCode = X*1000000+Y*1000+Z`。
2. 提交并推送 `main`。
3. 先建**草稿** Release（工作流只往已存在的 Release 挂附件）：

   ```bash
   gh release create vX.Y.Z --draft --title "小橙子音乐 vX.Y.Z" --notes "<更新内容>"
   ```

4. 打 tag 触发 Android 流水线（3 个 APK + 5 个 `.sha256`，共 10 个附件）：

   ```bash
   git tag vX.Y.Z && git push origin vX.Y.Z
   ```

5. 本机（Windows，装好 Inno Setup 6）构建 Windows 端：

   ```powershell
   cd windows-app
   powershell -ExecutionPolicy Bypass -File .\scripts\build_windows.ps1 -Version X.Y.Z
   ```

   产物在 `windows-app\dist`，生成/上传 12 个附件 + `checksums.txt`：

   ```bash
   cd windows-app/dist
   for f in xcz-music-*-setup.exe xcz-music-*-portable.zip; do sha256sum "$f" > "$f.sha256"; done
   gh release upload vX.Y.Z xcz-music-*-setup.exe* xcz-music-*-portable.zip* checksums.txt
   ```

6. 等 Android 工作流全绿，`Publish Release` 会自动把草稿转正。
7. 核对 Release 共 **23 个附件**：Android 10 + Windows 12 + `checksums.txt` 1。

## 五、Secrets 配置

| Secret | 必填 | 说明 |
|---|---|---|
| `RELEASE_KEYSTORE_BASE64` | 是 | 你的 keystore base64 |
| `RELEASE_KEYSTORE_PASSWORD` 或 `RELEASE_STORE_PASSWORD` | 是 | 二选一，脚本都认 |
| `RELEASE_KEY_ALIAS` | 否 | 不填会自动从 keystore 识别，再兜底 `shiyin` |

没配签名时会回退 debug 签名，打出的包**不能覆盖安装正式版**，发版前请确认 `Prepare release signing` 日志出现 `Using release keystore from secrets`。
