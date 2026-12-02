import request from '@/utils/http'

export const LICENSE_FIELDS = [
  { key: 'companyName', label: '企业名称' },
  { key: 'creditCode', label: '统一社会信用代码' },
  { key: 'entityType', label: '主体类型' },
  { key: 'representative', label: '法定代表人或负责人' },
  { key: 'address', label: '住所或经营场所' },
  { key: 'establishedOn', label: '成立日期' }
] as const

export type LicenseField = (typeof LICENSE_FIELDS)[number]['key']
export type LicenseStatus = 'queued' | 'processing' | 'ready' | 'failed' | 'completed'

export const LICENSE_STATUS_TEXT: Record<LicenseStatus, string> = {
  queued: '等待识别',
  processing: '识别中',
  ready: '待人工核对',
  failed: '识别失败',
  completed: '已完成'
}

export type FieldDecision = {
  action: 'accept' | 'reject'
  value: string | null
  reason: string | null
}

export interface LicenseSummary {
  id: string
  companyName: string
  subject: string
  business: string
  status: LicenseStatus
  createdAt: string
  reviewedCount: number
}

export interface LicenseCreationOptions {
  subjects: string[]
  businesses: string[]
  subjectsByBusiness: Record<string, string[]>
  maxUploadMb: number
}

export interface LicenseTask extends LicenseSummary {
  requireRejectionReason: boolean
  revision: number
  error: string | null
  retryAt: string | null
  ocrStartedAt: string | null
  ocrTimeoutSeconds: number | null
  ocrValues: Partial<Record<LicenseField, string | null>>
  decisions: Partial<Record<LicenseField, FieldDecision>>
  completedAt: string | null
}

const base = '/api/v1/license-tasks'

export function getLicenseCreationOptions(signal?: AbortSignal) {
  return request.get<LicenseCreationOptions>({
    url: base + '/creation-options',
    signal,
    showErrorMessage: false
  })
}

export function listLicenses(signal?: AbortSignal) {
  return request.get<LicenseSummary[]>({ url: base, signal, showErrorMessage: false })
}

export function createLicense(
  id: string,
  details: { subject: string; business: string },
  file: File
) {
  return request.put<LicenseTask>({
    url: base + '/' + id,
    params: details,
    data: file,
    headers: { 'Content-Type': 'image/png' },
    timeout: 60_000,
    showErrorMessage: false
  })
}

export function getLicense(id: string, signal?: AbortSignal) {
  return request.get<LicenseTask>({ url: base + '/' + id, signal, showErrorMessage: false })
}

export function getLicenseImage(id: string, signal?: AbortSignal) {
  return request.get<Blob>({
    url: base + '/' + id + '/image',
    responseType: 'blob',
    signal,
    showErrorMessage: false
  })
}

export function retryLicense(id: string) {
  return request.post<LicenseTask>({ url: base + '/' + id + '/retry', showErrorMessage: false })
}

export function saveLicenseField(
  id: string,
  key: LicenseField,
  revision: number,
  decision: { action: 'accept' | 'undo' } | { action: 'reject'; value?: string; reason?: string }
) {
  return request.put<LicenseTask>({
    url: base + '/' + id + '/fields/' + key,
    data: { revision, ...decision },
    showErrorMessage: false
  })
}

export function completeLicense(id: string, revision: number) {
  return request.post<LicenseTask>({
    url: base + '/' + id + '/complete',
    data: { revision },
    showErrorMessage: false
  })
}
