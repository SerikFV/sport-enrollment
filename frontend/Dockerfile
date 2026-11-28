FROM node:24-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN --mount=type=secret,id=build_ca,target=/run/secrets/build-ca.pem \
    if [ -f /run/secrets/build-ca.pem ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/build-ca.pem; fi; \
    npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
