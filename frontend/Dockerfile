FROM nginx:alpine

# Explicit file list (not a blanket `COPY . .`) keeps build-only files
# like this Dockerfile and the *.template sources out of the served docroot.
COPY index.html style.css app.js config.js config.js.template /usr/share/nginx/html/

COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY 40-generate-config.sh /docker-entrypoint.d/40-generate-config.sh
RUN chmod +x /docker-entrypoint.d/40-generate-config.sh

# Cloud Run / Render inject $PORT (default 8080). nginx:alpine's
# docker-entrypoint.d scripts auto-run envsubst on any *.template file in
# /etc/nginx/templates/, and our own 40-generate-config.sh (above) handles
# config.js from BACKEND_API_URL the same way.
ENV PORT=8080
EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]
