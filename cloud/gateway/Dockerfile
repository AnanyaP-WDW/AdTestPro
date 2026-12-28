# syntax=docker/dockerfile:1
FROM node:22-slim AS builder

WORKDIR /app

COPY cloud/gateway/package*.json ./
# Coolify injects NODE_ENV=production during build; --include=dev keeps tsc available.
RUN npm ci --include=dev

COPY cloud/gateway/tsconfig.json ./
COPY cloud/gateway/src ./src
COPY cloud/gateway/sql ./sql

RUN npm run build && npm prune --omit=dev

FROM node:22-slim AS runtime

WORKDIR /app
ENV NODE_ENV=production

COPY --from=builder /app/package*.json ./
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/dist ./dist
COPY --from=builder /app/sql ./sql

EXPOSE 3000 3001

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD node -e "fetch('http://127.0.0.1:3000/api/health').then(r => process.exit(r.ok ? 0 : 1)).catch(() => process.exit(1))"

CMD ["sh", "-c", "node dist/migrate.js && exec node dist/index.js"]
