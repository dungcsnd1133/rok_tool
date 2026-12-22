@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === RokBot: tu dong choi Rise of Kingdoms ===
echo Ctrl+C hoac tao file STOP de dung.
python rokbot.py run %*
pause
