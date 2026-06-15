@echo off
echo ============================================
echo    SENTINEL Setup Script (Windows)
echo ============================================

echo.
echo [Step 1] Copying environment file...
if not exist .env (
    copy .env.example .env
    echo Created .env file
) else (
    echo .env already exists - skipping
)

echo.
echo [Step 2] Creating Python virtual environment...
cd backend
python -m venv venv
echo Virtual environment created

echo.
echo [Step 3] Installing Python dependencies...
call venv\Scripts\activate.bat
pip install --upgrade pip
pip install -r requirements.txt
echo Python packages installed

echo.
echo [Step 4] Downloading spaCy language model...
python -m spacy download en_core_web_sm
echo spaCy model downloaded

echo.
echo [Step 5] Installing Node.js dependencies...
cd ..\frontend
npm install
echo Node.js packages installed

cd ..

echo.
echo [Step 6] Pulling Ollama AI models...
echo This will download ~7GB. Please wait...
ollama pull llama3.1
ollama pull phi3

echo.
echo ============================================
echo   Setup Complete!
echo ============================================
echo.
echo Next steps:
echo   1. Start Docker Desktop
echo   2. Run: scripts\start.bat
echo   3. In a new terminal: cd backend ^&^& venv\Scripts\activate ^&^& uvicorn app.main:app --reload
echo   4. In a new terminal: cd frontend ^&^& npm run dev
echo   5. Open: http://localhost:3000
echo.
pause
