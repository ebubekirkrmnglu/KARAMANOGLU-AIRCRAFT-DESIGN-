@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Aircraft Weight, Balance & Stability Analyzer
set "PY="
set "PYW="
where py >nul 2>nul && (set "PY=py -3" & set "PYW=pyw -3")
if not defined PY (where python >nul 2>nul && (set "PY=python" & set "PYW=pythonw"))
if not defined PY (
  echo.
  echo  Python bulunamadi.
  echo  https://www.python.org/downloads/ adresinden Python 3.11 veya ustunu kurun.
  echo  Kurulumda "Add python.exe to PATH" kutusunu ISARETLEYIN, sonra bu dosyaya tekrar cift tiklayin.
  echo.
  pause
  exit /b 1
)
%PY% -c "import PyQt6, matplotlib, pandas, openpyxl, reportlab, numpy" >nul 2>nul
if errorlevel 1 (
  echo.
  echo  Ilk calistirma: gerekli kutuphaneler kuruluyor. Internet gerekir, birkac dakika surebilir...
  echo.
  %PY% -m pip install --upgrade pip
  %PY% -m pip install -r requirements.txt
  if errorlevel 1 (
    echo.
    echo  Kurulum basarisiz oldu. Internet baglantinizi kontrol edip tekrar deneyin.
    pause
    exit /b 1
  )
)
start "" %PYW% main.py
exit /b 0
