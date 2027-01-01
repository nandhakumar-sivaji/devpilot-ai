# Website. Build from the repository root:
#   docker build -f infrastructure/docker/web.Dockerfile -t devpilot-web .
FROM node:22-alpine AS build
WORKDIR /build
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web ./
# The address of the API is fixed when the site is built.
ARG API_URL=http://api:8000
ARG NEXT_PUBLIC_GITHUB_URL=
ENV API_URL=$API_URL NEXT_PUBLIC_GITHUB_URL=$NEXT_PUBLIC_GITHUB_URL NEXT_STANDALONE=1 NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM node:22-alpine
ENV NODE_ENV=production HOSTNAME=0.0.0.0 PORT=3000 NEXT_TELEMETRY_DISABLED=1
WORKDIR /srv
COPY --from=build /build/.next/standalone ./
COPY --from=build /build/.next/static ./.next/static
COPY --from=build /build/public ./public
USER node
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD ["wget", "-q", "--spider", "http://127.0.0.1:3000/login"]
CMD ["node", "server.js"]
