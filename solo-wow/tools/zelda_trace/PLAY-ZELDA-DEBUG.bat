@echo off
title Zelda of Warcraft (debug trace)
set WOW_MOVE_TRACE=%~dp0zelda-trace.txt
set WOW_MOVE_TRACE_TAGS=zroll,fct,use,zmark
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\play-zelda.ps1"
