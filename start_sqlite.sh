#!/usr/bin/env bash
set -e
echo "=== Iniciando SOMA local (SQLite - modo desarrollo, SIN Supabase) ==="

# Activar entorno virtual
source backend/venv/bin/activate 2>/dev/null || true

# Cargar variables del .env EXCEPTO las de base de datos (para no tocar Supabase).
# Importante: server.py hace load_dotenv() y reinyectaría la URL desde .env,
# pero python-dotenv NO sobreescribe variables ya existentes (aunque estén vacías).
set -a
[ -f ".env" ] && source .env
set +a
export SUPABASE_URL=""
export DATABASE_URL=""

# Iniciar Flask (usa el venv si existe)
echo "Iniciando servidor Flask..."
PYTHON=python3
[ -f "backend/venv/bin/python" ] && PYTHON="backend/venv/bin/python"
nohup $PYTHON backend/server.py > /tmp/soma_flask.log 2>&1 &
FLASK_PID=$!
echo ""
echo "============================================"
echo "  SOMA iniciado correctamente (SQLite local)"
echo "  Dashboard: http://localhost:8080/dashboard"
echo "  PID Flask: $FLASK_PID"
echo "  Logs: tail -f /tmp/soma_flask.log"
echo "============================================"
echo ""