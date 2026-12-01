@echo off
chcp 65001 >nul
title Cai dat Team Antigravity: team-ai-music-factory
echo ====================================================================
echo   CAI DAT TEAM ANTIGRAVITY 4 SUBAGENTS: team-ai-music-factory
echo ====================================================================
set "SRC=%~dp0"
set "DST=%USERPROFILE%\.gemini\config\plugins\team-ai-music-factory"
echo [*] Nguon : %SRC%
echo [*] Dich  : %DST%
if not exist "%USERPROFILE%\.gemini\config\plugins" mkdir "%USERPROFILE%\.gemini\config\plugins"
robocopy "%SRC%." "%DST%" /E /XD "__pycache__" ".git" "output" /NFL /NDL /NJH /NJS >nul
echo.
echo [+] DA CAI DAT XONG TEAM ANTIGRAVITY 4 SUBAGENTS!
echo     - music-lyric-songwriter  (Truong nhom sang tac loi & chien luoc)
echo     - music-suno-operator     (Ky su tu dong hoa Suno & 5 lop ban quyen)
echo     - music-video-producer    (Ky su dung video 1080p GPU & Thumbnail)
echo     - music-qa-legal-auditor  (Kiem toan vien QA & Phap ly doc lap)
echo.
echo [*] Hay khoi dong lai Antigravity de nap Team moi.
pause
