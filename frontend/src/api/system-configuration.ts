import request from '@/utils/http'

export type ChecklistNode =
  | { name: string; children: ChecklistNode[] }
  | { name: string; description: string }

export interface ReviewChecklist {
  businesses: ChecklistNode[]
}

export type SettingValue = boolean | number | ReviewChecklist

interface FieldBase {
  key: string
  label: string
  description: string
  overridden: boolean
}

export type SettingField =
  | (FieldBase & { kind: 'toggle'; value: boolean; defaultValue: boolean })
  | (FieldBase & {
      kind: 'number'
      value: number
      defaultValue: number
      minimum: number
      maximum: number
      unit: string
    })
  | (FieldBase & {
      kind: 'checklist'
      value: ReviewChecklist
      defaultValue: ReviewChecklist
      maxSiblings: number
      maxNodes: number
    })

export interface ConfigurationSection {
  key: string
  label: string
  description: string
  icon: string
  fields: SettingField[]
}

export interface SystemConfiguration {
  revision: number
  updatedAt: string | null
  updatedBy: string | null
  sections: ConfigurationSection[]
}

const url = '/api/v1/system-configuration'

export function getSystemConfiguration(signal?: AbortSignal) {
  return request.get<SystemConfiguration>({ url, signal, showErrorMessage: false })
}

export function saveSystemConfiguration(
  revision: number,
  changes: Record<string, SettingValue | null>
) {
  return request.request<SystemConfiguration>({
    url,
    method: 'PATCH',
    data: { revision, changes },
    showErrorMessage: false
  })
}
