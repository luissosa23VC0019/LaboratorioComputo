#define MyAppName "Laboratorio Computo"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Laboratorio Computo"
#define SourceRoot ".."
#define PythonVersion "3.10.0"
#define PythonRegistryVersion "3.10"
#define PythonDirName "Python310"
#define PythonInstaller "python-3.10.0-amd64.exe"
#define AppIcon "iconoLABOF.ico"
#define InitDatabase "yes"
#define AbortIfDatabaseInitFails "no"

[Setup]
AppId={{7D833D9D-52FE-493D-A60F-EE27E2829874}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={commonappdata}\LaboratorioComputo
DisableDirPage=yes
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
UsePreviousAppDir=no
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=.
OutputBaseFilename=LaboratorioComputo_Setup
SetupIconFile={#SourceRoot}\{#AppIcon}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupLogging=yes
UninstallDisplayIcon={app}\{#AppIcon}
CloseApplications=no

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Dirs]
Name: "{app}"; Attribs: hidden system; Permissions: users-modify
Name: "{app}\app"; Permissions: users-modify
Name: "{app}\app\respaldos_sistema"; Permissions: users-modify
Name: "{app}\logs"; Permissions: users-modify
Name: "{app}\wheelhouse"; Permissions: users-modify

[Files]
; Runtime privado de Python. Debe existir antes de compilar:
; instalador\redist\python-3.10.0-amd64.exe
Source: "{#SourceRoot}\instalador\redist\{#PythonInstaller}"; DestDir: "{tmp}"; Flags: deleteafterinstall

; Aplicacion
Source: "{#SourceRoot}\app.py"; DestDir: "{app}\app"; Flags: ignoreversion
Source: "{#SourceRoot}\config.py"; DestDir: "{app}\app"; Flags: ignoreversion
Source: "{#SourceRoot}\servidor.py"; DestDir: "{app}\app"; Flags: ignoreversion
Source: "{#SourceRoot}\abrir_login.vbs"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#SourceRoot}\{#AppIcon}"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#SourceRoot}\requirements.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#SourceRoot}\.env"; DestDir: "{app}\app"; DestName: ".env"; Flags: ignoreversion

Source: "{#SourceRoot}\controllers\*"; DestDir: "{app}\app\controllers"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "__pycache__\*"
Source: "{#SourceRoot}\models\*"; DestDir: "{app}\app\models"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "__pycache__\*"
Source: "{#SourceRoot}\utils\*"; DestDir: "{app}\app\utils"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "__pycache__\*"
Source: "{#SourceRoot}\templates\*"; DestDir: "{app}\app\templates"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#SourceRoot}\static\*"; DestDir: "{app}\app\static"; Flags: ignoreversion recursesubdirs createallsubdirs skipifsourcedoesntexist
Source: "{#SourceRoot}\sql\*"; DestDir: "{app}\app\sql"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#SourceRoot}\scripts\*"; DestDir: "{app}\app\scripts"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "__pycache__\*"
Source: "{#SourceRoot}\respaldos_sistema\programacion.json"; DestDir: "{app}\app\respaldos_sistema"; Flags: ignoreversion onlyifdoesntexist skipifsourcedoesntexist

; Dependencias Python offline. Generarlas con instalador\preparar_dependencias.ps1
Source: "{#SourceRoot}\instalador\wheelhouse\*"; DestDir: "{app}\wheelhouse"; Flags: ignoreversion recursesubdirs createallsubdirs skipifsourcedoesntexist

[Icons]
Name: "{commondesktop}\Laboratorio Computo - Login"; Filename: "{sys}\wscript.exe"; Parameters: """{app}\abrir_login.vbs"""; WorkingDir: "{app}\app"; IconFilename: "{app}\{#AppIcon}"; Comment: "Abrir Laboratorio Computo"

[Run]
Filename: "{sys}\wscript.exe"; Parameters: """{app}\abrir_login.vbs"""; Description: "Abrir Laboratorio Computo"; Flags: postinstall nowait skipifsilent unchecked; Check: IsAppReady

[UninstallRun]
Filename: "{sys}\wscript.exe"; Parameters: """{app}\abrir_login.vbs"" /stop"; Flags: runhidden waituntilterminated; RunOnceId: "StopLaboratorioComputoServer"

[Code]
function HasWheelhouse(): Boolean;
var
  FindRec: TFindRec;
begin
  Result := False;
  if FindFirst(ExpandConstant('{app}\wheelhouse\*.whl'), FindRec) then
  begin
    Result := True;
    FindClose(FindRec);
  end;
end;

function AppPythonExe(): string;
begin
  if FileExists(ExpandConstant('{app}\Python\python.exe')) then
    Result := ExpandConstant('{app}\Python\python.exe')
  else
    Result := ExpandConstant('{app}\Python\Scripts\python.exe');
end;

function AppPythonwExe(): string;
begin
  if FileExists(ExpandConstant('{app}\Python\pythonw.exe')) then
    Result := ExpandConstant('{app}\Python\pythonw.exe')
  else
    Result := ExpandConstant('{app}\Python\Scripts\pythonw.exe');
end;

function IsAppReady(): Boolean;
begin
  Result :=
    FileExists(AppPythonwExe()) and
    FileExists(ExpandConstant('{app}\app\servidor.py'));
end;

function RunProcess(FileName, Params, WorkDir, StatusMsg: string; Hidden: Boolean): Boolean;
var
  ResultCode: Integer;
  ShowCmd: Integer;
begin
  WizardForm.StatusLabel.Caption := StatusMsg;

  if Hidden then
    ShowCmd := SW_HIDE
  else
    ShowCmd := SW_SHOW;

  Result := Exec(FileName, Params, WorkDir, ShowCmd, ewWaitUntilTerminated, ResultCode);

  if Result and (ResultCode <> 0) then
  begin
    Result := False;
  end;
end;

procedure RunRequired(FileName, Params, WorkDir, StatusMsg, ErrorMsg: string; Hidden: Boolean);
begin
  if not RunProcess(FileName, Params, WorkDir, StatusMsg, Hidden) then
  begin
    MsgBox(ErrorMsg, mbError, MB_OK);
    Abort;
  end;
end;

function IsEnabled(Value: string): Boolean;
begin
  Result := CompareText(Value, 'yes') = 0;
end;

function FindPythonInRegistry(RootKey: Integer; SubKey: string; var PythonExe: string): Boolean;
var
  InstallPath: string;
begin
  Result := False;

  if RegQueryStringValue(RootKey, SubKey, 'ExecutablePath', PythonExe) and FileExists(PythonExe) then
  begin
    Result := True;
    exit;
  end;

  if RegQueryStringValue(RootKey, SubKey, '', InstallPath) then
  begin
    PythonExe := AddBackslash(InstallPath) + 'python.exe';
    if FileExists(PythonExe) then
    begin
      Result := True;
      exit;
    end;
  end;
end;

function FindInstalledPython(var PythonExe: string): Boolean;
var
  SubKey: string;
begin
  SubKey := 'Software\Python\PythonCore\{#PythonRegistryVersion}\InstallPath';

  Result := FindPythonInRegistry(HKCU, SubKey, PythonExe);
  if Result then
    exit;

  Result := FindPythonInRegistry(HKLM, SubKey, PythonExe);
  if Result then
    exit;

  PythonExe := ExpandConstant('{localappdata}\Programs\Python\{#PythonDirName}\python.exe');
  Result := FileExists(PythonExe);
end;

procedure InstallPythonIfNeeded();
var
  PythonExe: string;
  PythonInstallerPath: string;
  PythonParams: string;
begin
  PythonExe := AppPythonExe();
  if FileExists(PythonExe) then
    exit;

  if FindInstalledPython(PythonExe) then
    exit;

  PythonInstallerPath := ExpandConstant('{tmp}\{#PythonInstaller}');
  if not FileExists(PythonInstallerPath) then
  begin
    MsgBox('No se encontro el instalador de Python: ' + PythonInstallerPath, mbError, MB_OK);
    Abort;
  end;

  PythonParams :=
    '/quiet InstallAllUsers=1 InstallLauncherAllUsers=0 TargetDir="' + ExpandConstant('{app}\Python') + '" ' +
    'Include_launcher=0 Include_test=0 Include_pip=1 PrependPath=0 Shortcuts=0 AssociateFiles=0';

  RunRequired(
    PythonInstallerPath,
    PythonParams,
    '',
    'Instalando Python {#PythonVersion}...',
    'No se pudo instalar Python {#PythonVersion}. Revisa el log del instalador.',
    True
  );
end;

procedure EnsureAppPythonEnvironment();
var
  BasePythonExe: string;
  PythonExe: string;
begin
  PythonExe := AppPythonExe();
  if FileExists(PythonExe) then
    exit;

  InstallPythonIfNeeded();

  PythonExe := AppPythonExe();
  if FileExists(PythonExe) then
    exit;

  if not FindInstalledPython(BasePythonExe) then
  begin
    MsgBox(
      'No se encontro Python {#PythonRegistryVersion} para crear el entorno de la aplicacion.' + #13#10 +
      'Reinstala Laboratorio Computo o revisa el log del instalador.',
      mbError,
      MB_OK
    );
    Abort;
  end;

  RunRequired(
    BasePythonExe,
    '-m venv "' + ExpandConstant('{app}\Python') + '"',
    ExpandConstant('{app}'),
    'Creando entorno Python de la aplicacion...',
    'No se pudo crear el entorno Python de la aplicacion.',
    True
  );

  PythonExe := AppPythonExe();
  if not FileExists(PythonExe) then
  begin
    MsgBox('No se encontro Python despues de crear el entorno: ' + PythonExe, mbError, MB_OK);
    Abort;
  end;
end;

procedure InstallPythonPackages();
var
  PythonExe: string;
  PipParams: string;
begin
  PythonExe := AppPythonExe();

  if not FileExists(PythonExe) then
  begin
    MsgBox('No se encontro Python despues de instalarlo: ' + PythonExe, mbError, MB_OK);
    Abort;
  end;

  if not HasWheelhouse() then
  begin
    MsgBox(
      'No se encontraron archivos .whl en ' + ExpandConstant('{app}\wheelhouse') + '.' + #13#10 +
      'Antes de compilar ejecuta instalador\preparar_dependencias.ps1 para generar el wheelhouse offline.',
      mbError,
      MB_OK
    );
    Abort;
  end;

  RunRequired(
    PythonExe,
    '-m ensurepip --upgrade',
    ExpandConstant('{app}'),
    'Preparando pip...',
    'No se pudo preparar pip en el Python privado.',
    True
  );

  PipParams :=
    '-m pip install --no-index --find-links "' + ExpandConstant('{app}\wheelhouse') + '" ' +
    '-r "' + ExpandConstant('{app}\requirements.txt') + '"';

  RunRequired(
    PythonExe,
    PipParams,
    ExpandConstant('{app}'),
    'Instalando librerias Python...',
    'No se pudieron instalar las librerias Python. Revisa que wheelhouse contenga todas las dependencias.',
    True
  );
end;

procedure ConfigureXamppEnvironment();
var
  PythonExe: string;
  ConfigureScript: string;
begin
  PythonExe := AppPythonExe();
  ConfigureScript := ExpandConstant('{app}\app\scripts\configure_xampp.py');

  if not FileExists(PythonExe) then
    exit;

  if not FileExists(ConfigureScript) then
    exit;

  RunProcess(
    PythonExe,
    '"' + ConfigureScript + '"',
    ExpandConstant('{app}\app'),
    'Detectando configuracion de XAMPP...',
    True
  );
end;

procedure InitializeDatabase();
var
  PythonExe: string;
  InitScript: string;
  Ok: Boolean;
begin
  if not IsEnabled('{#InitDatabase}') then
    exit;

  PythonExe := AppPythonExe();
  InitScript := ExpandConstant('{app}\app\scripts\init_database.py');

  Ok := RunProcess(
    PythonExe,
    '"' + InitScript + '"',
    ExpandConstant('{app}\app'),
    'Inicializando base de datos MySQL...',
    True
  );

  if not Ok then
  begin
    if WizardSilent() then
      Log('No se pudo inicializar MySQL. Detalle tecnico: ' + ExpandConstant('{app}\logs\init_database.log'))
    else
      MsgBox(
        'El programa se instalo, pero no se pudo inicializar MySQL.' + #13#10 +
        'Verifica que MySQL este instalado, encendido y escuchando en el host/puerto configurado en .env.' + #13#10 +
        'Detalle tecnico: ' + ExpandConstant('{app}\logs\init_database.log'),
        mbError,
        MB_OK
      );

    if IsEnabled('{#AbortIfDatabaseInitFails}') then
      Abort;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    EnsureAppPythonEnvironment();
    ConfigureXamppEnvironment();
    InstallPythonPackages();
    InitializeDatabase();
  end;
end;
