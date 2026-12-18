@echo off
echo Criando Player de Música.exe...
echo.

REM Instala PyInstaller se necessário
python -m pip install pyinstaller --quiet

REM Remove builds anteriores
if exist "build" rmdir /s /q build
if exist "dist" rmdir /s /q dist

REM Cria executável
pyinstaller --onefile --clean --name "PlayerMusica" music_player_copy.py

if exist "dist\PlayerMusica.exe" (
    echo.
    echo ✅ EXECUTÁVEL CRIADO COM SUCESSO!
    echo.
    echo 📁 Local: %CD%\dist\PlayerMusica.exe
    echo.
    echo 📋 Copiando para área de trabalho...
    copy "dist\PlayerMusica.exe" "%USERPROFILE%\Desktop\PlayerMusica.exe"
    echo.
    echo 🎵 Pronto! Agora você tem um atalho na área de trabalho.
) else (
    echo ❌ Erro ao criar executável.
)

echo.
pause