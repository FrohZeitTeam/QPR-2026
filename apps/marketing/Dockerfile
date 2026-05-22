# ── Produktions-Image für die Astro-Marketing-Seite (statisch) ────────────────
# Astro baut statisches HTML (dist/), das von einem schlanken nginx ausgeliefert
# wird. Läuft hinter dem vorhandenen Reverse-Proxy (eigene Domain/vhost).

FROM node:22-alpine AS builder
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine AS runner
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
