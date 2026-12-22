// Office. Type hints for reading real rows. Missing fields and null mean unknown.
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
interface Entry {
  key: ID
  title: string
  start?: string
}
interface CalendarEvent extends Entry {
  owner: ID
  attendees: ID[]
  place?: ID
  end?: string
  all_day?: boolean
  date?: string
  end_date?: string
}
interface Task extends Entry {
  assignees: ID[]
  due?: string // 마감일
  status: 'todo' | 'in_progress' | 'done'
  completedAt?: string // 실제 반환값에 완료 시각이 있어야 완료일 집계 가능
}
interface Leave {
  key: ID
  person: ID
  approver?: ID
  status: string
  kind: string
  period: string
  date: string
  cancels?: ID
}
interface Recent {did: string; event?: ID; task?: ID; leave?: ID}
interface Scene {id: ID; name: string; shortcut?: string; room_id?: ID}
interface Office {
  context(): {now: string; requester: ID; work_record: Recent[]}
  states(): Reading[]
  history(): (Reading & {at: string})[]
  events(): CalendarEvent[]
  tasks(): Task[]
  leaves(): Leave[]
  attendance(): {person: ID; isRequester: boolean; date: string; check_in: string; check_out?: string}[]
  messages(): {room: string; at: string; from: ID; text: string}[]
  automations(): object[]
  preview(kind: 'device'|'scenario'|'event'|'task'|'leave'|'message',
          targets: ID[], changes: object): {executed: false; saved: false; operation?: 'create'; targets: ID[]; unchanged?: ID[]; observed?: Record<ID,object>}
}
declare const api: Office

interface Channel {id: string; name: string}
