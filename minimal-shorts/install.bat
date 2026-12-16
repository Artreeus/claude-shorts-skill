@echo off
REM ============================================================
REM  minimal-shorts - one-click installer (Windows)
REM  Installs the skill into Claude Code's skill folder, checks
REM  the toolchain, creates a starter project, and runs doctor.
REM ============================================================
setlocal EnableDelayedExpansion
title minimal-shorts installer
echo.
echo  ============================================
echo   minimal-shorts - Minimal Short-Form Editor
echo  ============================================
echo.

REM ---- locate this folder ----
set "SRC=%~dp0"
if "%SRC:~-1%"=="\" set "SRC=%SRC:~0,-1%"
echo  Source: %SRC%

REM ---- 1. Python ----
set "PY="
where py >nul 2>nul && set "PY=py"
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo  [X] Python not found. Install Python 3.9+ from https://python.org
    echo      tick "Add python.exe to PATH" during setup, then re-run this file.
    goto :fail
)
for /f "delims=" %%i in ('%PY% -c "import sys;print(f'{sys.version_info.major}.{sys.version_info.minor}')"') do set PYVER=%%i
echo  [OK] Python %PYVER%

REM ---- 2. FFmpeg ----
where ffmpeg >nul 2>nul
if errorlevel 1 (
    echo  [!] FFmpeg not found. Attempting winget install...
    winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
    where ffmpeg >nul 2>nul
    if errorlevel 1 (
        echo  [X] FFmpeg still missing from current PATH. Install manually:
        echo      winget install Gyan.FFmpeg      ^(then reopen this window^)
        goto :fail
    )
)
echo  [OK] FFmpeg found

REM ---- 3. Python deps ----
echo  [..] Installing Python deps: faster-whisper, numpy, pillow
%PY% -m pip install --quiet faster-whisper numpy pillow "av<14"
if errorlevel 1 (
    echo  [X] pip install failed. Run manually: %PY% -m pip install faster-whisper numpy pillow "av<14"
    goto :fail
)
echo  [OK] Python deps installed

REM ---- 4. copy skill into .claude/skills ----
set "DEST=%USERPROFILE%\.claude\skills\minimal-shorts"
echo  [..] Copying skill to %DEST%
if not exist "%USERPROFILE%\.claude\skills" mkdir "%USERPROFILE%\.claude\skills" 2>nul
if exist "%DEST%" rmdir /s /q "%DEST%"
xcopy "%SRC%" "%DEST%\" /e /i /q /y >nul
if errorlevel 1 (
    echo  [X] Copy failed - copy the folder manually to:
    echo      %DEST%
    goto :fail
)
echo  [OK] Skill installed: %DEST%

REM ---- 5. starter project (preserve existing user clips!) ----
set "PROJ=%USERPROFILE%\Xtrox\first-project"
echo  [..] Ensuring starter project at %PROJ%
mkdir "%PROJ%\inbox" "%PROJ%\work" "%PROJ%\output" 2>nul
if not exist "%PROJ%\project.json" (
    copy /y "%DEST%\assets\template\project.json" "%PROJ%\project.json" >nul
)
echo  [OK] Starter project ready

REM ---- 6. run doctor & asset validation ----
echo.
%PY% "%DEST%\scripts\doctor.py"
%PY% "%DEST%\scripts\validate.py" --assets

echo.
echo  ============================================
echo   Installed. How to use:
echo   1. open Claude Code in your project folder
echo   2. tell Claude:  "edit this video in the
echo      minimal style"  and give it the file
echo   3. review at  %DEST%\xtrox\plan-review.html
echo  ============================================
echo.
pause
exit /b 0

:fail
echo.
echo  Installation incomplete - fix the [X] items above and re-run.
echo.
pause
exit /b 1
