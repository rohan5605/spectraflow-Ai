#!/bin/sh
# Runs automatically before nginx starts (nginx:alpine executes every
# script in /docker-entrypoint.d/ in alphabetical order). Regenerates
# config.js from config.js.template using the BACKEND_API_URL env var,
# so the frontend can be repointed at any backend URL just by setting
# an environment variable on the host (Render, Cloud Run, Railway, ...)
# -- no image rebuild required.
set -eu

: "${BACKEND_API_URL:=http://localhost:8000/api/v1}"
export BACKEND_API_URL

envsubst '${BACKEND_API_URL}' \
  < /usr/share/nginx/html/config.js.template \
  > /usr/share/nginx/html/config.js

echo "SpectraFlow AI frontend: BACKEND_API_URL set to ${BACKEND_API_URL}"
