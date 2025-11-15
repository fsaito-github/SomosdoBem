#!/bin/bash

# Script helper para iniciar ngrok apontando para a aplicação FastAPI

PORT=${1:-8000}

echo "🚀 Iniciando ngrok na porta $PORT..."
echo "📡 A URL pública será exibida abaixo"
echo ""

ngrok http $PORT

