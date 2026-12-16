// Run with Node 24+: node --experimental-strip-types --test scripts/dev/zone-directory.test.mjs
// 전산실 선택 화면: 최상위 위치별 묶음·순서·검색.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { ambiguousZoneIds, collectZones, filterZones, groupZones } from '../../src/zoneDirectory.ts'

let nextId = 1
const node = (layer, name, children = [], extra = {}) => ({ id: nextId++, layer, name, sortOrder: 0, children, ...extra })
const racks = (n) => Array.from({ length: n }, (_, i) => node('RACK', `R${i}`))
const zone = (name, rackCount, extra) => node('ZONE', name, racks(rackCount), extra)

const tree = () => [
  node('BUILDING', '포항', [zone('포항메인전산실', 2, { code: 'POH-01', totalAssetCount: 5 })]),
  node('BUILDING', '인천', [
    node('BUILDING', '연구동', [node('FLOOR', '9층', [zone('UPS실', 3, { code: 'ICN-09' })])]),
    zone('원료 백본실', 1),
  ]),
]

test('groups keep FMS tree order, not name order, and sum registered racks', () => {
  const groups = groupZones(collectZones(tree()))
  assert.deepEqual(groups.map((g) => [g.region.name, g.zones.map((z) => z.name), g.rackCount]), [
    ['포항', ['포항메인전산실'], 2],
    ['인천', ['UPS실', '원료 백본실'], 4],
  ])
})

test('region is the root; everything between root and zone becomes the small text', () => {
  const [poh, ups, raw] = collectZones(tree())
  assert.equal(poh.subPath, '')
  assert.equal(ups.subPath, '연구동 › 9층')
  assert.equal(raw.subPath, '')
})

test('missing asset count stays null, never 0', () => {
  const [poh, ups] = collectZones(tree())
  assert.equal(poh.totalAssetCount, 5)
  assert.equal(ups.totalAssetCount, null)
})

test('root zones share one group, placed after the regions', () => {
  const groups = groupZones(collectZones([zone('가', 1), ...tree().slice(0, 1), zone('나', 2)]))
  assert.deepEqual(groups.map((g) => [g.region?.name ?? null, g.zones.length, g.rackCount]), [['포항', 1, 2], [null, 2, 3]])
})

test('code is needed only when region, middle location and name are all the same', () => {
  const promoted = collectZones([zone('전산실1층', 1, { code: 'A-1' }), zone('전산실1층', 1, { code: 'B-1' }), zone('전산실2층', 1)])
  assert.deepEqual([...ambiguousZoneIds(promoted)], promoted.slice(0, 2).map((z) => z.id))
  const apart = collectZones([node('BUILDING', '가', [zone('통신실', 1)]), node('BUILDING', '나', [zone('통신실', 1)])])
  assert.equal(ambiguousZoneIds(apart).size, 0)
})

test('same-named roots are not merged', () => {
  const groups = groupZones(collectZones([node('BUILDING', '본사', [zone('A', 0)]), node('BUILDING', '본사', [zone('B', 0)])]))
  assert.equal(groups.length, 2)
})

test('search matches name, code and region; words are ANDed; case, spacing and NFD do not matter', () => {
  const zones = collectZones(tree())
  const find = (q) => filterZones(zones, q).map((z) => z.name)
  assert.deepEqual(find('메인'), ['포항메인전산실'])
  assert.deepEqual(find('icn-09'), ['UPS실'])
  assert.deepEqual(find('인천'), ['UPS실', '원료 백본실'])
  assert.deepEqual(find('인천 ups'), ['UPS실'])
  assert.deepEqual(find('연구동'), ['UPS실'])
  assert.deepEqual(find('원료백본'), ['원료 백본실'])
  assert.deepEqual(find('인천'.normalize('NFD')), ['UPS실', '원료 백본실'])
  assert.deepEqual(find('부산'), [])
  assert.equal(filterZones(zones, '   '), zones)
})
