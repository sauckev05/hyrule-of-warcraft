@echo off
rem Azeroth Solo / Zelda of Warcraft: deletes old copies of the game's own files.
rem It only looks in the folders named below, and it asks before it deletes anything.
setlocal EnableExtensions EnableDelayedExpansion
title Clean old game files
cd /d "%~dp0"
if not exist "ZeldaWoW\benilla.exe" goto wrong
if not exist "AzerothSolo\server\mangosd.exe" goto wrong
if not exist "SoloCraft 1.12.1\Data\patch-Z.MPQ" goto wrong

echo.
echo  Looking for old files...
set MODE=count
set /a N=0, MB=0, FAIL=0
call :all
if %N%==0 (
  echo  No old files found. Nothing to delete.
  goto rar
)
echo.
echo  Found %N% old files, about %MB% MB:
echo    - old copies of the game            (ZeldaWoW)
echo    - old copies of the server          (AzerothSolo\server)
echo    - old copies of the patch files     (SoloCraft 1.12.1\Data)
echo    - old update downloads              (_download and ZeldaWoW\_update)
echo    - empty bot_test_results logs       (AzerothSolo\server)
echo    - UPDATE.bat and INSTALL-HEAVY-BLOWS.bat, which would put an old server back
echo.
echo  KEPT: the game, the server, your characters, your settings, the Galahad game,
echo  your models and pictures, and the newest 2 or 3 backups of each.
echo.
echo  This cannot be undone.
echo.
set ANSWER=
set /p ANSWER= Type YES and press Enter to delete them (anything else keeps them): 
if /i not "!ANSWER!"=="YES" (
  echo  Nothing was deleted.
  goto rar
)
set MODE=delete
set /a N=0, MB=0, FAIL=0
call :all
echo.
echo  Deleted %N% files, about %MB% MB.
if not %FAIL%==0 echo  %FAIL% files could not be deleted. Close the game and the server, then run this again.

:rar
if not exist "SoloCraft.rar" goto end
if not exist "SoloCraft 1.12.1\Data\terrain.MPQ" goto end
echo.
echo  One more: SoloCraft.rar (about 5000 MB) is the first download of the game.
echo  The game does not use it. It is only needed to install everything again from zero.
set ANSWER=
set /p ANSWER= Type YES to delete it too (anything else keeps it): 
if /i not "!ANSWER!"=="YES" (
  echo  SoloCraft.rar was kept.
  goto end
)
del /f /q "SoloCraft.rar"
if exist "SoloCraft.rar" (echo  It could not be deleted.) else (echo  SoloCraft.rar was deleted.)

:end
echo.
pause
exit /b 0

:wrong
echo.
echo  This must be in the folder that holds ZeldaWoW, AzerothSolo and SoloCraft 1.12.1.
echo  Nothing was deleted.
pause
exit /b 1

:all
for %%F in ("ZeldaWoW\benilla.before-*.exe") do call :one "%%~F" "heroleap reach beasts"
for %%F in ("AzerothSolo\server\mangosd.before-*.exe") do call :one "%%~F" "heroleap ghosts champion cardfly chests step2cards borrow"
for %%F in ("SoloCraft 1.12.1\Data\patch-Z.before-*.MPQ.bak") do call :one "%%~F" ""
for %%F in ("SoloCraft 1.12.1\Data\patch-Z.MPQ.before-*") do call :one "%%~F" "leap ghosts noglow moontail steed professions curve"
for %%F in ("SoloCraft 1.12.1\Data\patch-V.MPQ.before-*") do call :one "%%~F" "cardfly chests bridge"
for %%F in ("SoloCraft 1.12.1\Data\patch-N.MPQ.before-*") do call :one "%%~F" "browtwirl"
for %%F in ("SoloCraft 1.12.1\Data\patch-N.MPQ.skin-mother.before-*") do call :one "%%~F" "browtwirl"
for %%F in ("SoloCraft 1.12.1\Data\patch-N.MPQ.skin-old.before-*") do call :one "%%~F" "browtwirl"
for %%F in ("ZeldaWoW\_update\benilla.exe.part*") do call :one "%%~F" ""
for %%F in (benilla.new.exe mangosd.new.exe mangosd.nov06.exe patch-Z.MPQ JOIN-NEW-CLIENT.bat) do call :one "ZeldaWoW\_update\%%F" ""
for %%F in ("_download\ZeldaWoW.zip*") do call :one "%%~F" ""
for /d %%D in ("_download\srv*") do (
  for %%F in ("%%~D\mangosd*.part*") do call :one "%%~F" ""
  for %%F in ("%%~D\benilla.part*") do call :one "%%~F" ""
  for %%F in ("%%~D\part0*") do call :one "%%~F" ""
  for %%F in (mangosd.exe benilla.exe benilla.old.exe) do call :one "%%~D\%%F" ""
)
for %%F in (UPDATE.bat INSTALL-HEAVY-BLOWS.bat) do call :one "AzerothSolo\%%F" ""
for %%F in ("AzerothSolo\server\bot_test_results_*.log") do if "%%~zF"=="0" call :one "%%~F" ""
exit /b

rem one file: %1 its path, %2 the backups to keep (the word after "before-")
:one
if not exist "%~1" exit /b
set "NAME=%~nx1"
for %%K in (%~2) do (
  if /i "!NAME!"=="benilla.before-%%K.exe" exit /b
  if /i "!NAME!"=="mangosd.before-%%K.exe" exit /b
  if /i "!NAME!"=="patch-Z.MPQ.before-%%K" exit /b
  if /i "!NAME!"=="patch-V.MPQ.before-%%K" exit /b
  if /i "!NAME!"=="patch-N.MPQ.before-%%K" exit /b
  if /i "!NAME!"=="patch-N.MPQ.skin-mother.before-%%K" exit /b
  if /i "!NAME!"=="patch-N.MPQ.skin-old.before-%%K" exit /b
)
set /a SIZE=%~z1 / 1048576
if %MODE%==delete (
  del /f /q "%~1" 2>nul
  if exist "%~1" (
    set /a FAIL+=1
    exit /b
  )
)
set /a N+=1, MB+=SIZE
exit /b
