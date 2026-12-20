@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
set "GAME_DIR=%~1"
set "PAUSE_AT_END=0"

if not defined GAME_DIR (
    set "GAME_DIR=%SCRIPT_DIR%..\game"
    set "PAUSE_AT_END=1"
)

where py >nul 2>nul
if not errorlevel 1 (
    py -3 "%SCRIPT_DIR%prepare_videos.py" "%GAME_DIR%" --width 192 --height 108 --fps 12 --quality 14 --force
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Error: Python 3 was not found.
        echo Install Python 3, then run this tool again.
        set "RESULT=1"
        goto :finished
    )
    python "%SCRIPT_DIR%prepare_videos.py" "%GAME_DIR%" --width 192 --height 108 --fps 12 --quality 14 --force
)

set "RESULT=%ERRORLEVEL%"

:finished
if "%PAUSE_AT_END%"=="1" pause
exit /b %RESULT%
