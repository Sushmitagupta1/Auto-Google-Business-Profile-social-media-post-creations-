@echo off
chcp 65001 >nul
title GBP Auto Poster
echo Starting GBP Auto Poster...
echo Open http://localhost:8000 in your browser
echo.
start http://localhost:8000
python run.py
pause
