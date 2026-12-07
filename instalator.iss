; Inno Setup 6 — instalator Windows. Buduje build_exe.bat po PyInstallerze.
; Instaluje bez uprawnień administratora do %LocalAppData%\Programs\Pakowanie (PrivilegesRequired=lowest).
#define AppVer "2.0"

[Setup]
AppId={{7E1D5C2A-4B3F-4E2B-9C1A-PAKOWANIE0001}
AppName=Pakowanie
AppVersion={#AppVer}
AppPublisher=Altercraft
DefaultDirName={autopf}\Pakowanie
DefaultGroupName=Pakowanie
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=dist
OutputBaseFilename=Pakowanie-setup-{#AppVer}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\Pakowanie.exe
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "polish"; MessagesFile: "compiler:Languages\Polish.isl"

[Tasks]
Name: "desktopicon"; Description: "Skrót na pulpicie"; GroupDescription: "Dodatkowo:"

[Files]
Source: "dist\Pakowanie.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\sprzet.json"; DestDir: "{app}"; Flags: onlyifdoesntexist uninsneveruninstall

[Icons]
Name: "{group}\Pakowanie"; Filename: "{app}\Pakowanie.exe"
Name: "{autodesktop}\Pakowanie"; Filename: "{app}\Pakowanie.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Pakowanie.exe"; Description: "Uruchom Pakowanie"; Flags: nowait postinstall skipifsilent

; sprzet.json: kopiowany tylko, gdy go jeszcze nie ma (nie nadpisuje edytowanej bazy) i nie jest kasowany przy odinstalowaniu.
; Program instaluje się do %LocalAppData%\Programs\Pakowanie, więc baza obok exe jest zapisywalna bez admina.
