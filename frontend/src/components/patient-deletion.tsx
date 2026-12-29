import { useQueryClient } from '@tanstack/react-query'
import { api, result } from '../lib/api'
import { ActionForm, Dialog } from './ui'

export function PatientDeletion({ target, close, deleted }: {
  target: { kind: 'account' | 'record'; id: number; name: string }
  close: () => void
  deleted: () => void
}) {
  const cache = useQueryClient()
  const account = target.kind === 'account'
  return <Dialog title={account ? 'حذف دائمی حساب کاربر' : 'حذف دائمی پرونده'} close={close}>
    <ActionForm button="تأیید حذف دائمی" destructive run={async () => {
      if (account) {
        await result(api.DELETE('/api/v1/patients/accounts/{account_id}', { params: { path: { account_id: target.id } } }))
      } else {
        await result(api.DELETE('/api/v1/patients/{record_id}/permanent', { params: { path: { record_id: target.id } } }))
      }
      await cache.invalidateQueries({ predicate: ({ queryKey: [key] }) =>
        ['accounts', 'records', 'record', 'dashboard', 'appointments', 'appointment', 'availability',
          'exams', 'examination', 'prescription', 'prescription-examination', 'examination-prescriptions',
          'invoice', 'invoices'].some((related) => related === key),
      })
      deleted()
    }}>
      <p>با حذف «{target.name}»، حساب و پروندهٔ متصل به آن، مشاوره‌ها، معاینه‌ها و نسخه‌های مرتبط برای همیشه حذف می‌شوند. صورتحساب‌ها و سوابق پرداخت باقی می‌مانند.</p>
      <label className="check"><input type="checkbox" required/> می‌دانم این حذف قابل بازگشت نیست.</label>
    </ActionForm>
  </Dialog>
}
