Unicode true
!include MUI2.nsh
!include FileFunc.nsh
!ifndef VERSION
!define VERSION 1.0.0
!endif
Name "Panneau PC"
OutFile "${SORTIE}"
InstallDir "$LOCALAPPDATA\Programs\Panneau PC"
RequestExecutionLevel user
SetCompressor /SOLID lzma
ManifestDPIAware true
VIProductVersion "${VERSION}.0"
VIAddVersionKey /LANG=1036 "ProductName" "Panneau PC"
VIAddVersionKey /LANG=1036 "FileDescription" "Installation de Panneau PC"
VIAddVersionKey /LANG=1036 "FileVersion" "${VERSION}"
VIAddVersionKey /LANG=1036 "ProductVersion" "${VERSION}"
VIAddVersionKey /LANG=1036 "LegalCopyright" "Panneau PC"
!define MUI_ICON "panneau.ico"
!define MUI_UNICON "panneau.ico"
!define MUI_WELCOMEFINISHPAGE_BITMAP "cote.bmp"
!define MUI_UNWELCOMEFINISHPAGE_BITMAP "cote.bmp"
!define DESINST "Software\Microsoft\Windows\CurrentVersion\Uninstall\Panneau PC"
!define MUI_WELCOMEPAGE_TITLE "Installer Panneau PC"
!define MUI_WELCOMEPAGE_TEXT "Ton téléphone devient un panneau de contrôle pour ce PC : son, musique, applis, température.$\r$\n$\r$\nÀ la fin, Windows demandera une fois ton accord pour que ton téléphone puisse joindre le PC sur ton réseau.$\r$\n$\r$\nClique sur Installer."
!define MUI_FINISHPAGE_TITLE "C'est installé"
!define MUI_FINISHPAGE_TEXT "Il reste à relier ton téléphone : la fenêtre du panneau montre comment faire."
!define MUI_FINISHPAGE_RUN "$INSTDIR\Panneau PC.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Ouvrir Panneau PC"
!define MUI_CUSTOMFUNCTION_GUIINIT debut
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "French"
Function debut
FunctionEnd

Section
  SetShellVarContext current
  IfFileExists "$INSTDIR\Panneau PC.exe" 0 +2
    ExecWait '"$INSTDIR\Panneau PC.exe" --quitter'
  RMDir /r "$INSTDIR\python"
  RMDir /r "$INSTDIR\app"
  SetOutPath "$INSTDIR"
  File /r "${DOSSIER}\*.*"
  WriteUninstaller "$INSTDIR\Désinstaller.exe"
  CreateShortcut "$SMPROGRAMS\Panneau PC.lnk" "$INSTDIR\Panneau PC.exe"
  CreateShortcut "$DESKTOP\Panneau PC.lnk" "$INSTDIR\Panneau PC.exe"
  WriteRegStr HKCU "${DESINST}" "DisplayName" "Panneau PC"
  WriteRegStr HKCU "${DESINST}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${DESINST}" "Publisher" "Panneau PC"
  WriteRegStr HKCU "${DESINST}" "DisplayIcon" "$INSTDIR\Panneau PC.exe"
  WriteRegStr HKCU "${DESINST}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${DESINST}" "UninstallString" '"$INSTDIR\Désinstaller.exe"'
  WriteRegDWORD HKCU "${DESINST}" "NoModify" 1
  WriteRegDWORD HKCU "${DESINST}" "NoRepair" 1
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  WriteRegDWORD HKCU "${DESINST}" "EstimatedSize" $0
  ; pare-feu : seulement ce programme, seulement les appareils du reseau local. Sans accord, Windows posera la question au demarrage.
  IfSilent fin
  ReadRegStr $0 HKCU "Software\Panneau PC" "PareFeu"
  StrCmp $0 "$INSTDIR" fin
  DetailPrint "Autorisation du réseau local…"
  ClearErrors
  ExecShellWait "runas" "$SYSDIR\netsh.exe" 'advfirewall firewall add rule name="Panneau PC" dir=in action=allow program="$INSTDIR\Panneau PC.exe" protocol=TCP remoteip=localsubnet profile=any' SW_HIDE
  IfErrors fin
  WriteRegStr HKCU "Software\Panneau PC" "PareFeu" "$INSTDIR"
  fin:
SectionEnd

Section Uninstall
  SetShellVarContext current
  ExecWait '"$INSTDIR\Panneau PC.exe" --quitter'
  DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "Panneau PC"
  DeleteRegKey HKCU "${DESINST}"
  Delete "$SMPROGRAMS\Panneau PC.lnk"
  Delete "$DESKTOP\Panneau PC.lnk"
  RMDir /r "$INSTDIR\python"
  RMDir /r "$INSTDIR\app"
  Delete "$INSTDIR\Panneau PC.exe"
  Delete "$INSTDIR\WebView2Loader.dll"
  Delete "$INSTDIR\LICENCES.txt"
  Delete "$INSTDIR\Désinstaller.exe"
  RMDir "$INSTDIR"
  ReadRegStr $0 HKCU "Software\Panneau PC" "PareFeu"
  StrCmp $0 "" +2
    ExecShellWait "runas" "$SYSDIR\netsh.exe" 'advfirewall firewall delete rule name="Panneau PC"' SW_HIDE
  DeleteRegKey HKCU "Software\Panneau PC"
  MessageBox MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2 "Effacer aussi tes réglages (code, applis choisies) ?" /SD IDNO IDNO garder
    RMDir /r "$LOCALAPPDATA\Panneau PC"
  garder:
SectionEnd
