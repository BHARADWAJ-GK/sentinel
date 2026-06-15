#!/bin/bash
set -e
echo "============================================"
echo "   SENTINEL Setup Script (Linux/Mac)"
echo "============================================"

echo ""
echo "[Step 1] Copying environment file..."
[ ! -f .env ] && cp .env.example .env && echo "Created .env" || echo ".env already exists"

echo ""
echo "[Step 2] Creating Python virtual environment..."
cd backend
python3 -m venv venv
echo "Virtual environment created"

echo ""
echo "[Step 3] Installing Python dependencies..."
source venv/bin/activate
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
echo "Python packages installed"

echo ""
echo "[Step 4] Downloading spaCy language model..."
python -m spacy download en_core_web_sm
echo "spaCy model downloaded"

echo ""
echo "[Step 5] Installing Node.js dependencies..."
cd ../frontend
npm install --silent
echo "Node.js packages installed"

cd ..

echo ""
echo "[Step 6] Pulling Ollama AI models (this downloads ~7GB)..."
ollama pull llama3.1
ollama pull phi3

echo ""
echo "============================================"
echo "  Setup Complete!"
echo "============================================"
echo ""
echo "Next steps:"
echo "  1. bash scripts/start.sh"
echo "  2. cd backend && source venv/bin/activate && uvicorn app.main:app --reload"
echo "  3. cd frontend && npm run dev"
echo "  4. Open: http://localhost:3000"
