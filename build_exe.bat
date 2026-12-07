@echo off
rem Buduje dist\Pakowanie.exe (jeden plik, program) + dist\sprzet.json (domyslna baza bez lekow) i - jesli jest Inno Setup 6 - instalator (dist\Pakowanie-setup-2.0.exe).
rem Wymaga: Python 3.10+ w PATH. Inno Setup: https://jrsoftware.org/isdl.php (darmowy).
setlocal
cd /d "%~dp0"

python -m pip install --quiet --upgrade pyinstaller -r requirements.txt || goto :err
python -m pytest tests -q || goto :err
python -m PyInstaller --noconfirm --clean pakowanie.spec || goto :err
python zrodla\baza_domyslna.py || goto :err
echo.
echo [OK] Wersja przenosna: dist\Pakowanie.exe + dist\sprzet.json  (para plikow - skopiowac razem gdziekolwiek)

set "ISCC="
for %%P in ("%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" "%ProgramFiles%\Inno Setup 6\ISCC.exe" "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe") do (
    if exist %%P if not defined ISCC set "ISCC=%%~P"
)
where iscc >nul 2>nul && if not defined ISCC set "ISCC=iscc"
if not defined ISCC (
    echo [INFO] Brak Inno Setup 6 - instalatora nie zbudowano. Zainstaluj z https://jrsoftware.org/isdl.php i uruchom ponownie.
    goto :koniec
)
"%ISCC%" /Q instalator.iss || goto :err
echo [OK] Instalator: dist\Pakowanie-setup-2.0.exe
goto :koniec

:err
echo.
echo [BLAD] Budowanie przerwane.
exit /b 1

:koniec
endlocal
exit /b 0
