[Setup]
AppId={{A4D9C2E8-8B11-4D9A-93D1-TOCHKACLICKER}
AppName=Точечный кликер
AppVersion=1.0.0
AppPublisher=Tochka Clicker
DefaultDirName={autopf}\TochkaClicker
DefaultGroupName=Точечный кликер
OutputDir=Output
OutputBaseFilename=TochkaClicker-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\TochkaClicker.exe

[Files]
Source: "dist\TochkaClicker.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Точечный кликер"; Filename: "{app}\TochkaClicker.exe"
Name: "{autodesktop}\Точечный кликер"; Filename: "{app}\TochkaClicker.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Создать ярлык на рабочем столе"; GroupDescription: "Дополнительные задачи:"; Flags: checkedonce

[Run]
Filename: "{app}\TochkaClicker.exe"; Description: "Запустить Точечный кликер"; Flags: postinstall nowait skipifsilent
