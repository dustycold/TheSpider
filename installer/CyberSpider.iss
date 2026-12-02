; CyberSpider installer script (Inno Setup 6)
; Build with:
;   ISCC.exe /DMyAppVersion=1.0.0 installer\CyberSpider.iss
; or just run build.ps1 in the repo root, which locates ISCC automatically.
;
; NOTE: keep this file ASCII-only. Without a BOM, Inno Setup decodes scripts
; using the system ANSI code page, which would corrupt non-ASCII literals.

#ifndef MyAppVersion
  #define MyAppVersion "1.0.0"
#endif

#define MyAppName "CyberSpider"
#define MyAppExeName "CyberSpider.exe"

[Setup]
AppId={{8C1B4F2A-5D6E-4A7B-9C3D-0E1F2A3B4C5D}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
; The app creates data\ and output\ next to its executable at runtime, so it is
; installed into a per-user writable location. To install for all users, change
; the line above to {autopf}\{#MyAppName} and set PrivilegesRequired=admin.
PrivilegesRequired=lowest
OutputDir=..\dist\installer
OutputBaseFilename={#MyAppName}-Setup-{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\{#MyAppExeName}

[Files]
Source: "..\dist\CyberSpider\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional tasks:"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
