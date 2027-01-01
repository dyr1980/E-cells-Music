# 小橙子音乐 · 上游同步与发版说明

本仓库是 `e-cells/E-cells-Music` 的品牌分支。**除品牌、版本号、更新仓库地址、签名 Secrets 命名外，其余代码与原作者保持一致。**

## 一、以后同步原作者更新（3 步）

1. 用原作者仓库的全部文件覆盖本仓库（保留 `.git`，以及根目录自己新增的 `apply_brand.py`、`BRAND_SYNC.md`、`release.sh`）。
2. 在仓库根目录执行：
   ```bash
   python apply_brand.py --version 2.0.7
   ```
   （`--version` 写你要发的版本号；不写默认用脚本里的 `DEFAULT_VERSION`。）
3. 检查 `git diff`，确认无误后提交并推送 `main`；要发版就再推一个 tag（见第四节）。

脚本会自动完成：

- 品牌替换：`易格音乐` → `小橙子音乐`、`ECellsMusic` → `XiaoChengziMusic`、附件前缀 `e-cells-music` / `ecells-music` → `xcz-music`、仓库地址 → `dyr1980/E-cells-Music`。
- 版本号同步：`pubspec.yaml`、`lib/config/app_config.dart`、Windows `config.go`、安装器/构建脚本、manifest、文档下载链接、前端兜底文案。
- 恢复并适配工作流：`publish-release.yml` 原样保留；`build-android.yml` 的签名步骤兼容 `RELEASE_KEYSTORE_PASSWORD` 与 `RELEASE_STORE_PASSWORD`，别名优先取 `RELEASE_KEY_ALIAS`，没配则用 keytool 自动识别 keystore 别名，最后兜底 `shiyin`。
- 往 `build-android.yml` 追加两个云端任务：`create-draft-release`（tag 推送后自动建草稿 Release）和 `build-windows`（在 GitHub 的 Windows 机器上打 PC 端 6 个包 + 校验文件），所以**本机不需要装 gh 或 Inno Setup**。
- 保留你关于页的专属标语「小橙子，懂你的每一首热爱」。
- 保证 `.gitattributes` 有 `*.sh` / `*.py` 的 LF 规则。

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
| 发版工作流             | `.github/workflows/build-android.yml`、`publish-release.yml`                            | **两个都要保留**；前者由脚本加签名兼容与云端 Windows/草稿任务                                |

其余 80 多个文件只是注释、日志前缀、测试断言里的品牌字样，由脚本统一替换，不需要手工维护。

## 三、不能改的东西（改了会无法覆盖安装或丢数据）

- Android 包名 `com.muye.ecells.music`、`namespace`（改了不能覆盖安装旧版）
- Release 签名 keystore 与别名（沿用原签名才能覆盖升级；别名默认 `shiyin`）
- `shiyin_music`（pubspec name）、`shiyin_cache` / `shiyin_downloads` / `shiyin_play_cache` 目录、`legacy_migration` 的数据 key（改了老用户数据丢了）
- Rust crate 名、Go module 名 `ecellsmusic`、`cmd/ecellsmusic` 目录（纯内部标识，不影响品牌显示）
- 附件命名后缀 `-{flavor}-{abi}.apk`、`-windows-{x64,x86,arm64}-setup.exe` / `-portable.zip`（应用内更新按后缀选包；前缀 `xcz-music` 可换）

## 四、发版流程（推 tag 即自动发布，本机零工具）

准备好版本号并已把 `main` 推上去之后，只需两条命令：

```bash
git tag v2.0.7
git push origin v2.0.7
```

之后什么都不用做，GitHub 云端自动完成：

1. `create-draft-release`：自动建草稿 Release（已存在则跳过，不会覆盖你预先写好的更新说明）。
2. `build-apk`（3 个变体）+ `publish-release`：打 Android，上传 3 个 APK、2 个旧名别名 APK 和 5 个 `.sha256`，共 10 个附件。
3. `build-windows`（windows-latest）：装 Inno Setup 6，跑 `build_windows.ps1` 打 6 个 PC 安装包/便携包，生成 6 个 `.sha256` 与 `checksums.txt`，共 13 个附件。
4. 全部任务成功后，原作者 `publish-release.yml` 自动把草稿转正式发布。最终 **23 个附件**。

说明与注意：

- **想自定义更新弹窗文案**：在推 tag 前先去 GitHub 网页 `Releases → Draft a new release` 把 `v2.0.7` 存成草稿并写好正文，工作流检测到已有草稿会直接复用；不建也可以，默认正文是「小橙子音乐 v2.0.7」，发布后也能在网页修改正文。
- Windows 云端任务首次运行约 10~15 分钟（要下载 Go 1.20.14 与 npm 依赖、装 Inno Setup 6）；总时长约 15 分钟。
- 任意一个任务失败，Release 会留在草稿状态。修好后到 Actions 页面点失败的 workflow → **Re-run all jobs** 即可；或者删掉 tag/Release 重来。
- 手动点 Actions 的 Run workflow（workflow_dispatch）只用于验证编译，不会建 Release、不会发布。
- 仓库需在 Settings → Secrets 配好签名，见第五节；否则 Android 包会回退 debug 签名。

## 五、可选：本地一键发版（应急用，平时不用）

仓库根目录还保留着 `release.sh`，用于不走云端、全在本机打包的应急方案。它需要 `gh` 已登录且装了 Inno Setup 6：

```bash
bash release.sh 2.0.7 --notes "本次更新内容"
```

流程与本机打包一致（本机打 Windows → 推 tag → 建草稿 → 上传 → 等 Android → 自动转正）。不用这个脚本时，完全可以忽略它。

## 六、Secrets 配置

| Secret                                                 | 必填 | 说明                              |
| ------------------------------------------------------ | -- | ------------------------------- |
| `RELEASE_KEYSTORE_BASE64`                              | 是  | 你的 keystore base64              |
| `RELEASE_KEYSTORE_PASSWORD` 或 `RELEASE_STORE_PASSWORD` | 是  | 二选一，脚本都认                        |
| `RELEASE_KEY_ALIAS`                                    | 否  | 不填会自动从 keystore 识别，再兜底 `shiyin` |

没配签名时会回退 debug 签名，打出的包**不能覆盖安装正式版**，发版前请确认 `Prepare release signing` 日志出现 `Using release keystore from secrets`。
