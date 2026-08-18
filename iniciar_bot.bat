@echo off
title Bot Asistente Virtual
cd /d "%~dp0"
echo ====================================
echo   Iniciando Bot Asistente Virtual...
echo ====================================
python BotAsistente.py
if errorlevel 1 (
    echo.
    echo Ocurrio un error al ejecutar el Bot.
    pause
)
