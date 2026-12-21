/**
 * 실행 시 설정 — 이미지 하나를 NETIS FMS 와 netis-ipmpls 가 같이 쓰기 위한 값(§11-58).
 *
 * `/rack3d/runtime-config.json` 을 **화면을 그리기 전에** 한 번 읽는다(`RuntimeConfigGate`). 저장소에 든
 * `public/runtime-config.json` 이 FMS 값이고, 다른 제품은 앞단 nginx 가 이 경로만 자기 파일로 바꿔 준다.
 *
 * - 주소 두 개(`authBase`·`dataBase`)는 **필수**다. 빠지거나 형식이 틀리면 기본값으로 넘어가지 않고 실패한다 —
 *   틀린 주소로 세션을 갱신하면 로그인 안내에 갇힌다.
 * - 표시용 값은 빠지거나 형식이 틀리면 기본값을 쓴다. 문구 하나 때문에 관제 화면이 막히면 안 된다.
 */
export type RuntimeConfig = {
  /** 인증 주소(`refresh`·`me`·`activity`·`branding`). 갱신 쿠키의 Path 와 같아야 한다. */
  authBase: string
  /** 데이터 조회 주소(위치·랙·배치·설비 상태·사진). */
  dataBase: string
  /** 브랜딩을 받지 못했을 때 쓰는 제품명. */
  defaultProductName: string
  /** 배치 편집 화면의 전체 메뉴 경로. */
  layoutEditorPath: string
  /** 배치 편집 화면의 짧은 이름. */
  layoutEditorName: string
  /** 장비 단위 지표를 "수집하지 않습니다"라고 안내할지. */
  deviceTelemetryNotice: boolean
  /** 회사 표기(시작 화면 로고·머리글 글자)를 보일지. */
  companyBrand: boolean
  /** 네트워크 장비 모양으로 그릴 자산 분류(대문자). */
  networkShapeCategories: readonly string[]
}

type DisplayConfig = Omit<RuntimeConfig, 'authBase' | 'dataBase'>

export const DISPLAY_DEFAULTS: DisplayConfig = {
  defaultProductName: 'NETIS FMS',
  layoutEditorPath: '환경설정 > 레이아웃 설정',
  layoutEditorName: '레이아웃 설정',
  deviceTelemetryNotice: true,
  companyBrand: true,
  networkShapeCategories: ['NETWORK'],
}

export const RUNTIME_CONFIG_TIMEOUT_MS = 10_000

/** 같은 오리진의 `/api` 아래만 받는다 — 액세스 토큰이 다른 곳으로 나가지 않게 한다. */
const API_BASE = /^\/api(\/[a-z0-9-]+)*$/

/** `reason` 은 화면에 그대로 보이는 짧은 사유다. 받은 내용이나 예외 원문을 담지 않는다. */
export class RuntimeConfigError extends Error {
  readonly reason: string

  constructor(reason: string) {
    super(`runtime-config.json: ${reason}`)
    this.name = 'RuntimeConfigError'
    this.reason = reason
  }
}

export function parseRuntimeConfig(raw: unknown): RuntimeConfig {
  if (typeof raw !== 'object' || raw === null || Array.isArray(raw)) throw new RuntimeConfigError('형식 오류')
  const source = raw as Record<string, unknown>

  const base = (key: 'authBase' | 'dataBase'): string => {
    const value = source[key]
    if (typeof value !== 'string' || !API_BASE.test(value)) throw new RuntimeConfigError(`${key} 값 오류`)
    return value
  }
  const display = <K extends keyof DisplayConfig>(key: K, read: (value: unknown) => DisplayConfig[K] | null): DisplayConfig[K] => {
    if (source[key] === undefined) return DISPLAY_DEFAULTS[key]
    const value = read(source[key])
    if (value !== null) return value
    console.warn(`runtime-config.json: ${key} 값을 읽을 수 없어 기본값을 씁니다.`)
    return DISPLAY_DEFAULTS[key]
  }
  const text = (value: unknown) => (typeof value === 'string' && value.trim() ? value.trim() : null)
  const flag = (value: unknown) => (typeof value === 'boolean' ? value : null)
  const categories = (value: unknown) => (
    Array.isArray(value) && value.every((item): item is string => typeof item === 'string')
      ? value.map((item) => item.trim().toUpperCase()).filter(Boolean)
      : null
  )

  return {
    authBase: base('authBase'),
    dataBase: base('dataBase'),
    defaultProductName: display('defaultProductName', text),
    layoutEditorPath: display('layoutEditorPath', text),
    layoutEditorName: display('layoutEditorName', text),
    deviceTelemetryNotice: display('deviceTelemetryNotice', flag),
    companyBrand: display('companyBrand', flag),
    networkShapeCategories: display('networkShapeCategories', categories),
  }
}

let active: RuntimeConfig | null = null

/** 읽기 전에 부르면 던진다 — 기본 주소로 조용히 요청이 나가는 경로를 만들지 않는다. */
export function getRuntimeConfig(): RuntimeConfig {
  if (!active) throw new RuntimeConfigError('아직 읽지 않음')
  return active
}

/**
 * 설정을 읽어 {@link getRuntimeConfig} 에 넘긴다. 실패하면 {@link RuntimeConfigError}.
 *
 * SPA 서버는 없는 파일에 `index.html` 을 200 으로 주기도 하므로 상태 코드만 믿지 않고 내용까지 검사한다.
 */
export async function loadRuntimeConfig(url: string, signal?: AbortSignal, timeoutMs = RUNTIME_CONFIG_TIMEOUT_MS): Promise<RuntimeConfig> {
  // `AbortSignal.any` 는 빌드 대상 브라우저(Chrome 111 등) 일부에 없다 — 쓰면 그 브라우저에서 앱이 아예 안 뜬다.
  const controller = new AbortController()
  const abort = () => controller.abort()
  signal?.addEventListener('abort', abort, { once: true })
  if (signal?.aborted) abort()
  let timedOut = false
  const timeout = setTimeout(() => {
    timedOut = true
    abort()
  }, timeoutMs)
  let raw: unknown
  try {
    const response = await fetch(url, { cache: 'no-store', redirect: 'error', signal: controller.signal })
    if (!response.ok) throw new RuntimeConfigError(`HTTP ${response.status}`)
    raw = await response.json()
  } catch (error) {
    if (error instanceof RuntimeConfigError) throw error
    if (error instanceof SyntaxError) throw new RuntimeConfigError('JSON 아님')
    throw new RuntimeConfigError(timedOut ? '응답 없음' : '연결 실패')
  } finally {
    clearTimeout(timeout)
    signal?.removeEventListener('abort', abort)
  }
  active = parseRuntimeConfig(raw)
  return active
}

/** API 경로 → 요청 주소. `/auth/…` 는 인증 주소, 나머지는 데이터 주소를 쓴다. */
export function apiUrl(path: string): string {
  const { authBase, dataBase } = getRuntimeConfig()
  return path.startsWith('/auth/') ? `${authBase}${path.slice('/auth'.length)}` : `${dataBase}${path}`
}
