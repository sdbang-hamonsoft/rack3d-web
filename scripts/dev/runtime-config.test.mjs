// Run: node --experimental-strip-types --test scripts/dev/runtime-config.test.mjs
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { apiUrl, DISPLAY_DEFAULTS, getRuntimeConfig, loadRuntimeConfig, parseRuntimeConfig, RuntimeConfigError } from '../../src/runtimeConfig.ts'

const FMS = { authBase: '/api/auth', dataBase: '/api' }
const URL_PATH = '/rack3d/runtime-config.json'
const withFetch = async (fake, run) => {
  const original = globalThis.fetch
  globalThis.fetch = fake
  try { return await run() } finally { globalThis.fetch = original }
}
const failsWith = (reason) => (error) => error instanceof RuntimeConfigError && error.reason === reason

test('읽기 전에는 기본 주소로 넘어가지 않고 던진다', () => {
  assert.throws(() => getRuntimeConfig(), RuntimeConfigError)
  assert.throws(() => apiUrl('/auth/me'), RuntimeConfigError)
})

test('못 읽거나 틀린 파일은 실패이고, 실패한 뒤에도 설정은 비어 있다', async () => {
  const cases = [
    [async () => new Response('', { status: 404 }), 'HTTP 404'],
    [async () => new Response('<!doctype html><html></html>', { headers: { 'Content-Type': 'text/html' } }), 'JSON 아님'],
    [async () => Response.json([]), '형식 오류'],
    [async () => Response.json(null), '형식 오류'],
    [async () => Response.json({ dataBase: '/api' }), 'authBase 값 오류'],
    [async () => { throw new TypeError('offline') }, '연결 실패'],
  ]
  for (const [fake, reason] of cases) await withFetch(fake, () => assert.rejects(loadRuntimeConfig(URL_PATH), failsWith(reason)))
  const hang = (_url, { signal }) => new Promise((_resolve, reject) => signal.addEventListener('abort', () => reject(signal.reason)))
  await withFetch(hang, () => assert.rejects(loadRuntimeConfig(URL_PATH, undefined, 5), failsWith('응답 없음')))
  assert.throws(() => getRuntimeConfig(), RuntimeConfigError)
})

test('AbortSignal.any 가 없는 브라우저에서도 읽고, 화면이 사라지면 요청을 끊는다', async () => {
  const any = AbortSignal.any
  delete AbortSignal.any
  try {
    const unmount = new AbortController()
    const hang = (_url, { signal }) => new Promise((_resolve, reject) => signal.addEventListener('abort', () => reject(signal.reason)))
    await withFetch(hang, async () => {
      const pending = loadRuntimeConfig(URL_PATH, unmount.signal)
      unmount.abort()
      await assert.rejects(pending, failsWith('연결 실패'))
    })
    await withFetch(async () => Response.json(FMS), () => loadRuntimeConfig(URL_PATH, new AbortController().signal))
    assert.equal(apiUrl('/auth/me'), '/api/auth/me')
  } finally { AbortSignal.any = any }
})

test('주소는 같은 오리진의 /api 아래만 받는다', () => {
  for (const good of ['/api', '/api/auth', '/api/v1/auth', '/api/v1/rack3d', '/api/a-b']) {
    assert.equal(parseRuntimeConfig({ ...FMS, authBase: good }).authBase, good)
  }
  const bad = ['', '/', '/apix', 'api/auth', '//evil.example/api', 'https://evil.example/api', '/api//auth', '/api/../auth', '/api/./x',
    '/api/', '/api/Auth', '/api/%2e%2e', '/api\\evil', '/api?x=1', '/api#x', '/api\n', ' /api', null, undefined, 3, ['/api'], {}]
  for (const value of bad) for (const key of ['authBase', 'dataBase']) {
    assert.throws(() => parseRuntimeConfig({ ...FMS, [key]: value }), failsWith(`${key} 값 오류`), `${key}=${JSON.stringify(value)}`)
  }
})

test('표시용 값은 빠지거나 형식이 틀리면 기본값', () => {
  assert.deepEqual(parseRuntimeConfig(FMS), { ...FMS, ...DISPLAY_DEFAULTS })
  const originalWarn = console.warn
  const warned = []
  console.warn = (message) => warned.push(message)
  try {
    const wrong = { defaultProductName: ' ', layoutEditorPath: 1, layoutEditorName: null, deviceTelemetryNotice: 'false', companyBrand: 0, networkShapeCategories: ['NETWORK', 1] }
    assert.deepEqual(parseRuntimeConfig({ ...FMS, ...wrong }), { ...FMS, ...DISPLAY_DEFAULTS })
    assert.equal(warned.length, 6)
  } finally { console.warn = originalWarn }
  assert.deepEqual(parseRuntimeConfig({ ...FMS, networkShapeCategories: [' security ', ''] }).networkShapeCategories, ['SECURITY'])
})

test('저장소에 든 파일은 지금 FMS 값 그대로이고 요청 주소가 바뀌지 않는다', async () => {
  const file = JSON.parse(readFileSync(new URL('../../public/runtime-config.json', import.meta.url), 'utf8'))
  assert.deepEqual(file, { ...FMS, ...DISPLAY_DEFAULTS })
  await withFetch(async (url, options) => {
    assert.equal(url, URL_PATH)
    assert.equal(options.cache, 'no-store')
    assert.equal(options.redirect, 'error')
    return Response.json(file)
  }, () => loadRuntimeConfig(URL_PATH))
  for (const path of ['/auth/refresh', '/auth/me', '/auth/activity', '/auth/branding', '/locations/sidebar', '/zones/3/racks', '/assets/5/images/FRONT?variant=texture&v=ab']) {
    assert.equal(apiUrl(path), `/api${path}`)
  }
})

test('netis-ipmpls 값이면 인증·데이터 주소가 갈린다', async () => {
  await withFetch(async () => Response.json({ authBase: '/api/v1/auth', dataBase: '/api/v1/rack3d' }), () => loadRuntimeConfig(URL_PATH))
  assert.equal(apiUrl('/auth/refresh'), '/api/v1/auth/refresh')
  assert.equal(apiUrl('/auth/activity'), '/api/v1/auth/activity')
  assert.equal(apiUrl('/locations/sidebar'), '/api/v1/rack3d/locations/sidebar')
  assert.equal(apiUrl('/zones/3/u-maps'), '/api/v1/rack3d/zones/3/u-maps')
})
