type ID = string
interface Place {
  id: ID
  parent?: ID
  name: string
  aliases?: string[]
  systems?: Record<string, string> // 외부 시스템 ID
  level: string
  deviceIds: ID[]
  lighting: {primary: ID[], decorative: ID[], indicator: ID[]}
  sceneIds?: ID[]
}
interface Device {
  id: ID
  name: string
  installedAt: ID
  spaceIds: ID[]
  role?: string
  kind?: string // e.g. light, indicator, light_strip. Inspect actual values.
  aliases?: string[]
  skills: string[] // 장비가 가진 기술
  online: boolean
  controls: string[] // 현재 API에 노출한 제어 권한. []이면 제어 불가
}
interface Reading {
  id: ID
  age_s?: number
  on?: boolean | null
  mode?: string // 전원이 꺼져도 설정은 보존됨
  target?: number
  presence?: boolean | null
  motion?: boolean | null
  temperature?: number | null
  humidity?: number | null
  co2?: number | null
  fineDustLevel?: number | null
  dustLevel?: number | null
  tvoc?: number | null
  [field: string]: unknown
}
interface Scene {id: ID; name: string; shortcut?: string; room_id?: ID; spaceIds: ID[]}
interface Hub {
  context(): {now: string}
  states(): Reading[]
  history(): (Reading & {at: string})[]
  automations(): object[]
  preview(kind: 'device'|'scenario', targets: ID[], changes: object):
    {executed: false; saved: false; targets: ID[]; unchanged?: ID[]; observed?: Record<ID,object>}
}
declare const api: Hub
