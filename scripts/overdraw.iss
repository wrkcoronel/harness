; Instalador do Overdraw (Inno Setup 6).
; Instala so para o usuario atual em %LOCALAPPDATA%\Programs\Overdraw, sem pedir administrador,
; cria o atalho no Menu Iniciar (aparece na busca do Windows) e registra o desinstalador
; em Configuracoes > Aplicativos.

[Setup]
AppId={{7B1F6C52-4E0A-4C7D-9B3E-0D5A2F8C41E6}
AppName=Overdraw
AppVersion=1.2.0
AppVerName=Overdraw 1.2.0
AppPublisher=wrkcoronel
DefaultDirName={localappdata}\Programs\Overdraw
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
SetupIconFile=..\assets\app\overdraw.ico
UninstallDisplayName=Overdraw
UninstallDisplayIcon={app}\Overdraw.exe
LicenseFile=..\LICENSE
OutputDir=..\installer
OutputBaseFilename=Overdraw-Setup
Compression=lzma2
SolidCompression=yes

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "autostart"; Description: "Iniciar o Overdraw com o Windows (fica na bandeja)"
Name: "desktopicon"; Description: "Criar um atalho na Area de Trabalho"; Flags: unchecked

[Files]
Source: "..\dist\Overdraw.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; direto em Programas (sem subpasta) para aparecer na busca do Iniciar
Name: "{autoprograms}\Overdraw"; Filename: "{app}\Overdraw.exe"
Name: "{autodesktop}\Overdraw"; Filename: "{app}\Overdraw.exe"; Tasks: desktopicon
Name: "{userstartup}\Overdraw"; Filename: "{app}\Overdraw.exe"; Tasks: autostart

[Run]
; sem skipifsilent: na atualizacao silenciosa feita pelo proprio app, ele reabre ja na versao nova
Filename: "{app}\Overdraw.exe"; Description: "Abrir o Overdraw agora"; Flags: nowait postinstall

[Code]
// O Overdraw fica aberto em segundo plano (bandeja). Fecha antes de instalar, atualizar ou remover,
// senao o Windows mantem o .exe bloqueado.
procedure FecharOverdraw;
var
  Codigo: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM Overdraw.exe', '', SW_HIDE, ewWaitUntilTerminated, Codigo);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  FecharOverdraw;
  Result := '';
end;

function InitializeUninstall: Boolean;
begin
  FecharOverdraw;
  Result := True;
end;
