import { useEffect, useRef, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Download, Eye, Printer } from 'lucide-react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api, result, type Schema } from '../lib/api'
import { date, label, number, numeric, toman } from '../lib/format'
import { PrintLayout } from '../components/layout'
import { useIdentity } from '../components/session'
import { ActionForm, Badge, Dialog, ErrorState, Field, int, Load, MoneyInput, optional, Page, Pagination, Panel, Pending, Select, str, Table } from '../components/ui'

export function DocumentActions({ id, document: kind }: { id: number; document: 'invoice' | 'prescription' }) {
  const [preview, setPreview] = useState('')
  const [busy, setBusy] = useState(false)
  const [failure, setFailure] = useState<unknown>(null)
  const url = useRef('')
  useEffect(() => () => { if (url.current) URL.revokeObjectURL(url.current) }, [])
  async function open(download: boolean) {
    setBusy(true); setFailure(null)
    try {
      const file = kind === 'invoice'
        ? await result(api.GET('/api/v1/billing/invoices/{invoice_id}/pdf', { parseAs: 'blob', params: { path: { invoice_id: id } } }))
        : await result(api.GET('/api/v1/prescriptions/{prescription_id}/pdf', { parseAs: 'blob', params: { path: { prescription_id: id } } }))
      if (url.current) URL.revokeObjectURL(url.current)
      url.current = URL.createObjectURL(file)
      if (download) {
        const link = document.createElement('a'); link.href = url.current; link.download = `${kind}-${id}.pdf`; link.click()
      } else setPreview(url.current)
    } catch (error) { setFailure(error) } finally { setBusy(false) }
  }
  return <div className="document-actions no-print"><div className="actions">
    <button className="btn secondary" disabled={busy} onClick={() => void open(false)}><Eye size={17}/> پیش‌نمایش PDF</button>
    <button className="btn secondary" disabled={busy} onClick={() => void open(true)}><Download size={17}/> دانلود PDF</button>
    <button className="btn secondary" onClick={() => window.print()}><Printer size={17}/> چاپ</button></div>
    {failure !== null && <ErrorState error={failure}/>}
    {preview && <Dialog title="پیش‌نمایش چاپ" close={() => setPreview('')}><iframe title="پیش‌نمایش فایل PDF" className="pdf-preview" src={preview}/></Dialog>}</div>
}
type PrescriptionItem = Schema<'PatientPrescriptionItemResponse'> & { unit_price?: string | number }
export function PrescriptionItems({ items, showPrice, action }: { items: PrescriptionItem[]; showPrice?: boolean; action?: (row: PrescriptionItem) => React.ReactNode }) {
  return <Table headings={['دارو', 'تعداد', 'دستور مصرف', ...(showPrice ? ['قیمت واحد'] : []), ...(action ? ['عملیات'] : [])]} rows={items.map((row) => ({
    key: row.id, cells: [row.medication_name, number(row.quantity),
      <div className="med-instructions"><strong>{row.dosage} · {row.frequency}</strong><span>{[row.timing, row.duration_days ? `${number(row.duration_days)} روز` : null, row.administration_method].filter(Boolean).join(' · ')}</span><span>{row.instructions}</span></div>,
      ...(showPrice ? [toman(Number(row.unit_price ?? 0))] : []), ...(action ? [action(row)] : [])],
  }))}/>
}
const statuses = ['UNPAID', 'PARTIALLY_PAID', 'PAID', 'REFUNDED', 'CANCELLED'] as const
const invoiceParam = (id: number) => ({ params: { path: { invoice_id: id } } })
function InvoiceCreateForm({ preset }: { preset: string | null }) {
  const cache = useQueryClient()
  const navigate = useNavigate()
  const defaults = useQuery({ queryKey: ['settings', 'invoice-defaults'], staleTime: 0, refetchOnMount: 'always',
    queryFn: ({ signal }) => result(api.GET('/api/v1/billing/invoice-defaults', { signal })) })
  if (!defaults.isFetchedAfterMount) return <Pending/>
  return <Load query={defaults}>{(values) => <ActionForm button="ایجاد صورتحساب" run={async (form) => {
    const row = await result(api.POST('/api/v1/billing/invoices', { body: { prescription_id: int(form, 'prescription'), consultation_fee: int(form, 'fee') } }))
    await cache.invalidateQueries({ queryKey: ['invoices'] }); navigate(`/admin/invoices/${row.id}`)
  }}><Field label="شناسهٔ نسخهٔ نهایی"><input name="prescription" required inputMode="numeric" defaultValue={preset || ''}/></Field>
    <Field label="هزینهٔ ویزیت (تومان)"><MoneyInput name="fee" required defaultValue={values.consultation_fee}/></Field>
  </ActionForm>}</Load>
}
export function Invoices({ patient = false }: { patient?: boolean }) {
  const [params] = useSearchParams()
  const preset = params.get('prescription')
  const [create, setCreate] = useState(Boolean(preset))
  const [offset, setOffset] = useState(0)
  const [status, setStatus] = useState('')
  const list = useQuery({ queryKey: ['invoices', status, offset], queryFn: ({ signal }) =>
    result(api.GET('/api/v1/billing/invoices', { signal, params: { query: { status: (status || undefined) as Schema<'PaymentStatus'> | undefined, limit: 20, offset } } })) })
  return <Page title={patient ? 'صورتحساب‌های من' : 'صورتحساب‌ها'} actions={!patient && <button className="btn" onClick={() => setCreate(true)}>صورتحساب جدید</button>}>
    <Panel><Field label="وضعیت پرداخت"><Select value={status} onChange={(value) => { setStatus(value); setOffset(0) }} placeholder="همه" options={[...statuses]}/></Field>
      <Load query={list}>{(rows) => <><Table headings={['شماره صورتحساب', 'تاریخ', 'مبلغ کل', 'مانده', 'وضعیت', 'جزئیات']} rows={rows.map((row) => ({
        key: row.id, cells: [<bdi>{row.invoice_number}</bdi>, date(row.created_at), toman(row.total), toman(row.balance), <Badge value={row.status}/>,
          <Link className="text-link" to={`/${patient ? 'patient' : 'admin'}/invoices/${row.id}`}>مشاهدهٔ صورتحساب</Link>],
      }))}/><Pagination offset={offset} size={20} last={rows.length < 20} onChange={setOffset}/></>}</Load></Panel>
    {create && !patient && <Dialog title="ایجاد صورتحساب از نسخه" close={() => setCreate(false)}>
      <InvoiceCreateForm preset={preset}/>
    </Dialog>}
  </Page>
}
const billingActions = { payment: 'ثبت پرداخت', refund: 'ثبت بازپرداخت', dispense: 'تأیید تحویل دارو', cancel: 'لغو صورتحساب' }
function PaymentFields({ invoice }: { invoice: Schema<'InvoiceResponse'> }) {
  const [discount, setDiscount] = useState(invoice.discount)
  const editable = invoice.payments.length === 0
  const balance = editable ? Math.max(0, invoice.total + invoice.discount - discount) : invoice.balance
  return <>
    {editable && <Field label="تخفیف (تومان)"><MoneyInput name="discount" defaultValue={invoice.discount} required
      onChange={(event) => setDiscount(numeric(event.currentTarget.value))}/></Field>}
    <Field label="مبلغ (تومان)"><MoneyInput key={balance} name="amount" defaultValue={balance} required/></Field>
  </>
}
export function InvoiceDetail({ patient = false }: { patient?: boolean }) {
  const id = Number(useParams().id)
  const role = useIdentity()?.role
  const cache = useQueryClient()
  const [action, setAction] = useState<keyof typeof billingActions>()
  const key = useRef<{ payload: string; key: string } | null>(null)
  const invoice = useQuery({ queryKey: ['invoice', id], queryFn: ({ signal }) => result(api.GET('/api/v1/billing/invoices/{invoice_id}', { ...invoiceParam(id), signal })) })
  const recordId = invoice.data?.patient_id
  const record = useQuery({ queryKey: ['record', recordId], enabled: Boolean(recordId && !patient), queryFn: ({ signal }) =>
    result(api.GET('/api/v1/patients/{record_id}', { signal, params: { path: { record_id: recordId! } } })) })
  function idempotency(payload: unknown) {
    const value = JSON.stringify(payload)
    if (key.current?.payload !== value) key.current = { payload: value, key: crypto.randomUUID() }
    return key.current.key
  }
  function select(next: keyof typeof billingActions) { key.current = null; setAction(next) }
  return <Page title="جزئیات صورتحساب"><Load query={invoice}>{(row) => <>
    <Panel><DocumentActions id={id} document="invoice"/><PrintLayout title="صورتحساب داروخانه">
      <dl className="details"><div><dt>شماره صورتحساب</dt><dd><bdi>{row.invoice_number}</bdi></dd></div><div><dt>تاریخ</dt><dd>{date(row.created_at)}</dd></div>
        {record.data && <div><dt>بیمار</dt><dd><Link to={`/admin/patients/${record.data.id}`}>{record.data.first_name} {record.data.last_name}</Link></dd></div>}
        <div><dt>شناسهٔ نسخه</dt><dd>{row.prescription_id === null ? '—' : patient ? number(row.prescription_id) : <Link to={`/admin/prescriptions/${row.prescription_id}`}>{number(row.prescription_id)}</Link>}</dd></div>
        <div><dt>وضعیت</dt><dd><Badge value={row.status}/></dd></div></dl>
      <Table headings={['دارو', 'تعداد', 'قیمت واحد', 'روش مصرف', 'جمع']} rows={row.items.map((item) => ({
        key: item.id, cells: [item.medication_name, number(item.quantity), toman(item.unit_price), item.instructions || '—', toman(item.line_total)],
      }))}/>
      <dl className="details totals">{[['هزینه ویزیت', row.consultation_fee], ['جمع دارو', row.medication_subtotal], ['تخفیف', row.discount], ['مبلغ نهایی', row.total],
        ['پرداخت‌شده', row.paid], ['ماندهٔ پرداخت', row.balance]].map(([caption, value]) => <div key={caption}><dt>{caption}</dt><dd>{toman(Number(value))}</dd></div>)}</dl>
    </PrintLayout></Panel>
    <Panel title="گردش پرداخت"><Table headings={['تاریخ', 'نوع', 'روش', 'مبلغ', 'مرجع']} rows={row.payments.map((entry) => ({
      key: entry.id, cells: [date(entry.created_at), label(entry.kind), label(entry.method), toman(entry.amount), entry.reference || '—'],
    }))}/>
      {!patient && <div className="actions billing-operations">
        {row.balance > 0 && !['REFUNDED', 'CANCELLED'].includes(row.status) && <button className="btn" onClick={() => select('payment')}>ثبت پرداخت</button>}
        {!row.dispensed_at && row.paid > 0 && role === 'SUPER_ADMIN' && <button className="btn secondary" onClick={() => select('refund')}>بازپرداخت</button>}
        {!row.dispensed_at && row.balance <= 0 && row.status !== 'CANCELLED' && <button className="btn secondary" onClick={() => select('dispense')}>تحویل دارو</button>}
        {!row.dispensed_at && row.status === 'UNPAID' && role !== 'RECEPTIONIST' && <button className="btn danger" onClick={() => select('cancel')}>لغو صورتحساب</button>}
      </div>}</Panel>
    {action && <Dialog title={billingActions[action]} close={() => setAction(undefined)}>
      <ActionForm button={billingActions[action]} run={async (form) => {
        const input = numeric(str(form, 'amount'))
        switch (action) {
          case 'payment': {
            const payload = { amount: input, discount: form.has('discount') ? int(form, 'discount') : undefined,
              method: str(form, 'method') as Schema<'PaymentMethod'>, reference: optional(form, 'reference') }
            await result(api.POST('/api/v1/billing/invoices/{invoice_id}/payments', { ...invoiceParam(id), body: { ...payload, idempotency_key: idempotency(payload) } })); break
          }
          case 'refund': {
            const payload = { amount: input, reason: str(form, 'reason') }
            await result(api.POST('/api/v1/billing/invoices/{invoice_id}/refund', { ...invoiceParam(id), body: { ...payload, idempotency_key: idempotency(payload) } })); break
          }
          case 'dispense': await result(api.POST('/api/v1/billing/invoices/{invoice_id}/dispense', invoiceParam(id))); break
          case 'cancel': await result(api.POST('/api/v1/billing/invoices/{invoice_id}/cancel', { ...invoiceParam(id), body: { reason: str(form, 'reason') } })); break
        }
        await Promise.all(['invoice', 'invoices', 'dashboard', 'medications'].map((name) => cache.invalidateQueries({ queryKey: [name] }))); setAction(undefined)
      }}>
        {action === 'payment' && <PaymentFields invoice={row}/>}
        {action === 'refund' && <Field label="مبلغ (تومان)"><MoneyInput name="amount" defaultValue={row.paid} required/></Field>}
        {action === 'payment' && <><Field label="روش پرداخت"><Select name="method" options={['CASH', 'POS', 'BANK_TRANSFER']}/></Field><Field label="شماره مرجع"><input name="reference" dir="ltr"/></Field></>}
        {(action === 'refund' || action === 'cancel') && <Field label="دلیل"><textarea name="reason" required/></Field>}
        {action === 'dispense' && <p>با تأیید تحویل، موجودی اقلام این صورتحساب کم می‌شود.</p>}
      </ActionForm></Dialog>}
  </>}</Load></Page>
}
