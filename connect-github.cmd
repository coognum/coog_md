@echo off
setlocal
cd /d "%~dp0"

echo Trusting this exact Git working directory...
git config --global --get-all safe.directory | findstr /x /c:"C:/Users/coogn/Documents/Obsidian Vault" >nul
if errorlevel 1 (
  git config --global --add safe.directory "C:/Users/coogn/Documents/Obsidian Vault"
  if errorlevel 1 goto :fail
)

echo Checking the Obsidian vault...
powershell -NoProfile -ExecutionPolicy Bypass -File ".\scripts\check-vault.ps1"
if errorlevel 1 goto :fail

git remote get-url origin >nul 2>&1
if errorlevel 1 (
  git remote add origin https://github.com/coognum/coog_md.git
) else (
  git remote set-url origin https://github.com/coognum/coog_md.git
)
if errorlevel 1 goto :fail

git branch -M main
git add .
if errorlevel 1 goto :fail

git diff --cached --quiet
if errorlevel 1 (
  git commit -m "docs: initialize Obsidian AI knowledge base"
  if errorlevel 1 goto :fail
) else (
  echo No new files need to be committed.
)

echo Pushing to GitHub. Complete the GitHub sign-in window if prompted.
git push -u origin main
if errorlevel 1 goto :fail

echo.
echo GitHub synchronization completed successfully.
pause
exit /b 0

:fail
echo.
echo Synchronization stopped because a command failed. No force-push was used.
pause
exit /b 1
