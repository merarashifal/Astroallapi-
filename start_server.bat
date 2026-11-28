@echo off
title MeraRashifal Universal In-House Vedic Astrology API
color 0A
echo ================================================================
echo    MeraRashifal Universal In-House Vedic Astrology API Engine
echo    Powered by Swiss Ephemeris 2.10 (NASA JPL)
echo ================================================================
echo.
cd /d "D:\vedic-astro-api"
echo Starting FastAPI Engine on http://127.0.0.1:8000 ...
echo Interactive Swagger Docs available at http://127.0.0.1:8000/docs
echo.
"D:\vedic-astro-api\venv\Scripts\python.exe" -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
pause
