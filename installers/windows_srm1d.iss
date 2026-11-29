; Installer for openMotor with the srm_1d transient solver.
; Build dist/openMotor-srm1d first (pyinstaller/build_srm1d_windows.ps1).
;
; It installs beside vanilla openMotor, never over it: its own AppId, folder,
; exe name and .ric handler. Its data folder (preferences, propellants) is
; separate too; see uilib/appPaths.py.

#define AppVersion "0.7.0"

[Setup]
; Never reuse vanilla's AppId (which defaults to its AppName, "openMotor").
AppId={{4554B793-DFF3-4CDB-900F-DC971F9F8097}
AppName=openMotor (srm_1d)
AppVersion={#AppVersion}
AppPublisher=eJar0k
AppPublisherURL=https://github.com/eJar0k/openMotor
WizardStyle=modern
DefaultDirName={autopf}\openMotor-srm1d
DefaultGroupName=openMotor (srm_1d)
UninstallDisplayIcon={app}\openMotor-srm1d.exe
OutputBaseFilename=openMotor-srm1d-{#AppVersion}-setup
LicenseFile=../LICENSE
Compression=lzma2
SolidCompression=yes
ChangesAssociations=yes

[Files]
Source: "../dist/openMotor-srm1d/*"; DestDir: "{app}"; Flags: recursesubdirs

[Icons]
Name: "{group}\openMotor (srm_1d)"; Filename: "{app}\openMotor-srm1d.exe"

[Registry]
; Add this app to the .ric "Open with" list under its own ProgID. Vanilla's
; "openMotor.ric" handler and the user's default choice stay as they are.
Root: HKA; Subkey: "Software\Classes\.ric\OpenWithProgids"; ValueType: string; ValueName: "openMotor-srm1d.ric"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\openMotor-srm1d.ric"; ValueType: string; ValueName: ""; ValueData: "openMotor Motor File (srm_1d)"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\openMotor-srm1d.ric\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\resources\oMFile256.ico"
Root: HKA; Subkey: "Software\Classes\openMotor-srm1d.ric\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\openMotor-srm1d.exe"" ""%1"""
Root: HKA; Subkey: "Software\Classes\Applications\openMotor-srm1d.exe\SupportedTypes"; ValueType: string; ValueName: ".ric"; ValueData: ""
