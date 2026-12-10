@echo off
title Azeroth Solo - Valemont collision and walking data
echo Rebuilds the server's collision (vmaps) and walking (mmaps) data for Valemont Manor.
echo Close the game first. This takes about 20-30 minutes.
echo.
pause
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\valemont_collision.ps1"
pause
