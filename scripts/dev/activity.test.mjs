// Run with Node 24+: node --experimental-strip-types --test scripts/dev/activity.test.mjs
// E144 활동 신호 스로틀: 30초 1회 이하 + 트레일링 + inputLagMs.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { ACTIVITY_EVENTS, createActivityThrottle, createInputFilter } from '../../src/api/activity.ts'

function fakeClock() {
  let now = 1_000
  let seq = 0
  const timers = new Map()
  return {
    clock: {
      now: () => now,
      setTimeout: (fn, ms) => { const id = ++seq; timers.set(id, { fn, at: now + ms }); return id },
      clearTimeout: (id) => { timers.delete(id) },
    },
    advance(ms) {
      const end = now + ms
      for (;;) {
        const next = [...timers.entries()].filter(([, t]) => t.at <= end).sort((a, b) => a[1].at - b[1].at)[0]
        if (!next) break
        timers.delete(next[0]); now = next[1].at; next[1].fn()
      }
      now = end
    },
    pending: () => timers.size,
  }
}

function setup() {
  const c = fakeClock()
  const sent = []
  const t = createActivityThrottle((lag) => sent.push({ at: c.clock.now(), lag }), c.clock)
  return { c, sent, t }
}

test('no input → no signal (timers and polling are not activity)', () => {
  const { c, sent } = setup()
  c.advance(10 * 60_000)
  assert.deepEqual(sent, [])
})

test('first input sends at once with lag 0', () => {
  const { sent, t } = setup()
  t.onInput()
  assert.deepEqual(sent, [{ at: 1_000, lag: 0 }])
})

test('inputs inside 30s collapse into one trailing send at the 30s mark, carrying the lag', () => {
  const { c, sent, t } = setup()
  t.onInput()               // 1000 → sent
  c.advance(5_000); t.onInput()
  c.advance(5_000); t.onInput() // last input at 11000
  assert.equal(sent.length, 1)
  c.advance(20_000)         // reaches 31000
  assert.deepEqual(sent[1], { at: 31_000, lag: 20_000 })
  c.advance(120_000)
  assert.equal(sent.length, 2, 'no input after the trailing send → silence')
})

test('continuous mouse movement sends at most once per 30s', () => {
  const { c, sent, t } = setup()
  for (let i = 0; i < 5 * 60 * 20; i++) { t.onInput(); c.advance(50) } // 5분, 50ms 간격
  const gaps = sent.slice(1).map((s, i) => s.at - sent[i].at)
  assert.ok(gaps.every((g) => g >= 30_000), `gaps ${gaps}`)
  assert.ok(sent.length >= 10 && sent.length <= 11, `count ${sent.length}`)
  assert.ok(sent.slice(1).every((s) => s.lag <= 50))
})

test('input after a quiet period sends immediately again', () => {
  const { c, sent, t } = setup()
  t.onInput()
  c.advance(45_000); t.onInput()
  assert.deepEqual(sent.map((s) => s.lag), [0, 0])
  assert.equal(sent[1].at - sent[0].at, 45_000)
})

test('stop cancels the trailing send and ignores later input', () => {
  const { c, sent, t } = setup()
  t.onInput(); c.advance(1_000); t.onInput()
  t.stop()
  assert.equal(c.pending(), 0)
  c.advance(60_000); t.onInput()
  assert.equal(sent.length, 1)
})

test('watched events match the contract (no scroll)', () => {
  assert.deepEqual([...ACTIVITY_EVENTS].sort(), ['keydown', 'pointerdown', 'pointermove', 'touchstart', 'wheel'])
})

test('input filter: untrusted events and still-cursor pointermove are not human input', () => {
  const human = createInputFilter()
  const move = (x, y, isTrusted = true) => human({ type: 'pointermove', isTrusted, screenX: x, screenY: y })
  assert.equal(human({ type: 'keydown', isTrusted: false }), false, 'dispatchEvent')
  assert.equal(move(10, 10, false), false)
  assert.equal(move(10, 10), true)
  assert.equal(move(10, 10), false, 'same position — RDP/KVM/driver noise')
  assert.equal(move(10, 10), false)
  assert.equal(move(11, 10), true)
  assert.equal(human({ type: 'keydown', isTrusted: true }), true)
  assert.equal(human({ type: 'pointerdown', isTrusted: true, screenX: 11, screenY: 10 }), true, 'clicks in place still count')
  assert.equal(human({ type: 'wheel', isTrusted: true }), true)
})
