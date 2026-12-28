export type AccessStatus = 'trial' | 'paid' | 'expired' | 'suspended'
export type AccessAction = 'trial' | 'renew' | 'suspend' | 'resume'

export interface Company {
  id: number
  name: string
  status: AccessStatus
  is_trial: boolean
  version: number
  access_until: string
  contacts: {email: string; created_at: string | null}[]
  offers: number
  forecasts: number
}
export interface CompanyList {
  items: Company[]
  total: number
  summary: Partial<Record<AccessStatus | 'all', number>>
}
export interface AccessEvent {
  id: number
  company: string
  company_id: number
  actor: string
  created_at: string
  previous_until: string
  access_until: string
  action: AccessAction
  days: number | null
}

export const statusLabel = {
  trial:'Пробный', paid:'Подписка', expired:'Истёк', suspended:'Только просмотр',
}
export const actionLabel = {
  trial:'Продлить пробный срок', renew:'Продлить подписку',
  suspend:'Только просмотр', resume:'Снять ограничение',
}
const formatter = new Intl.DateTimeFormat('ru-RU', {day:'2-digit', month:'2-digit', year:'numeric', hour:'2-digit', minute:'2-digit'})
export const dateTime = (iso: string) => formatter.format(new Date(iso))
