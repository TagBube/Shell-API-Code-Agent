; Installer for the Shell API Code Agent launcher (per user, no administrator rights). English and German, chosen by the Windows language.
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
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"

[CustomMessages]
english.DesktopIcon=Create a desktop shortcut
english.ExtraIcons=Additional shortcuts:
english.LaunchApp=Start Shell API Code Agent
german.DesktopIcon=Verknüpfung auf dem Desktop anlegen
german.ExtraIcons=Zusätzliche Verknüpfungen:
german.LaunchApp=Shell API Code Agent starten

[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopIcon}"; GroupDescription: "{cm:ExtraIcons}"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "{#RepoDir}\launcher\THIRD_PARTY.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Shell API Code Agent"; Filename: "{app}\saca-launcher.exe"
Name: "{autodesktop}\Shell API Code Agent"; Filename: "{app}\saca-launcher.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\saca-launcher.exe"; Description: "{cm:LaunchApp}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"
