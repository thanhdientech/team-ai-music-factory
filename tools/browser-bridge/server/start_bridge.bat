@echo off
chcp 65001 >nul
title Antigravity Chrome Bridge Server (:8765 / :8766)
echo ============================================================
echo   ANTIGRAVITY BROWSER BRIDGE — SUNO AUTOMATION SERVER
echo   WebSocket: ws://127.0.0.1:8765  ^|  HTTP: http://127.0.0.1:8766
echo ============================================================
echo [*] Dang khoi dong server... (Giu cua so nay mo khi chay Suno)
python "%~dp0server.py"
pause
