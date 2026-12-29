; Use only the runtime already installed on the destination PC.
!include "x64.nsh"
!macro NSIS_HOOK_PREINSTALL
  ${DisableX64FSRedirection}
  IfFileExists "$SYSDIR\msvcp140.dll" +3
  MessageBox MB_OK|MB_ICONSTOP "Install the Microsoft Visual C++ v14 x64 Redistributable first." /SD IDOK
  Abort
  ${EnableX64FSRedirection}
!macroend
!macro NSIS_HOOK_POSTINSTALL
  ${DisableX64FSRedirection}
  System::Call 'kernel32::CopyFileW(w "$SYSDIR\msvcp140.dll", w "$INSTDIR\engine\forge\_internal\pikepdf.libs\msvcp140-59d325227321d52b9a523ea401ce6787.dll", i 0) i.r0'
  StrCmp $0 0 0 +2
  Abort
  System::Call 'kernel32::CopyFileW(w "$SYSDIR\msvcp140.dll", w "$INSTDIR\engine\forge\_internal\tesserocr.libs\msvcp140-7c26614e1d733892c2deac7e245ce115.dll", i 0) i.r0'
  StrCmp $0 0 0 +2
  Abort
  ${EnableX64FSRedirection}
!macroend
!macro NSIS_HOOK_PREUNINSTALL
  Delete "$INSTDIR\engine\forge\_internal\pikepdf.libs\msvcp140-59d325227321d52b9a523ea401ce6787.dll"
  Delete "$INSTDIR\engine\forge\_internal\tesserocr.libs\msvcp140-7c26614e1d733892c2deac7e245ce115.dll"
!macroend
