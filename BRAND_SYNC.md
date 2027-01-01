# 小橙子音乐 · 上游同步与发版说明

本仓库是 `e-cells/E-cells-Music` 的品牌分支。**除品牌、版本号、更新仓库地址、签名 Secrets 命名外，其余代码与原作者保持一致。**

## 一、以后同步原作者更新（2 步）

1. 用原作者仓库的全部文件覆盖本仓库（保留 `.git`，以及根目录自己新增的 `apply_brand.py`、`BRAND_SYNC.md`、`release.sh`）。
2. 在仓库根目录执行一条命令（自动套品牌/版本、提交推送、打 tag、触发云端发布）：
   ```bash
   bash release.sh 2.0.7
   ```
   若只想先套用不发布，可单独运行 `python apply_brand.py --version 2.0.7`，检查 `git diff` 后再提交。

脚本会自动完成：

- 品牌替换：`易格音乐` → `小橙子音乐`、`ECellsMusic` → `XiaoChengziMusic`、附件前缀 `e-cells-music` / `ecells-music` → `xcz-music`、仓库地址 → `dyr1980/E-cells-Music`。
- 版本号同步：`pubspec.yaml`、`lib/config/app_config.dart`、Windows `config.go`、安装器/构建脚本、manifest、文档下载链接、前端兜底文案。
- 恢复并适配工作流：`publish-release.yml` 原样保留；`build-android.yml` 的签名步骤兼容 `RELEASE_KEYSTORE_PASSWORD` 与 `RELEASE_STORE_PASSWORD`，别名优先取 `RELEASE_KEY_ALIAS`，没配则用 keytool 自动识别 keystore 别名，最后兜底 `shiyin`。
- 往 `build-android.yml` 追加两个云端任务：`create-draft-release`（tag 推送后自动建草稿 Release）和 `build-windows`（在 GitHub 的 Windows 机器上打 PC 端 6 个包 + 校验文件），所以**本机不需要装 gh 或 Inno Setup**。
- 保留你关于页的专属标语「小橙子，懂你的每一首热爱」。
- 把车机左栏、触屏侧栏标题旁写死的品牌方块 `'易'` 改成 `'小橙子'`，并自动调整方块宽度和字号。
- 保证 `.gitattributes` 有 `*.sh` / `*.py` 的 LF 规则。

## 二、品牌 / 版本 / 自动更新真正涉及的源码文件

| 类别                 | 文件                                                                                     | 改什么                                                                  |
| ------------------ | -------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| 全局配置（Android 更新源）  | `lib/config/app_config.dart`                                                           | `appName`、`appVersion`、`appVersionCode`、`githubRepoOwner`、UA         |
| 版本（Android）        | `pubspec.yaml`                                                                         | `version: X.Y.Z+N`、`description`、`homepage`                          |
| 应用名                | `android/app/src/main/AndroidManifest.xml`                                             | `android:label`                                                      |
| 关于页                | `lib/ui/pages/about_page.dart`                                                         | 仓库链接、显示名、标语                                                          |
| 界面品牌标（车机左栏 / 触屏侧栏） | `lib/ui/widgets/car_left_player_panel.dart`、`lib/ui/widgets/touch_sidebar.dart`        | 写死的单字 `'易'` → `'小橙子'`，并自动加宽红底方块、缩小字号适配                               |
| 全局配置（Windows 更新源）  | `windows-app/internal/config/config.go`                                                | `AppName`、`AppNameEn`、`AppVersion`、`AppVersionCode`、4 个 GitHub 地址、UA |
| Windows 安装器        | `windows-app/installer/setup.iss`、`setup.nsi`                                          | 应用名、exe 名、输出文件名、AppId                                                |
| Windows 构建脚本       | `windows-app/scripts/build_windows.ps1`、`build_installer.ps1`                          | 默认版本、产物前缀、文案                                                         |
| Windows 界面文案       | `frontend/index.html`、`src/App.tsx`、`src/pages/LibraryViews.tsx`、`internal/win32/*.go` | 标题、托盘、提示、关于页                                                         |
| 发版工作流              | `.github/workflows/build-android.yml`、`publish-release.yml`                            | **两个都要保留**；前者由脚本加签名兼容与云端 Windows/草稿任务                                |

其余 80 多个文件只是注释、日志前缀、测试断言里的品牌字样，由脚本统一替换，不需要手工维护。

## 三、不能改的东西（改了会无法覆盖安装或丢数据）

- Android 包名 `com.muye.ecells.music`、`namespace`（改了不能覆盖安装旧版）
- Release 签名 keystore 与别名（沿用原签名才能覆盖升级；别名默认 `shiyin`）
- `shiyin_music`（pubspec name）、`shiyin_cache` / `shiyin_downloads` / `shiyin_play_cache` 目录、`legacy_migration` 的数据 key（改了老用户数据丢了）
- Rust crate 名、Go module 名 `ecellsmusic`、`cmd/ecellsmusic` 目录（纯内部标识，不影响品牌显示）
- 附件命名后缀 `-{flavor}-{abi}.apk`、`-windows-{x64,x86,arm64}-setup.exe` / `-portable.zip`（应用内更新按后缀选包；前缀 `xcz-music` 可换）

## 四、发版流程（一条命令，脚本跑完就自动发布）

同步完、或单纯发新版本时，在仓库根目录执行一条命令即可：

```bash
bash release.sh 2.0.7
```

脚本自动完成：

1. 运行 `apply_brand.py --version 2.0.7`（品牌、版本号、工作流一次同步好）
2. `git add -A` 自动提交并推送 `main`
3. 打 `v2.0.7` tag 并推送

之后全由 GitHub 云端自动完成（你不需要开网页、不需要 gh、不需要装 Inno Setup）：

4. `create-draft-release` 任务自动建草稿 Release
5. `build-apk` 打 3 个 Android APK + `publish-release` 上传 10 个附件
6. `build-windows` 在 windows-latest 上装 Inno Setup 6，打 6 个 PC 安装包/便携包并上传 12 个附件 + `checksums.txt`
7. 全部任务成功后，原作者 `publish-release.yml` 自动把草稿转成正式发布

约 15 分钟后到 `Releases` 看 `v2.0.7`，附件应为 **23 个**。

说明与注意：

- **更新弹窗文案**：默认标题/正文是「小橙子音乐 vX.Y.Z」；发布后可在 GitHub 网页点 Release 的编辑（铅笔）改正文，应用内更新会显示改后的内容。
- **想提前自定义文案**：也可以在跑脚本前先去网页 `Releases` 把 `vX.Y.Z` 存成草稿并写好正文，云端会复用已有草稿，不会覆盖。
- Windows 云端任务首次运行约 10~15 分钟（下载 Go 1.20.14、npm 依赖、装 Inno Setup 6）。
- 任意任务失败，Release 会留在草稿状态；修好后在 Actions 点 **Re-run all jobs**，或删掉 tag/Release 后重跑脚本。
- 手动点 Actions 的 Run workflow（workflow_dispatch）只用于验证编译，不会建 Release、不会发布。
- 仓库需在 Settings → Secrets 配好签名，见第五节；否则 Android 包会回退 debug 签名。
- 环境要求：电脑有 Git Bash 和 Python（脚本会调用 `python apply_brand.py`）。

## 五、Secrets 配置

| Secret                                                 | 必填 | 说明                              |
| ------------------------------------------------------ | -- | ------------------------------- |
| `RELEASE_KEYSTORE_BASE64`                              | 是  | 你的 keystore base64              |
| `RELEASE_KEYSTORE_PASSWORD` 或 `RELEASE_STORE_PASSWORD` | 是  | 二选一，脚本都认                        |
| `RELEASE_KEY_ALIAS`                                    | 否  | 不填会自动从 keystore 识别，再兜底 `shiyin` |

没配签名时会回退 debug 签名，打出的包**不能覆盖安装正式版**，发版前请确认 `Prepare release signing` 日志出现 `Using release keystore from secrets`。
