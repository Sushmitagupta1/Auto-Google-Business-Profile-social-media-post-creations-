@echo off
chcp 65001 >nul
title Building GBP Auto Poster...

echo Installing PyInstaller...
pip install pyinstaller

echo Building standalone app...
pyinstaller ^
    --name "GBP Auto Poster" ^
    --onedir ^
    --add-data "app/templates;app/templates" ^
    --add-data "static;static" ^
    --add-data ".env;." ^
    --hidden-import "app.database.models" ^
    --hidden-import "app.database.session" ^
    --hidden-import "app.services.outlet_service" ^
    --hidden-import "app.services.post_service" ^
    --hidden-import "app.services.gbp_service" ^
    --hidden-import "app.services.image_service" ^
    --hidden-import "app.services.template_service" ^
    --hidden-import "app.routes.dashboard" ^
    --hidden-import "app.routes.auth_routes" ^
    --hidden-import "app.scheduler.jobs" ^
    --hidden-import "app.config" ^
    --hidden-import "app.schemas.schemas" ^
    --hidden-import "aiosqlite" ^
    --hidden-import "apscheduler" ^
    --hidden-import "httpx" ^
    --hidden-import "jinja2" ^
    --hidden-import "pydantic_settings" ^
    --hidden-import "sqlalchemy" ^
    --hidden-import "multipart" ^
    --collect-all "starlette" ^
    --collect-all "fastapi" ^
    --collect-all "uvicorn" ^
    --noconfirm ^
    run.py

echo.
echo Build complete!
echo App is in "dist\GBP Auto Poster\"
echo Run "GBP Auto Poster.exe" to start.
pause
