#define AppName      "Agente de Monitoreo de Jornadas Remotas"
#define AppVersion   "2.0"
#define AppPublisher "Tu Empresa"
#define AppExeName   "AgenteMonitoreo.exe"

[Setup]
AppId={{12345678-1234-1234-1234-123456789ABC}}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
OutputDir=Output
OutputBaseFilename=InstalarAgenteMonitoreo
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64
UninstallDisplayIcon={app}\{#AppExeName}
UninstallDisplayName={#AppName}
MinVersion=10.0

; Ocultar páginas innecesarias
DisableProgramGroupPage=yes
DisableWelcomePage=no
DisableDirPage=no
DisableFinishedPage=no

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Files]
Source: "dist\{#AppExeName}"; DestDir: "{app}"; Flags: ignoreversion

[Tasks]
Name: "autostart"; Description: "Iniciar el agente automaticamente con Windows"; GroupDescription: "Tareas adicionales:"

[Icons]
Name: "{commonstartup}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: autostart


[Run]
; 1. Detener proceso anterior si está en ejecución
Filename: "taskkill"; Parameters: "/F /IM {#AppExeName}"; Flags: runhidden skipifdoesntexist; StatusMsg: "Deteniendo agente actual (si existe)..."

; 2. Iniciar agente nativo directamente
Filename: "{app}\{#AppExeName}"; Flags: runhidden nowait; StatusMsg: "Iniciando servicio de monitoreo en modo usuario..."

[UninstallRun]
; Detener el proceso durante la desinstalación
Filename: "taskkill"; Parameters: "/F /IM {#AppExeName}"; Flags: runhidden skipifdoesntexist

[Code]
function InitializeSetup(): Boolean;
begin
  Result := True;
end;
