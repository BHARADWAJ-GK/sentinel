#!/bin/bash
echo "Starting SENTINEL infrastructure..."
docker compose up -d postgres redis rabbitmq chromadb opa otel-collector jaeger prometheus grafana
echo "Waiting 15 seconds for services to start..."
sleep 15
docker compose ps
echo ""
echo "Services running:"
echo "  Grafana:    http://localhost:3001  (admin / sentinel_grafana)"
echo "  Jaeger:     http://localhost:16686"
echo "  Prometheus: http://localhost:9090"
