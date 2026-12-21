import { useEffect, useState, type ReactNode } from 'react'
import { loadRuntimeConfig, RuntimeConfigError } from './runtimeConfig'
import { readSavedTheme } from './theme'

/** 이보다 오래 걸릴 때만 "불러오는 중"을 보인다 — 평소에는 글자가 번쩍이지 않게. */
const SLOW_NOTICE_MS = 1000

type GateState = { status: 'loading'; slow: boolean } | { status: 'ready' } | { status: 'failed'; reason: string }

/**
 * 실행 시 설정을 읽은 **뒤에만** 앱을 띄운다. 브랜딩·세션 요청이 모두 이 설정의 주소를 쓰므로
 * 그보다 먼저여야 한다. 못 읽으면 기본값으로 넘어가지 않고 다시 시도하게 한다.
 */
export function RuntimeConfigGate({ children }: { children: ReactNode }) {
  const [attempt, setAttempt] = useState(0)
  const [state, setState] = useState<GateState>({ status: 'loading', slow: false })

  useEffect(() => {
    const controller = new AbortController()
    const slow = window.setTimeout(() => setState({ status: 'loading', slow: true }), SLOW_NOTICE_MS)
    loadRuntimeConfig(`${import.meta.env.BASE_URL}runtime-config.json`, controller.signal)
      .then((): GateState => ({ status: 'ready' }))
      .catch((error: unknown): GateState => ({
        status: 'failed',
        reason: error instanceof RuntimeConfigError ? error.reason : '알 수 없는 오류',
      }))
      .then((next) => {
        if (controller.signal.aborted) return
        window.clearTimeout(slow)
        setState(next)
      })
    return () => {
      window.clearTimeout(slow)
      controller.abort()
    }
  }, [attempt])

  if (state.status === 'ready') return children

  return (
    <main className="lobby-shell" data-theme={readSavedTheme()}>
      {state.status === 'failed' ? (
        <section className="lobby-content">
          <div className="session-notice" role="alert">
            <p className="section-index">CONFIGURATION</p>
            <h2>화면 설정을 불러오지 못했습니다</h2>
            <p>네트워크 상태를 확인하고 다시 시도하세요. 계속되면 관리자에게 아래 사유를 알려 주세요.</p>
            <p>사유: {state.reason}</p>
            <button
              className="overview-button"
              type="button"
              onClick={() => {
                setState({ status: 'loading', slow: false })
                setAttempt((count) => count + 1)
              }}
            >
              다시 시도
            </button>
          </div>
        </section>
      ) : state.slow ? (
        <section className="lobby-content">
          <div className="session-notice" role="status">
            <p className="section-index">CONFIGURATION</p>
            <h2>화면 설정을 불러오는 중입니다…</h2>
          </div>
        </section>
      ) : null}
    </main>
  )
}
