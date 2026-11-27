#define AppName "Warhammer Empire 3D"
#define AppVersion "0.2.0"
#define AppPublisher "Nicolas Pequeux"
#define GameSource "..\unity\WarhammerEmpire3D\Builds\WarhammerEmpire3D"

[Setup]
AppId={{6F0C1B2A-9A44-4E7B-B6D2-3A8F0C1E9D11}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={localappdata}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir=..\Installer
OutputBaseFilename=WarhammerEmpire3D-Setup-v{#AppVersion}
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\WarhammerEmpire3D.exe
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"

[Files]
Source: "{#GameSource}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\WarhammerEmpire3D.exe"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\WarhammerEmpire3D.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\WarhammerEmpire3D.exe"; Description: "Launch {#AppName}"; Flags: nowait postinstall skipifsilent
