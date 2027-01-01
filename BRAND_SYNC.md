# 小橙子音乐 · 上游同步与发版说明

本仓库是 `e-cells/E-cells-Music` 的品牌分支。**除品牌、版本号、更新仓库地址、签名 Secrets 命名外，其余代码与原作者保持一致。**

## 一、以后同步原作者更新（3 步）

1. 用原作者仓库的全部文件覆盖本仓库（保留 `.git`，以及根目录自己新增的 `apply_brand.py`、`BRAND_SYNC.md`、`release.sh`）。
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

| 类别                | 文件                                                                                     | 改什么                                                                  |
| ----------------- | -------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| 全局配置（Android 更新源） | `lib/config/app_config.dart`                                                           | `appName`、`appVersion`、`appVersionCode`、`githubRepoOwner`、UA         |
| 版本（Android）       | `pubspec.yaml`                                                                         | `version: X.Y.Z+N`、`description`、`homepage`                          |
| 应用名               | `android/app/src/main/AndroidManifest.xml`                                             | `android:label`                                                      |
| 关于页               | `lib/ui/pages/about_page.dart`                                                         | 仓库链接、显示名、标语                                                          |
| 全局配置（Windows 更新源） | `windows-app/internal/config/config.go`                                                | `AppName`、`AppNameEn`、`AppVersion`、`AppVersionCode`、4 个 GitHub 地址、UA |
| Windows 安装器       | `windows-app/installer/setup.iss`、`setup.nsi`                                          | 应用名、exe 名、输出文件名、AppId                                                |
| Windows 构建脚本      | `windows-app/scripts/build_windows.ps1`、`build_installer.ps1`                          | 默认版本、产物前缀、文案                                                         |
| Windows 界面文案      | `frontend/index.html`、`src/App.tsx`、`src/pages/LibraryViews.tsx`、`internal/win32/*.go` | 标题、托盘、提示、关于页                                                         |
| 发版工作流             | `.github/workflows/build-android.yml`、`publish-release.yml`                            | **两个都要保留**；前者已加签名兼容                                                  |

其余 80 多个文件只是注释、日志前缀、测试断言里的品牌字样，由脚本统一替换，不需要手工维护。

## 三、不能改的东西（改了会无法覆盖安装或丢数据）

- Android 包名 `com.muye.ecells.music`、`namespace`（改了不能覆盖安装旧版）
- Release 签名 keystore 与别名（沿用原签名才能覆盖升级；别名默认 `shiyin`）
- `shiyin_music`（pubspec name）、`shiyin_cache` / `shiyin_downloads` / `shiyin_play_cache` 目录、`legacy_migration` 的数据 key（改了老用户数据丢失）
- Rust crate 名、Go module 名 `ecellsmusic`、`cmd/ecellsmusic` 目录（纯内部标识，不影响品牌显示）
- 附件命名后缀 `-{flavor}-{abi}.apk`、`-windows-{x64,x86,arm64}-setup.exe` / `-portable.zip`（应用内更新按后缀选包；前缀 `xcz-music` 可换）

## 四、发版流程（一键脚本，Android + Windows 双端）

一次性准备（只需做一次）：

1. 安装 [GitHub CLI](https://cli.github.com/) 并登录：
   ```bash
   winget install GitHub.cli
   gh auth login
   ```
2. 确认已装 Inno Setup 6（PC 端安装包需要）。
3. 把本目录的 `release.sh` 放到仓库根目录并提交推送：
   ```bash
   git add release.sh BRAND_SYNC.md && git commit -m "chore: 添加一键发版脚本" && git push origin main
   ```

以后每次发版（改完版本号、已提交并推送 `main` 之后）：

```bash
bash release.sh 2.0.7 --notes "本次更新内容"
```

脚本自动完成全部流程，不用再开网页：

1. 校验工作区干净、本地与远端同步、版本号一致、tag/Release 未被占用
2. 在 Windows 上构建 PC 端 6 个产物（3 架构 setup.exe + 3 架构 portable.zip）
3. 生成 6 个 `.sha256` 与 `checksums.txt`
4. 打 tag 并推送，触发 Android 流水线（约 8 分钟）
5. 立刻创建草稿 Release 并上传 Windows 附件
6. 等 Android 全绿后 `Publish Release` 自动转正
7. 核对最终附件 **23 个**

可选参数：

| 参数               | 作用                              |
| ---------------- | ------------------------------- |
| `--notes "更新内容"` | 写入 Release 正文（应用内更新弹窗展示）        |
| `--android-only` | 不构建 Windows，只发 Android（附件 10 个） |
| `--no-wait`      | 上传完就退出，不等待构建                    |
| `--help`         | 查看用法                            |

如果脚本报「pubspec.yaml 版本是 X，不是 Y」，先执行 `python apply_brand.py --version Y`、提交并推送 `main`，再运行脚本。

> 手动流程（脚本不可用时）见下：先建草稿 Release `gh release create vX.Y.Z --draft --verify-tag --title "小橙子音乐 vX.Y.Z" --notes "..."`，再 `git tag vX.Y.Z && git push origin vX.Y.Z`，然后运行 `build_windows.ps1 -Version X.Y.Z` 并上传 12 个附件 + `checksums.txt`，最后等 Publish Release 自动转正。

## 五、Secrets 配置

| Secret                                                 | 必填 | 说明                              |
| ------------------------------------------------------ | -- | ------------------------------- |
| `RELEASE_KEYSTORE_BASE64`                              | 是  | 你的 keystore base64              |
| `RELEASE_KEYSTORE_PASSWORD` 或 `RELEASE_STORE_PASSWORD` | 是  | 二选一，脚本都认                        |
| `RELEASE_KEY_ALIAS`                                    | 否  | 不填会自动从 keystore 识别，再兜底 `shiyin` |

没配签名时会回退 debug 签名，打出的包**不能覆盖安装正式版**，发版前请确认 `Prepare release signing` 日志出现 `Using release keystore from secrets`。
