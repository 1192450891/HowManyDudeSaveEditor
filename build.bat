@echo off
REM ============================================================
REM  How Many Dudes 存档修改器 - 打包脚本（单文件 exe）
REM  产物：dist\HowManyDudesSaveEditor.exe
REM  前置：已安装 pyinstaller（见 requirements.txt）
REM ============================================================
cd /d "%~dp0"

echo 正在打包（可能需要几分钟，请耐心等待）...
python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name "HowManyDudesSaveEditor" ^
  --icon "res/Icon.ico" ^
  --add-data "res;res" ^
  main.py

if errorlevel 1 (
  echo.
  echo [错误] 打包失败，请检查上方日志。
  pause
  exit /b 1
)

echo.
echo 打包完成：dist\HowManyDudesSaveEditor.exe
pause
