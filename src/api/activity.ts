/**
 * FMS 유휴 자동 로그아웃(E144, 보안요건 11번)용 «활동 신호».
 *
 * FMS 는 사람의 입력만 활동으로 센다. rack3d 는 별도 SPA 라 FMS 화면의 입력 감시가 돌지 않으므로,
 * 3D 화면만 보며 조작하는 사람도 유휴 시간 뒤 끊긴다. 같은 브라우저의 FMS 탭과 3D 탭은 리프레시 쿠키
 * 하나를 쓰는 한 세션이라, 여기서 보낸 신호가 그 세션의 마지막 활동 시각을 갱신한다.
 * 계약: docs/fms-integration-security.md §11-56 (원문 netis-fms `docs/EPIC-E144-security-gaps.md` «rack3d 요청»).
 *
 * - 사람의 입력(아래 5종)이 있을 때만 보낸다. 타이머·폴링·SSE·장면 애니메이션은 활동이 아니다 —
 *   서버가 구분할 수 없으니 rack3d 가 지킨다. `scroll` 은 목록 갱신으로도 일어나므로 넣지 않는다.
 * - 30초에 1번 이하. 앞 신호 뒤 30초 안의 입력은 버리지 않고 30초가 되는 순간 한 번 더 보낸다(트레일링).
 *   버리면 마지막 입력이 서버에 닿지 않아 최대 30초 일찍 끊긴다.
 * - 본문 `inputLagMs` = 마지막 입력 뒤 지난 ms. 서버가 이만큼 당긴 시각을 활동 시각으로 쓴다.
 * - 401 처리는 client.ts 의 기존 경로(refresh 1회 → 실패 시 세션 파기·FMS 로그인 이동)를 그대로 탄다.
 */

export const ACTIVITY_INTERVAL_MS = 30_000

/** 활동으로 치는 입력. 카메라 회전·확대 드래그도 여기 걸린다. */
export const ACTIVITY_EVENTS = ['pointerdown', 'pointermove', 'keydown', 'wheel', 'touchstart'] as const

export type ActivityClock = {
  now: () => number
  setTimeout: (fn: () => void, ms: number) => unknown
  clearTimeout: (handle: unknown) => void
}

export type ActivityThrottle = {
  /** 입력 한 번. pointermove 처럼 잦은 이벤트에서도 부르므로 상수 시간이어야 한다. */
  onInput: () => void
  stop: () => void
}

/**
 * 30초 스로틀 + 트레일링. DOM 과 분리해 둔 순수 로직이다(시계·타이머 주입 → node:test 로 검사).
 */
export function createActivityThrottle(
  send: (inputLagMs: number) => void,
  clock: ActivityClock,
  intervalMs: number = ACTIVITY_INTERVAL_MS,
): ActivityThrottle {
  let lastInputAt = 0
  let lastSentAt = Number.NEGATIVE_INFINITY
  let pending = false
  let trailing: unknown = null
  let stopped = false

  const flush = () => {
    trailing = null
    if (stopped || !pending) return
    pending = false
    const now = clock.now()
    lastSentAt = now
    send(Math.max(0, Math.round(now - lastInputAt)))
  }

  return {
    onInput() {
      if (stopped) return
      lastInputAt = clock.now()
      pending = true
      if (trailing !== null) return
      const wait = lastSentAt + intervalMs - lastInputAt
      if (wait <= 0) flush()
      else trailing = clock.setTimeout(flush, wait)
    },
    stop() {
      stopped = true
      if (trailing !== null) clock.clearTimeout(trailing)
      trailing = null
    },
  }
}

/** 입력 판정에 쓰는 이벤트 필드만 — DOM 없이 테스트하려고 좁혔다. */
export type ActivityInputEvent = { type: string; isTrusted: boolean; screenX?: number; screenY?: number }

/**
 * 사람의 입력인지 거른다.
 * - `isTrusted` 가 아니면 버린다 — 스크립트가 `dispatchEvent` 로 만든 이벤트는 사람이 아니다.
 * - `pointermove` 는 좌표가 직전과 같으면 버린다. RDP·KVM·일부 드라이버는 커서가 그대로여도 이동 이벤트를
 *   주기적으로 보내고, 일부 브라우저는 DOM 이 바뀔 때 커서 아래에서 이동 이벤트를 낸다. 그걸 활동으로 치면
 *   자리를 비운 관제 화면이 세션을 끝없이 살려 유휴 로그아웃이 무력해진다.
 */
export function createInputFilter(): (event: ActivityInputEvent) => boolean {
  let lastX: number | null = null
  let lastY: number | null = null
  return (event) => {
    if (!event.isTrusted) return false
    if (event.type !== 'pointermove') return true
    const x = event.screenX ?? null
    const y = event.screenY ?? null
    if (x === lastX && y === lastY) return false
    lastX = x
    lastY = y
    return true
  }
}

/**
 * 창에 입력 감시를 건다. 돌려받은 함수로 뗀다(세션이 끝나면 반드시 뗀다).
 * capture 단계로 거는 이유: 3D 캔버스·패널이 전파를 막아도 사람의 입력은 입력이다.
 */
export function startActivitySignal(send: (inputLagMs: number) => void): () => void {
  const throttle = createActivityThrottle(send, {
    now: () => performance.now(),
    setTimeout: (fn, ms) => window.setTimeout(fn, ms),
    clearTimeout: (handle) => window.clearTimeout(handle as number),
  })
  const isHumanInput = createInputFilter()
  const listener = (event: Event) => {
    if (isHumanInput(event as unknown as ActivityInputEvent)) throttle.onInput()
  }
  const options: AddEventListenerOptions = { capture: true, passive: true }
  ACTIVITY_EVENTS.forEach((type) => window.addEventListener(type, listener, options))
  return () => {
    ACTIVITY_EVENTS.forEach((type) => window.removeEventListener(type, listener, options))
    throttle.stop()
  }
}
