@echo off
echo Starting SENTINEL infrastructure...
docker compose up -d postgres redis rabbitmq chromadb opa otel-collector jaeger prometheus grafana
echo.
echo Waiting 15 seconds for services to start...
timeout /t 15 /nobreak
echo.
echo Checking status...
docker compose ps
echo.
echo ============================================
echo Services running at:
echo   Grafana:    http://localhost:3001  (admin / sentinel_grafana)
echo   Jaeger:     http://localhost:16686
echo   Prometheus: http://localhost:9090
echo   RabbitMQ:   http://localhost:15672 (sentinel / sentinel_rabbit)
echo ============================================
echo.
echo Now run in separate terminals:
echo   BACKEND:  cd backend ^&^& venv\Scripts\activate ^&^& uvicorn app.main:app --reload
echo   FRONTEND: cd frontend ^&^& npm run dev
echo.
pause
