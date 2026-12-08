[Setup]
AppName=Studioly Pro
AppVersion=1.0.0
AppPublisher=Studioly Software
DefaultDirName={autopf}\Studioly
DefaultGroupName=Studioly Pro
OutputDir=dist_installer
OutputBaseFilename=Studioly_Setup_v1.0
SetupIconFile=assets\studioly_icon.ico
Compression=lzma
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Files]
Source: "dist\Studioly\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Studioly Pro"; Filename: "{app}\Studioly.exe"; IconFilename: "{app}\assets\studioly_icon.ico"
Name: "{autodesktop}\Studioly Pro"; Filename: "{app}\Studioly.exe"; IconFilename: "{app}\assets\studioly_icon.ico"

[Run]
Filename: "{app}\Studioly.exe"; Description: "Studioly Pro'yu Başlat"; Flags: nowait postinstall skipifsilent
