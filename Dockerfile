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

# 기반 이미지 패키지 보안 하한. 하한을 걸어 고친 판이 없으면 빌드가 실패하게 한다
# (`apk upgrade` 는 고친 판이 없어도 조용히 성공한다). 기반 판을 올려 이미 하한 이상이면 해당 항목은 지워도 된다.
# - libxml2 2.13.9-r3 HIGH 6건(E130, 2026-12-02 — 고객사 컨테이너 스캔). nginx 가 xslt 를 싣지 않아 실위험은 없다.
# - libssl3·libcrypto3 3.5.9-r1(CVE-2026-107494·124709), busybox·busybox-binsh·ssl_client 1.37.0-r31
#   (CVE-2026-140044) HIGH 7건(E131, 2026-12-02 trivy DB 갱신 — NETIS FMS 1.7.2 설치판 조립 게이트).
RUN apk add --no-cache 'libxml2>=2.13.9-r5' 'libssl3>=3.5.10-r0' 'libcrypto3>=3.5.10-r0' \
    'busybox>=1.37.0-r32' 'busybox-binsh>=1.37.0-r32' 'ssl_client>=1.37.0-r32'

# Nginx 설정은 deploy/nginx/ 에 파일로 둔다(인라인 echo 금지 — 리뷰·수정이 어렵다).
# security-headers.conf 가 보안 응답 헤더의 SSOT다.
COPY deploy/nginx/security-headers.conf /etc/nginx/snippets/rack3d-security-headers.conf
COPY deploy/nginx/default.conf /etc/nginx/conf.d/default.conf

# Copy build artifacts from builder stage
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
