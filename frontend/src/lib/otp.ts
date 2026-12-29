import { api, result } from './api'

export type SentCode = { mobile: string; sentAt: number }
export const resendDelay = 60_000

export function requestOtp(path: '/api/v1/auth/patients/register/request' | '/api/v1/shop/orders/verify/request' | '/api/v1/auth/recovery/request', mobile: string) {
  return result(api.POST(path, { body: { mobile } }))
}
