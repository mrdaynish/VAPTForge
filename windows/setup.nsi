Unicode True
!include "MUI2.nsh"
!include "LogicLib.nsh"
Name "VAPTForge 5.0.0"
OutFile "../downloads/VAPTForge-Setup-x64.exe"
InstallDir "$LOCALAPPDATA\Programs\VAPTForge"
RequestExecutionLevel user
SetCompressor /SOLID lzma
!define MUI_ICON "app.ico"
!define MUI_UNICON "app.ico"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\VAPTForge"
VIProductVersion "5.0.0.0"
VIAddVersionKey /LANG=1033 "ProductVersion" "5.0.0"
VIAddVersionKey /LANG=1033 "ProductName" "VAPTForge"
VIAddVersionKey /LANG=1033 "CompanyName" "Mohammad Danish"
VIAddVersionKey /LANG=1033 "FileDescription" "VAPTForge Setup (x64)"
VIAddVersionKey /LANG=1033 "FileVersion" "5.0.0.0"
VIAddVersionKey /LANG=1033 "LegalCopyright" "Copyright 2026 Mohammad Danish"
!define MUI_WELCOMEPAGE_TEXT "Install the local assessment workspace for this Windows account. Close VAPTForge before updating. Your assessment database is kept separately in your local application data folder."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "../LICENSE"
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\VAPTForge.exe"
!insertmacro MUI_PAGE_FINISH
!define MUI_UNCONFIRMPAGE_TEXT_TOP "Remove the application and shortcuts? Your workspace database will remain in your local application data folder."
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
!include "x64.nsh"
Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "VAPTForge requires 64-bit Windows."
    Abort
  ${EndIf}
FunctionEnd
Section
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  File /r "..\dist\VAPTForge\*.*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\VAPTForge.lnk" "$INSTDIR\VAPTForge.exe"
  CreateShortcut "$DESKTOP\VAPTForge.lnk" "$INSTDIR\VAPTForge.exe"
  WriteRegStr HKCU "${KEY}" "DisplayName" "VAPTForge"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "5.0.0"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\VAPTForge.exe"
  WriteRegStr HKCU "${KEY}" "Publisher" "Mohammad Danish"
  WriteRegStr HKCU "${KEY}" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
  WriteRegDWORD HKCU "${KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
SectionEnd
Section "Uninstall"
  SetShellVarContext current
  Delete "$SMPROGRAMS\VAPTForge.lnk"
  Delete "$DESKTOP\VAPTForge.lnk"
  DeleteRegKey HKCU "${KEY}"
  !include "remove.nsh"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
