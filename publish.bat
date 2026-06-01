@echo off
echo ============================================================
echo      YOUTUBE SHORTS MAKER - GITHUB PUBLISHER 🚀
echo ============================================================
echo.

:: Navigate to project root folder
cd /d "%~dp0"

:: 1. Verify if Git is initialized
if not exist ".git" (
    echo [Setup] Initializing local Git repository...
    git init
    git branch -m main
    git add .
    git commit -m "Initial commit: Automated YouTube Shorts Maker Desktop Suite"
    echo.
)

:: 2. Check if GitHub CLI is installed
where gh >nul 2>nul
if errorlevel 1 (
    echo [ERROR] GitHub CLI (gh) was not found on your system!
    echo Please install it via scoop first:
    echo   scoop install gh
    echo.
    pause
    exit /b 1
)

:: 3. Check if user is authenticated with GitHub CLI
echo [Auth] Checking your GitHub login status...
gh auth status >nul 2>nul
if errorlevel 1 (
    echo [Auth] You are not logged into GitHub CLI. 
    echo We will now launch the authentication login wizard...
    echo.
    echo Please select:
    echo  - GitHub.com
    echo  - HTTPS
    echo  - Yes (authenticate Git credentials)
    echo  - Login with a web browser (press Enter to open browser)
    echo.
    pause
    gh auth login
    if errorlevel 1 (
        echo [ERROR] Authentication failed. Exiting.
        pause
        exit /b 1
    )
)
echo [Auth] GitHub authentication verified successfully.
echo.

:: 4. Create and push repository
echo [Publish] Creating a brand new repository on your GitHub account...
echo.
:: gh repo create will interactively ask if you want it public/private,
:: and automatically add the remote origin and push!
gh repo create youtube-shorts-maker --source=. --remote=origin --push

if errorlevel 1 (
    echo.
    echo [ERROR] Failed to create or push repository. 
    echo Ensure the repository name "youtube-shorts-maker" does not already exist on your GitHub!
    echo.
) else (
    echo.
    echo ============================================================
    echo 🎉 SUCCESS! Repository published to your GitHub!
    echo ============================================================
)
echo.
pause
