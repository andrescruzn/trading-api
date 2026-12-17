# syntax=docker/dockerfile:1.7
# ======================================================================
# frontend/Dockerfile — SPA React servida con nginx
#
# El contexto de build es la RAÍZ del repo (ahí viven package.json y las
# configs de Vite):
#   docker build -f frontend/Dockerfile \
#     --build-arg VITE_API_URL=https://api.midominio.com/api -t trading-web .
#
# VITE_API_URL se incrusta en el bundle al compilar: cambiarla exige
# reconstruir la imagen (en Coolify: marcarla como "Build Variable").
# ======================================================================

# ----------------------------------------------------------------------
# 1) Build con pnpm (corepack respeta "packageManager" de package.json)
# ----------------------------------------------------------------------
FROM node:24-slim AS build

ENV COREPACK_ENABLE_DOWNLOAD_PROMPT=0
RUN corepack enable

WORKDIR /src

COPY package.json pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile

COPY tsconfig.json tsconfig.app.json tsconfig.node.json tsr.config.json vite.config.ts components.json ./
COPY frontend ./frontend

ARG VITE_API_URL
RUN test -n "$VITE_API_URL" || { echo "Falta el build arg VITE_API_URL" >&2; exit 1; }
ENV VITE_API_URL=$VITE_API_URL

RUN pnpm build

# ----------------------------------------------------------------------
# 2) Runtime: nginx sin root, solo archivos estáticos
# ----------------------------------------------------------------------
FROM nginxinc/nginx-unprivileged:stable-alpine

COPY docker/nginx/security-headers.conf /etc/nginx/snippets/security-headers.conf
COPY docker/nginx/frontend.conf /etc/nginx/conf.d/default.conf
COPY --from=build /src/frontend/dist /usr/share/nginx/html

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD wget -q --spider http://127.0.0.1:8080/ || exit 1
