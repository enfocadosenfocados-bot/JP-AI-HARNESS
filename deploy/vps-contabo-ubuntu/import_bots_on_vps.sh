#!/usr/bin/env bash
# ==============================================================================
# Importa tu paquete .jpbot.zip (exportado desde tu PC) en tu VPS Contabo
# Uso: bash import_bots_on_vps.sh ~/jp-orca-bundle-xxxx.jpbot.zip
# ==============================================================================
set -euo pipefail

ZIP_PATH="${1:-}"
if [ -z "$ZIP_PATH" ] || [ ! -f "$ZIP_PATH" ]; then
  echo "Uso: bash import_bots_on_vps.sh /ruta/al/archivo.jpbot.zip"
  exit 1
fi

echo ">>> Importando bots y bases desde $ZIP_PATH..."
curl -sS -X POST http://127.0.0.1:4849/orca/import-bundle \
  -H "Content-Type: application/json" \
  -d "{\"zipPath\": \"$ZIP_PATH\", \"importDbs\": true}" | jq .

echo ">>> Re-indexando memoria RAG por departamentos..."
curl -sS -X POST http://127.0.0.1:4849/rag/index-rbac \
  -H "Content-Type: application/json" \
  -d "{}" | jq .

echo "✅ Bots migrados y memoria RAG actualizada en la VPS."
