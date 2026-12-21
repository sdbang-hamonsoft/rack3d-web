/**
 * 빌드 결과(`dist`)를 운영처럼 `/rack3d/` 아래에 내주는 개발용 서버(의존성 0). API 는 스텁(8777)으로 넘긴다.
 *
 *   PORT=5180 DIST=dist CONFIG=<runtime-config.json> node scripts/dev/serve-dist.mjs
 *
 * CONFIG  실행 시 설정을 이 파일로 바꿔 내준다(netis-ipmpls 앞단 nginx 흉내). `none` 이면 `index.html` 을 200 으로 준다
 *         (SPA 폴백 함정 재현). 비우면 dist 안의 파일.
 * PREFIX  `v1` 이면 `/api/v1/auth/*`·`/api/v1/rack3d/*` 만 스텁으로 넘기고 그 밖의 `/api` 는 418 로 답한다.
 * 받은 요청은 `GET /__log` 로 본다.
 */
import { createServer, request } from 'node:http'
import { existsSync, readFileSync, statSync } from 'node:fs'
import { extname, join, normalize } from 'node:path'

const { PORT = '5180', DIST = 'dist', CONFIG = '', PREFIX = '', STUB = '8777' } = process.env
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.json': 'application/json', '.glb': 'model/gltf-binary' }
const log = []

const apiTarget = (url) => {
  if (PREFIX !== 'v1') return url
  if (url.startsWith('/api/v1/auth/')) return url.replace('/api/v1/auth/', '/api/auth/')
  if (url.startsWith('/api/v1/rack3d/')) return url.replace('/api/v1/rack3d/', '/api/')
  return null
}

createServer((req, res) => {
  const { pathname } = new URL(req.url, 'http://localhost')
  if (pathname === '/__log') return res.end(JSON.stringify(log))
  log.push(`${req.method} ${req.url}`)
  if (pathname.startsWith('/api/')) {
    const path = apiTarget(req.url)
    if (path === null) { res.writeHead(418); return res.end() }
    const upstream = request({ port: Number(STUB), path, method: req.method, headers: req.headers }, (answer) => {
      res.writeHead(answer.statusCode, answer.headers)
      answer.pipe(res)
    })
    upstream.on('error', () => { res.writeHead(502); res.end() })
    return req.pipe(upstream)
  }
  const inner = normalize(pathname.replace(/^\/rack3d/, ''))
  let file = join(DIST, inner)
  if (inner === '/runtime-config.json' && CONFIG) file = CONFIG === 'none' ? join(DIST, 'index.html') : CONFIG
  if (!existsSync(file) || statSync(file).isDirectory()) file = join(DIST, 'index.html')
  res.writeHead(200, { 'Content-Type': TYPES[extname(file)] ?? 'application/octet-stream' })
  res.end(readFileSync(file))
}).listen(Number(PORT), '127.0.0.1')
