; NSIS Installer Script - Binary R/W
; Build: makensis /DAPP_VERSION=1.0.0 installer\BinaryRW.nsi

Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
!include "FileFunc.nsh"

!ifndef APP_VERSION
  !define APP_VERSION "1.0.0"
!endif

!define APP_NAME "Binary R-W"
!define PUBLISHER "Dedi Wibowo"
!define EXE_NAME "Binary R-W.exe"
!define DIST_DIR "..\dist\Binary R-W"
!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_NAME}"

Name "${APP_NAME}"
OutFile "output\${APP_NAME}-Setup-${APP_VERSION}.exe"
InstallDir "$ProgramFiles64\${APP_NAME}"
InstallDirRegKey HKLM "${UNINSTALL_KEY}" "InstallLocation"
RequestExecutionLevel admin

!define MUI_ICON "..\app\ui\assets\feather.ico"
!define MUI_UNICON "..\app\ui\assets\feather.ico"

!define MUI_ABORTWARNING

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "..\README.md"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_UNPAGE_FINISH

!insertmacro MUI_LANGUAGE "English"

Section "Install" SEC_MAIN
  SetShellVarContext all
  SetOutPath "$INSTDIR"
  File /r "${DIST_DIR}\*.*"

  ; Shared profiles directory for all users
  CreateDirectory "$PROGRAMDATA\Binary R-W\profiles"

  ; Copy default profiles once (do not overwrite user edits)
  ${If} ${FileExists} "$PROGRAMDATA\Binary R-W\profiles\ConfigLsm.json"
  ${Else}
    CopyFiles /SILENT "$INSTDIR\_internal\app\profiles\*.json" "$PROGRAMDATA\Binary R-W\profiles"
  ${EndIf}

  CreateDirectory "$SMPROGRAMS\${APP_NAME}"
  CreateShortcut "$SMPROGRAMS\${APP_NAME}\${APP_NAME}.lnk" "$INSTDIR\${EXE_NAME}"
  CreateShortcut "$DESKTOP\${APP_NAME}.lnk" "$INSTDIR\${EXE_NAME}"

  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKLM "${UNINSTALL_KEY}" "DisplayName" "${APP_NAME}"
  WriteRegStr HKLM "${UNINSTALL_KEY}" "DisplayVersion" "${APP_VERSION}"
  WriteRegStr HKLM "${UNINSTALL_KEY}" "Publisher" "${PUBLISHER}"
  WriteRegStr HKLM "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKLM "${UNINSTALL_KEY}" "UninstallString" "$INSTDIR\Uninstall.exe"
  WriteRegDWORD HKLM "${UNINSTALL_KEY}" "NoModify" 1
  WriteRegDWORD HKLM "${UNINSTALL_KEY}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  SetShellVarContext all
  Delete "$DESKTOP\${APP_NAME}.lnk"
  Delete "$SMPROGRAMS\${APP_NAME}\${APP_NAME}.lnk"
  RMDir "$SMPROGRAMS\${APP_NAME}"

  Delete "$INSTDIR\Uninstall.exe"
  RMDir /r "$INSTDIR"

  ; Keep profiles by default, ask before delete
  MessageBox MB_YESNO|MB_ICONQUESTION \
    "Hapus juga data profile bersama di $PROGRAMDATA\Binary R-W\profiles ?" IDNO +2
  RMDir /r "$PROGRAMDATA\Binary R-W"

  DeleteRegKey HKLM "${UNINSTALL_KEY}"
SectionEnd
