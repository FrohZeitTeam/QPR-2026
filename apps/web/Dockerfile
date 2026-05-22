# ── Produktions-Image für die Next.js-Web-App (standalone) ────────────────────
# NEXT_PUBLIC_API_URL wird zur BUILD-Zeit ins Bundle inlined. Bei Pfad-basiertem
# Single-Host-Setup (Proxy routet /api,/auth,/health → Backend, Rest → Web) bleibt
# es LEER → relative, gleich-origin Requests (Cookies same-site, kein CORS nötig).
# Bei Subdomain-Trennung hier die absolute API-URL setzen (z. B. https://api.domain).

FROM node:22-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm ci

FROM node:22-alpine AS builder
WORKDIR /app
ARG NEXT_PUBLIC_API_URL=""
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL}
ENV NEXT_TELEMETRY_DISABLED=1
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

FROM node:22-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1
ENV PORT=3000
ENV HOSTNAME=0.0.0.0
RUN addgroup -g 1001 -S nodejs && adduser -S nextjs -u 1001

# standalone-Output enthält nur die nötigen Dateien + minimalen node_modules-Anteil
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
COPY --from=builder /app/public ./public

USER nextjs
EXPOSE 3000
CMD ["node", "server.js"]
