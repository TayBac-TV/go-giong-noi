; Bộ cài Windows: cài cho người dùng hiện tại, không cần quyền quản trị.
[Setup]
AppId={{7B1C3E52-9A4D-4E0B-9C55-2F6A1D8E4B11}
AppName=Gõ Giọng Nói TBTV
AppVersion=1.0.2
SetupIconFile=bieu-tuong.ico
AppPublisher=Tây Bắc TV
DefaultDirName={localappdata}\Programs\GoGiongNoi
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=dist
OutputBaseFilename=GoGiongNoi-Windows-Setup
Compression=lzma2
SolidCompression=yes
CloseApplications=yes

[Tasks]
Name: "tudong"; Description: "Tự mở khi bật máy"
Name: "bieutuong"; Description: "Tạo biểu tượng ngoài màn hình"

[Files]
Source: "dist\GoGiongNoi\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Gõ Giọng Nói TBTV"; Filename: "{app}\GoGiongNoi.exe"
Name: "{autodesktop}\Gõ Giọng Nói TBTV"; Filename: "{app}\GoGiongNoi.exe"; Tasks: bieutuong
Name: "{userstartup}\Gõ Giọng Nói TBTV"; Filename: "{app}\GoGiongNoi.exe"; Tasks: tudong

[Run]
Filename: "{app}\GoGiongNoi.exe"; Description: "Mở phần mềm ngay"; Flags: nowait postinstall skipifsilent
