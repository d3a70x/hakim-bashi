declare global {
  interface Window {
    clinicConfig?: { apiPrefix?: string; timezone?: string; doctorIds?: string }
  }
}

const runtime = typeof window === 'undefined' ? undefined : window.clinicConfig
export const apiPrefix = runtime?.apiPrefix || import.meta.env?.VITE_API_PREFIX || '/api/v1'
export const timezone = runtime?.timezone || import.meta.env?.VITE_CLINIC_TIMEZONE || 'Asia/Tehran'
export const configuredDoctorIds = String(runtime?.doctorIds || import.meta.env?.VITE_DOCTOR_IDS || '')
  .split(',').map(Number).filter((id) => Number.isSafeInteger(id) && id > 0)
