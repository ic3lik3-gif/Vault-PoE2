[Setup]
SetupIconFile=Vault.ico
AppId=VaultPoE2
AppName=Vault for PoE 2
AppVersion=1.6.2
DefaultDirName={localappdata}\Programs\VaultPoE2
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
DisableProgramGroupPage=yes
DisableDirPage=yes
WizardStyle=modern
OutputDir=artifacts
OutputBaseFilename=Vault-Setup-1.6.2-x64
Compression=lzma2/fast
SolidCompression=yes
UninstallDisplayIcon={app}\Vault.exe
[Files]
Source: "dist\Vault\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "PoE-Wealth-LICENSE.txt"; DestDir: "{app}"
[Icons]
Name: "{autoprograms}\Vault for PoE 2"; Filename: "{app}\Vault.exe"
Name: "{autodesktop}\Vault for PoE 2"; Filename: "{app}\Vault.exe"
[Run]
Filename: "{app}\Vault.exe"; Description: "Launch Vault"; Flags: postinstall nowait skipifsilent

Filename: "{app}\Vault.exe"; Flags: nowait; Check: IsUpdate
[Code]
function IsUpdate: Boolean;
begin
  Result := ExpandConstant('{param:VAULTUPDATE|0}') = '1';
end;
