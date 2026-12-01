@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Tek dosyalik EXE olusturuluyor
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (where python >nul 2>nul && set "PY=python")
if not defined PY (
  echo Python bulunamadi. https://www.python.org/downloads/ adresinden kurun ^(PATH kutusunu isaretleyin^).
  pause
  exit /b 1
)
echo Gerekli kutuphaneler ve PyInstaller kuruluyor ^(internet gerekir^)...
%PY% -m pip install --upgrade pip
%PY% -m pip install -r requirements.txt pyinstaller
if errorlevel 1 ( echo Kurulum basarisiz. & pause & exit /b 1 )
echo.
echo EXE olusturuluyor. Bu islem 3-10 dakika surebilir, pencereyi kapatmayin...
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name AircraftWB --collect-submodules reportlab --exclude-module tkinter --exclude-module scipy main.py
if errorlevel 1 ( echo EXE olusturulamadi. & pause & exit /b 1 )
echo.
echo  HAZIR:  %~dp0dist\AircraftWB.exe
echo  Bu tek dosyayi istediginiz yere kopyalayin; cift tiklayinca calisir ^(Python gerekmez^).
echo  Ilk acilis 10-20 saniye surebilir.
echo.
pause
