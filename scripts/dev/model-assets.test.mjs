import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { SERVER_MODEL_UNITS, LAYOUT_OBJECT_MODELS, LAYOUT_OBJECT_MODEL_HEIGHTS_M } from '../../src/rackLayouts.ts'

const loader = new GLTFLoader()
async function load(name) {
  const bytes = readFileSync(new URL(`../../public/models/${name}.glb`, import.meta.url))
  const gltf = await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), '')
  gltf.scene.updateMatrixWorld(true)
  return { gltf, box: new THREE.Box3().setFromObject(gltf.scene), bytes }
}
const near = (actual, expected, tolerance = .00002) => assert.ok(Math.abs(actual - expected) < tolerance, `${actual} != ${expected}`)
/** 표준 형상의 깊이(m). 서버는 모두 800mm, 네트워크 장비는 U 묶음마다 다르다. */
const standardDepth = (kind, u) => kind === 'server' ? .8 : u === 1 ? .35 : u === 2 ? .45 : u <= 4 ? .55 : u <= 7 ? .6 : .65

test('all 20 standard GLBs fit their U slot, rail width and depth', async () => {
  for (const kind of ['server', 'network']) for (let u = 1; u <= 10; u++) {
    const name = `standard-${kind}-${u}u`
    const { gltf, box, bytes } = await load(name)
    near(box.max.x - box.min.x, .483)
    near(box.min.y, -(u * .04445 - .001) / 2)
    near(box.max.y, (u * .04445 - .001) / 2)
    assert.ok(box.max.z < .419, name + ': face protrudes through photograph')
    assert.ok(box.min.z > .410 - standardDepth(kind, u) - .004, name + ': deeper than the drawing')
    assert.ok(bytes.length < 400000)
    assert.equal(gltf.parser.json.images?.length ?? 0, 0)
  }
})
test('vendor servers are modelled shapes without photographs and stay inside their U slot', async () => {
  for (const name of ['dell-poweredge-r760', 'hpe-proliant-dl360-gen11', 'cisco-ucs-c240-m7']) {
    const { gltf, box, bytes } = await load(name)
    near(box.max.x - box.min.x, .4826, .001)
    assert.ok(box.max.y - box.min.y <= SERVER_MODEL_UNITS[name] * .04445, name + ': taller than its slot')
    near((box.max.y + box.min.y) / 2, 0, .001)
    assert.ok(box.max.z > .412 && box.max.z < .45, name + ': front must sit just ahead of the rails')
    assert.ok(box.min.z > -.4, name + ': deeper than the rack')
    assert.ok(bytes.length < 400000)
    assert.equal(gltf.parser.json.images?.length ?? 0, 0)
  }
})
test('facility dimensions follow the drawings and floor-centred geometry', async () => {
  // 외곽 치수(m)와 허용 오차 — 손잡이·경첩·버튼처럼 도면 외곽 밖으로 나온 부분만큼 여유를 둔다.
  for (const [name, w, h, d, tolerance] of [
    ['precision-ac', 1.2, 1.98, .99, .02], ['distribution-board', .8, 2.2, .6, .03],
    ['door', .9, 2.1, .16, .002], ['battery-rack', .8, 2, 1, .002], ['gas-suppression', .45, 2.4, .4, .005],
    ['cctv', .062, .146, .18, .002], ['seismic-sensor', .15, .08, .1, .001], ['fire-detector', .16, .071, .1, .001],
    ['access-tag-reader', .22, .11, .148, .001], ['temperature-humidity-sensor', .094, .118, .052, .001],
    ['water-leak-sensor', .181, .024, .121, .001], ['speed-gate', .816, 1.003, .608, .001],
    ['gas-detector', .13, .203, .088, .001], ['aircon', 1.05, 1.88, .495, .001],
  ]) {
    const { gltf, box, bytes } = await load(`objects/${name}`)
    near(box.min.y, 0, .0001)
    near(box.max.y, h, tolerance)
    near(box.max.x - box.min.x, w, tolerance)
    near(box.max.z - box.min.z, d, tolerance)
    assert.ok(bytes.length < 400000)
    assert.equal(gltf.parser.json.images?.length ?? 0, 0)
  }
  const { gltf } = await load('objects/door')
  assert.ok(gltf.parser.json.materials.some(m => m.alphaMode === 'BLEND'), 'door glass must be transparent')
})
/** 정면·뒤·옆·위에서 격자로 광선을 쏴, 처음 만난 면이 뒤집힌 면인 비율. 앱은 뒷면을 그리지 않아 구멍으로 보인다. */
function flippedRatio({ gltf, box }) {
  gltf.scene.traverse((o) => { if (o.isMesh) o.material.side = THREE.DoubleSide })
  const center = box.getCenter(new THREE.Vector3())
  const radius = box.getSize(new THREE.Vector3()).length() / 2
  let hits = 0, flipped = 0
  for (const view of [[0, 0, 1], [0, 0, -1], [1, 0, 0], [-1, 0, 0], [0, 1, .001], [.6, .8, 1], [-.6, .8, -1]]) {
    const back = new THREE.Vector3(...view).normalize()
    const right = new THREE.Vector3(0, 1, 0).cross(back).normalize()
    const up = back.clone().cross(right)
    const half = (axis) => ['x', 'y', 'z'].reduce((sum, k) => sum + Math.abs(axis[k]) * (box.max[k] - box.min[k]) / 2, 0)
    for (let i = 0; i < 40; i++) for (let j = 0; j < 20; j++) {
      const origin = center.clone().addScaledVector(back, radius * 2)
        .addScaledVector(right, half(right) * ((i + .53) / 20 - 1)).addScaledVector(up, half(up) * ((j + .47) / 10 - 1))
      const found = new THREE.Raycaster(origin, back.clone().negate()).intersectObject(gltf.scene, true)
      if (!found.length) continue
      hits++
      // 앞뒤 두 장을 겹쳐 둔 얇은 판(환기구 날개)은 정상이다 — 같은 자리에 바로 선 면이 하나라도 있으면 된다.
      if (!found.some((hit) => hit.distance - found[0].distance < 1e-5 && hit.face.normal.dot(back) > -.01)) flipped++
    }
  }
  return flipped / hits
}
for (const name of ['dell-poweredge-r760', 'hpe-proliant-dl360-gen11', 'cisco-ucs-c240-m7',
  ...Object.values(LAYOUT_OBJECT_MODELS).map((n) => `objects/${n}`)]) {
  test(`${name} shows no flipped faces from outside`, async () => {
    const ratio = flippedRatio(await load(name))
    assert.ok(ratio < .003, `${(ratio * 100).toFixed(2)}% of rays hit a flipped face`)
  })
}
test('label heights match the models they float above', async () => {
  for (const [type, name] of Object.entries(LAYOUT_OBJECT_MODELS)) {
    const { box } = await load(`objects/${name}`)
    near(box.max.y, LAYOUT_OBJECT_MODEL_HEIGHTS_M[type], .01)
  }
})
