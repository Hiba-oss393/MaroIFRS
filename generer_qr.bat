@echo off
chcp 65001 >nul
cd /d "%~dp0"
set /p URL=Collez l'adresse publique de MaroIFRS (https://...) puis Entree : 
python mobile_qr.py %URL%
pause
