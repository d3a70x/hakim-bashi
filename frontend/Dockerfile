ARG FRONTEND_NODE_IMAGE=node:24-alpine
ARG FRONTEND_NGINX_IMAGE=nginx:1.28-alpine

FROM ${FRONTEND_NODE_IMAGE} AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build

FROM ${FRONTEND_NGINX_IMAGE}
ENV API_PREFIX=/api/v1 CLINIC_TIMEZONE=Asia/Tehran FRONTEND_DOCTOR_IDS=""
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --chmod=755 docker-runtime.sh /docker-entrypoint.d/40-clinic-runtime.sh
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
