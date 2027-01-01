; 小橙子音乐 (XiaoChengzi Music) 轻量级 Windows 安装包脚本 (NSIS LZMA)
; 用法: makensis /DVERSION=2.0.7 /DARCH=x64 /DEXE_PATH=..\dist\xcz-music-v2.0.7-windows-x64.exe setup.nsi

!ifndef VERSION
  !define VERSION "2.0.7"
!endif
!ifndef ARCH
  !define ARCH "x64"
!endif
!ifndef EXE_PATH
  !define EXE_PATH "..\dist\xcz-music-v${VERSION}-windows-${ARCH}.exe"
!endif

Name "小橙子音乐 v${VERSION} (${ARCH})"
OutFile "..\dist\xcz-music-v${VERSION}-windows-${ARCH}-setup.exe"
InstallDir "$LOCALAPPDATA\XiaoChengziMusic"
RequestExecutionLevel user
SetCompressor /SOLID lzma
Unicode true

Page directory
Page instfiles
UninstPage confirm
UninstPage instfiles

Section "Main"
  SetOutPath "$INSTDIR"
  File "/oname=XiaoChengziMusic.exe" "${EXE_PATH}"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateDirectory "$SMPROGRAMS\小橙子音乐"
  CreateShortCut "$SMPROGRAMS\小橙子音乐\小橙子音乐.lnk" "$INSTDIR\XiaoChengziMusic.exe"
  CreateShortCut "$SMPROGRAMS\小橙子音乐\卸载小橙子音乐.lnk" "$INSTDIR\Uninstall.exe"
  CreateShortCut "$DESKTOP\小橙子音乐.lnk" "$INSTDIR\XiaoChengziMusic.exe"
SectionEnd

Section "Uninstall"
  Delete "$DESKTOP\小橙子音乐.lnk"
  Delete "$SMPROGRAMS\小橙子音乐\小橙子音乐.lnk"
  Delete "$SMPROGRAMS\小橙子音乐\卸载小橙子音乐.lnk"
  RMDir "$SMPROGRAMS\小橙子音乐"
  Delete "$INSTDIR\XiaoChengziMusic.exe"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
