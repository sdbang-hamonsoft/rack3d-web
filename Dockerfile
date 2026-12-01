# Stage 1: Build static React SPA
FROM node:20-alpine AS builder

WORKDIR /app

# Copy package json files first for caching
COPY package.json package-lock.json ./
RUN npm ci

# Copy the rest of the project files and build
COPY . .
RUN npm run build

# Stage 2: Serve with lightweight Nginx
# 판을 박는다(E129, 2026-12-01). `nginx:alpine` 은 빌드 서버 캐시에 따라 옛 판이 들어가
# 1.31.8 이 고객사 설치판에 실렸다. 1.31.9 보안 공지 10건 + ssl_early_data CVE-2026-132779 때문에
# 1.31.10 이상이어야 한다. 올릴 때는 이 줄의 판을 바꾼다.
FROM nginx:1.31.10-alpine

# Nginx 설정은 deploy/nginx/ 에 파일로 둔다(인라인 echo 금지 — 리뷰·수정이 어렵다).
# security-headers.conf 가 보안 응답 헤더의 SSOT다.
COPY deploy/nginx/security-headers.conf /etc/nginx/snippets/rack3d-security-headers.conf
COPY deploy/nginx/default.conf /etc/nginx/conf.d/default.conf

# Copy build artifacts from builder stage
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
