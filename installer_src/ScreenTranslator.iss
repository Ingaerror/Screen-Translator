; Инсталлятор Screen Translator.
; Собирает: exe-приложение (PyInstaller, папка dist\ScreenTranslator),
; портативный движок Tesseract OCR (installer_src\tesseract_engine) и
; языковые пакеты (installer_src\tessdata\*.traineddata) — пользователь
; выбирает набор языков прямо в мастере установки.

#define MyAppName "Screen Translator"
#define MyAppVersion "1.0"
#define MyAppExeName "ScreenTranslator.exe"
#define DistDir "..\dist\ScreenTranslator"

[Setup]
AppId={{A6F1B6D2-6C3D-4B7E-9B0C-2F6C9E3D7A11}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=inga_error
AppCopyright=Copyright (C) inga_error
VersionInfoVersion=1.0.0.0
VersionInfoCompany=inga_error
DefaultDirName={userpf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\installer_output
OutputBaseFilename=ScreenTranslator_Setup
Compression=lzma2
SolidCompression=yes
SetupIconFile=app_icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "desktopicon"; Description: "Создать значок на рабочем столе"; GroupDescription: "Дополнительно:"
Name: "startupicon"; Description: "Запускать автоматически при входе в Windows"; GroupDescription: "Дополнительно:"; Flags: unchecked

[Types]
Name: "basic"; Description: "Базовый набор языков (10 самых популярных)"
Name: "full"; Description: "Все поддерживаемые языки (25)"
Name: "custom"; Description: "Выбрать вручную"; Flags: iscustom

[Components]
Name: "core"; Description: "Приложение и движок распознавания текста (обязательно)"; Types: basic full custom; Flags: fixed

Name: "lang_eng"; Description: "Английский"; Types: basic full
Name: "lang_rus"; Description: "Русский"; Types: basic full
Name: "lang_spa"; Description: "Испанский"; Types: basic full
Name: "lang_fra"; Description: "Французский"; Types: basic full
Name: "lang_deu"; Description: "Немецкий"; Types: basic full
Name: "lang_ita"; Description: "Итальянский"; Types: basic full
Name: "lang_por"; Description: "Португальский"; Types: basic full
Name: "lang_jpn"; Description: "Японский"; Types: basic full
Name: "lang_kor"; Description: "Корейский"; Types: basic full
Name: "lang_chisim"; Description: "Китайский (упрощённый)"; Types: basic full

Name: "lang_chitra"; Description: "Китайский (традиционный)"; Types: full
Name: "lang_nld"; Description: "Голландский"; Types: full
Name: "lang_pol"; Description: "Польский"; Types: full
Name: "lang_tur"; Description: "Турецкий"; Types: full
Name: "lang_ara"; Description: "Арабский"; Types: full
Name: "lang_tha"; Description: "Тайский"; Types: full
Name: "lang_vie"; Description: "Вьетнамский"; Types: full
Name: "lang_ind"; Description: "Индонезийский"; Types: full
Name: "lang_ukr"; Description: "Украинский"; Types: full
Name: "lang_ces"; Description: "Чешский"; Types: full
Name: "lang_swe"; Description: "Шведский"; Types: full
Name: "lang_fin"; Description: "Финский"; Types: full
Name: "lang_ell"; Description: "Греческий"; Types: full
Name: "lang_heb"; Description: "Иврит"; Types: full
Name: "lang_hin"; Description: "Хинди"; Types: full

[Files]
; Само приложение (PyInstaller onedir-сборка)
Source: "{#DistDir}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion; Components: core
Source: "app_icon.ico"; DestDir: "{app}"; Components: core
Source: "..\bronx.jpg"; DestDir: "{app}"; Components: core

; Портативный движок Tesseract (exe + все нужные dll)
Source: "tesseract_engine\*"; DestDir: "{app}\tesseract"; Flags: ignoreversion; Components: core

; OSD (определение письменности) нужен всегда, вне зависимости от выбранных языков
Source: "tessdata\osd.traineddata"; DestDir: "{app}\tesseract\tessdata"; Components: core

; Языковые пакеты — устанавливаются только если выбран соответствующий компонент
Source: "tessdata\eng.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_eng
Source: "tessdata\rus.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_rus
Source: "tessdata\spa.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_spa
Source: "tessdata\fra.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_fra
Source: "tessdata\deu.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_deu
Source: "tessdata\ita.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_ita
Source: "tessdata\por.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_por
Source: "tessdata\jpn.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_jpn
Source: "tessdata\kor.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_kor
Source: "tessdata\chi_sim.traineddata"; DestDir: "{app}\tesseract\tessdata"; Components: lang_chisim
Source: "tessdata\chi_tra.traineddata"; DestDir: "{app}\tesseract\tessdata"; Components: lang_chitra
Source: "tessdata\nld.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_nld
Source: "tessdata\pol.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_pol
Source: "tessdata\tur.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_tur
Source: "tessdata\ara.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_ara
Source: "tessdata\tha.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_tha
Source: "tessdata\vie.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_vie
Source: "tessdata\ind.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_ind
Source: "tessdata\ukr.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_ukr
Source: "tessdata\ces.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_ces
Source: "tessdata\swe.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_swe
Source: "tessdata\fin.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_fin
Source: "tessdata\ell.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_ell
Source: "tessdata\heb.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_heb
Source: "tessdata\hin.traineddata";     DestDir: "{app}\tesseract\tessdata"; Components: lang_hin

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\app_icon.ico"
Name: "{group}\Открыть лог"; Filename: "{localappdata}\ScreenTranslator\screen_translator.log"
Name: "{group}\Удалить {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\app_icon.ico"; Tasks: desktopicon
Name: "{userstartup}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: startupicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Запустить {#MyAppName}"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
; Лог-файл создаётся приложением во время работы, а не установщиком, поэтому
; Inno Setup о нём не знает и не удалит автоматически без этой записи.
Type: filesandordirs; Name: "{localappdata}\ScreenTranslator"
; Подчищает пустые вложенные папки (например, внутри _internal), которые
; иногда остаются после того, как Inno Setup удаляет сами файлы, но не
; всегда убирает опустевшее дерево каталогов под ними.
Type: filesandordirs; Name: "{app}"

[Code]
function InitializeUninstall(): Boolean;
var
  ResultCode: Integer;
begin
  Result := True;
  // Приложение работает в фоне (трей) без видимого окна, и пользователь
  // обычно запускает удаление, не закрыв его вручную через Ctrl+Alt+Q.
  // Пока процесс жив, Windows держит exe и dll занятыми, и часть файлов
  // не удаляется — предупреждаем об этом же, но подстраховываемся и здесь.
  Exec('taskkill.exe', '/F /IM {#MyAppExeName}', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
end;
