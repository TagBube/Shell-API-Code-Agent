; Installer für den Shell API Code Agent Launcher (pro Benutzer, ohne Administratorrechte).
#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif
#ifndef SourceDir
  #define SourceDir "..\build\dist\saca-launcher"
#endif
#ifndef RepoDir
  #define RepoDir "..\.."
#endif

[Setup]
AppId={{6F1B6C3A-5E0B-4C84-9A57-2E4B2B7C9D11}
AppName=Shell API Code Agent
AppVersion={#AppVersion}
AppPublisher=TagBube
AppPublisherURL=https://github.com/TagBube/Shell-API-Code-Agent
DefaultDirName={localappdata}\Programs\Shell API Code Agent
DefaultGroupName=Shell API Code Agent
PrivilegesRequired=lowest
OutputDir={#RepoDir}\dist
OutputBaseFilename=saca-setup-{#AppVersion}
SetupIconFile={#RepoDir}\assets\icon.ico
UninstallDisplayIcon={app}\saca-launcher.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
LicenseFile={#RepoDir}\LICENSE

[Languages]
Name: "german"; MessagesFile: "compiler:Languages\German.isl"

[Tasks]
Name: "desktopicon"; Description: "Verknüpfung auf dem Desktop anlegen"; GroupDescription: "Zusätzliche Verknüpfungen:"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "{#RepoDir}\launcher\THIRD_PARTY.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Shell API Code Agent"; Filename: "{app}\saca-launcher.exe"
Name: "{autodesktop}\Shell API Code Agent"; Filename: "{app}\saca-launcher.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\saca-launcher.exe"; Description: "Shell API Code Agent starten"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"
