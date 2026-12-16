/**
 * 전산실 선택 화면의 목록 — 사이드바 트리에서 ZONE 을 뽑고, 최상위 위치별로 묶고, 검색으로 거른다.
 * 값의 출처는 전부 FMS다(D1). DOM·네트워크가 없는 순수 로직이라 `scripts/dev/zone-directory.test.mjs` 로 검사한다.
 */

import type { SidebarNode } from './api/types'

/** 최상위 위치(FMS 트리의 루트) — 전산실을 묶는 단위. */
export type ZoneRegion = { id: number; name: string }

/** 화면이 쓰는 전산실 1건. 여기서 임의 값을 만들지 않는다. */
export type ZoneSummary = {
  /** FMS `locations.id` — 이후 모든 ZONE 스코프 호출의 유일한 입력(C5). */
  id: number
  name: string
  /** FMS `locations.code` — 미설정이면 null. */
  code: string | null
  /** 최상위 위치. 전산실 자신이 루트면(상위가 조회 범위 밖이거나 없음) null. */
  region: ZoneRegion | null
  /** 최상위와 전산실 사이의 위치 경로(층·동). 없으면 빈 문자열. */
  subPath: string
  /** 사이드바 트리에 실린 RACK 레이어 자식 수 — 등록된 랙 수. */
  rackCount: number
  /** 자기+후손 자산 수. **ASSET READ가 없으면 응답에서 빠지므로 null**(0이 아니다). */
  totalAssetCount: number | null
}

/** 사이드바 트리를 훑어 ZONE 레이어 노드만 뽑는다. 순서는 FMS 트리 순서 그대로다. */
export function collectZones(roots: SidebarNode[]): ZoneSummary[] {
  const zones: ZoneSummary[] = []

  const walk = (node: SidebarNode, ancestors: SidebarNode[]) => {
    if (node.layer === 'ZONE') {
      const [root, ...between] = ancestors
      zones.push({
        id: node.id,
        name: node.name,
        code: node.code ?? null,
        region: root ? { id: root.id, name: root.name } : null,
        subPath: between.map((ancestor) => ancestor.name).join(' › '),
        rackCount: node.children.filter((child) => child.layer === 'RACK').length,
        totalAssetCount: node.totalAssetCount ?? null,
      })
      return // ZONE 아래는 RACK이라 더 내려갈 필요가 없다.
    }
    node.children.forEach((child) => walk(child, [...ancestors, node]))
  }

  roots.forEach((root) => walk(root, []))
  return zones
}

export type ZoneGroup = {
  /** null 이면 상위 위치가 없는 전산실 묶음. */
  region: ZoneRegion | null
  zones: ZoneSummary[]
  rackCount: number
}

/**
 * 최상위 위치별로 묶는다. 묶음과 묶음 안의 순서 모두 처음 나온 순서(= FMS 트리 순서)를 지킨다.
 * 상위 위치가 없는 전산실은 트리에서 지역 사이에 흩어져 있을 수 있어 한 묶음으로 모아 맨 뒤에 둔다.
 */
export function groupZones(zones: ZoneSummary[]): ZoneGroup[] {
  // 이름이 아니라 id 로 묶는다 — 같은 이름의 최상위 위치가 둘이어도 합쳐지지 않는다.
  const groups = new Map<number | null, ZoneGroup>()
  zones.forEach((zone) => {
    const key = zone.region?.id ?? null
    const group = groups.get(key) ?? { region: zone.region, zones: [], rackCount: 0 }
    group.zones.push(zone)
    group.rackCount += zone.rackCount
    groups.set(key, group)
  })
  const all = [...groups.values()]
  return [...all.filter((group) => group.region !== null), ...all.filter((group) => group.region === null)]
}

/**
 * 카드만 봐서는 구분이 안 되는 전산실(지역·중간 위치·이름이 모두 같음)의 id. 화면이 이때만 코드를 덧붙인다.
 * FMS 는 같은 부모 안에서만 이름 중복을 막으므로, 조회 범위가 좁아 부모가 가려진 사용자에게 실제로 생긴다.
 */
export function ambiguousZoneIds(zones: ZoneSummary[]): Set<number> {
  const byLabel = new Map<string, number[]>()
  zones.forEach((zone) => {
    const label = JSON.stringify([zone.region?.id ?? null, zone.subPath, zone.name])
    byLabel.set(label, [...(byLabel.get(label) ?? []), zone.id])
  })
  return new Set([...byLabel.values()].filter((ids) => ids.length > 1).flat())
}

/** 대소문자·띄어쓰기·한글 자모 분리(NFD) 차이로 못 찾는 일이 없게 맞춘다. */
const normalize = (text: string) => text.normalize('NFC').toLowerCase().replace(/\s+/g, '')

/**
 * 전산실 이름·코드·지역(카드에 보이는 중간 위치 포함) 이름 검색. 띄어 쓴 단어는 모두 맞아야 한다
 * ("인천 ups" = 인천 지역의 UPS실). 빈 검색어는 전체를 그대로 돌려준다.
 */
export function filterZones(zones: ZoneSummary[], query: string): ZoneSummary[] {
  const words = query.split(/\s+/).map(normalize).filter(Boolean)
  if (words.length === 0) return zones
  return zones.filter((zone) => {
    const fields = [zone.name, zone.code ?? '', zone.region?.name ?? '', zone.subPath].map(normalize)
    return words.every((word) => fields.some((field) => field.includes(word)))
  })
}
