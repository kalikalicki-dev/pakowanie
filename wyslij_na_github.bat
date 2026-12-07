@echo off
chcp 65001 >nul
cd /d "%~dp0"
where git >nul 2>&1 || (echo Brak gita w PATH. & pause & exit /b 1)
if exist .git (echo Tu juz jest repozytorium .git - nic nie robie. & pause & exit /b 1)
git init -b main
git remote add origin https://github.com/kalikalicki-dev/pakowanie.git
git config user.name >nul 2>&1 || git config user.name "kalikalicki-dev"
git config user.email >nul 2>&1 || git config user.email "kalikalicki@gmail.com"
git fetch origin || (echo Fetch nieudany. & pause & exit /b 1)
rem strona GitHub Pages w katalogu glownym repo: ikony, manifest i sw.js z GitHuba, index.html = wyczyszczona stara PWA
git checkout origin/main -- icon-180.png icon-512.png manifest.webmanifest sw.js
copy /y pwa\index_stara_pwa.html index.html >nul
git add -A
git status --short
git commit -m "Aplikacja Pakowanie: kod z dysku (PyQt6, dane, zrodla, PWA), bez listy lekow"
rem nowa historia od zera - stare commity z lista lekow znikaja z GitHuba
git push --force -u origin main
pause
