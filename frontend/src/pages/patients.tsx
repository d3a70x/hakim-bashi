import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { FilePlus2, Plus, UserRound } from 'lucide-react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api, result, type Schema } from '../lib/api'
import { date, label, mobile, number, patientSearch } from '../lib/format'
import { PatientDeletion } from '../components/patient-deletion'
import { useIdentity } from '../components/session'
import { ActionForm, Badge, DateField, dateValue, Dialog, Empty, Field, int, Load, optional, Page, Pagination, Panel, SearchBox, Select, str, Table, useDebounce } from '../components/ui'

const size = 20
const nameOf = (item: { first_name: string; last_name: string }) => `${item.first_name} ${item.last_name}`
const patientId = (id: number) => ({ params: { path: { record_id: id } } })
export function Records() {
  const canDelete = useIdentity()?.role === 'SUPER_ADMIN'
  const [deleting, setDeleting] = useState<Schema<'PatientRecordResponse'>>()
  const [deleted, setDeleted] = useState(false)
  const [search, setSearch] = useState('')
  const [offset, setOffset] = useState(0)
  const [archived, setArchived] = useState(false)
  const [sort, setSort] = useState('newest')
  const delayed = useDebounce(search)
  const query = useQuery({ queryKey: ['records', delayed, offset, archived], queryFn: ({ signal }) =>
    result(api.GET('/api/v1/patients', { signal, params: { query: { search: delayed ? patientSearch(delayed) : undefined, offset, limit: size, archived } } })) })
  return <Page title="لیست بیماران" summary="پرونده‌های پزشکی مطب" actions={<Link className="btn" to="/admin/patients/new"><Plus size={18}/> تشکیل پرونده</Link>}>
    {deleted && <p className="notice good" role="status">پرونده و اطلاعات مرتبط به‌صورت دائمی حذف شد.</p>}
    <Panel><div className="actions filters"><SearchBox value={search} onChange={(value) => { setSearch(value); setOffset(0) }} placeholder="نام، تلفن همراه یا شماره پرونده"/>
      <Field label="وضعیت پرونده"><Select value={archived ? 'archived' : 'active'} options={[{ value: 'active', title: 'فعال' }, { value: 'archived', title: 'بایگانی' }]} onChange={(value) => { setArchived(value === 'archived'); setOffset(0) }}/></Field>
      <Field label="مرتب‌سازی این صفحه"><Select value={sort} onChange={setSort} options={[{ value: 'newest', title: 'پیش‌فرض مطب' }, { value: 'name', title: 'نام بیمار' }]}/></Field></div>
      <Load query={query}>{(data) => <><Table headings={['بیمار', 'شماره پرونده', 'شماره همراه', 'سن', 'تاریخ ثبت', 'عملیات']} rows={(sort === 'name' ? [...data.items].sort((a, b) => nameOf(a).localeCompare(nameOf(b), 'fa')) : data.items).map((row) => ({
        key: row.id, cells: [<strong>{nameOf(row)}</strong>, <bdi>{row.record_number}</bdi>, <bdi>{row.mobile ?? '—'}</bdi>, row.age == null ? '—' : number(row.age), date(row.created_at),
          <div className="row-actions"><Link className="text-link" to={`/admin/patients/${row.id}`}>مشاهدهٔ پرونده</Link>
            {canDelete && <button className="text-link danger-text" onClick={() => { setDeleted(false); setDeleting(row) }}>حذف دائمی</button>}
          </div>],
      }))}/><Pagination offset={offset} size={size} last={offset + size >= data.total} onChange={setOffset}/></>}</Load>
    </Panel>
    {deleting && <PatientDeletion target={{ kind: 'record', id: deleting.id, name: nameOf(deleting) }}
      close={() => setDeleting(undefined)} deleted={() => {
        if (offset > 0 && query.data?.items.length === 1) setOffset(Math.max(0, offset - size))
        setDeleting(undefined); setDeleted(true)
      }}/>}
  </Page>
}
function RecordFields({ row }: { row?: Schema<'PatientRecordResponse'> }) {
  return <div className="form-grid">
    <Field label="نام"><input name="first_name" defaultValue={row?.first_name} required maxLength={100}/></Field>
    <Field label="نام خانوادگی"><input name="last_name" defaultValue={row?.last_name} required maxLength={100}/></Field>
    <Field label="شماره تلفن همراه"><input name="mobile" dir="ltr" inputMode="tel" defaultValue={row?.mobile ?? ''}/></Field>
    <Field label="وضعیت تأهل"><Select name="marital_status" options={['unspecified', 'single', 'married']} value={row?.marital_status ?? 'unspecified'}/></Field>
    <DateField caption="تاریخ تولد شمسی" name="birth_date" initial={row?.birth_date}/>
    <Field label="نام معرف"><input name="referrer_name" defaultValue={row?.referrer_name ?? ''} maxLength={200}/></Field>
    <Field label="سن"><input readOnly value={row?.age == null ? 'محاسبه پس از ثبت' : number(row.age)}/></Field>
    <Field label="شماره پرونده"><input readOnly dir={row ? 'ltr' : 'rtl'} value={row?.record_number ?? 'اختصاص پس از ثبت'}/></Field>
  </div>
}
function recordBody(form: FormData): Schema<'PatientRecordWrite'> {
  return { first_name: str(form, 'first_name'), last_name: str(form, 'last_name'),
    mobile: str(form, 'mobile') ? mobile(str(form, 'mobile')) : null,
    birth_date: dateValue(form, 'birth_date'), marital_status: optional(form, 'marital_status'), referrer_name: optional(form, 'referrer_name') }
}
export function NewRecord() {
  const cache = useQueryClient()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const role = useIdentity()?.role
  const canExamine = role === 'SUPER_ADMIN' || role === 'DOCTOR'
  const [search, setSearch] = useState('')
  const delayed = useDebounce(search)
  const lookup = useQuery({ queryKey: ['records', 'duplicate', delayed], enabled: Boolean(delayed), queryFn: ({ signal }) =>
    result(api.GET('/api/v1/patients', { signal, params: { query: { search: patientSearch(delayed), limit: 6 } } })) })
  return <Page title="تشکیل پرونده پزشکی"><div className="split-layout"><Panel title="مشخصات بیمار">
    <ActionForm button="ثبت پرونده" warnUnsaved extraAction={canExamine ? { label: 'ثبت و شروع معاینه', value: 'examination' } : undefined} run={async (form) => {
      const row = await result(api.POST('/api/v1/patients', { body: recordBody(form) }))
      await cache.invalidateQueries({ queryKey: ['records'] })
      if (form.get('next') === 'examination') navigate(`/admin/patients/${row.id}/examinations/new`)
      else if (params.get('from') === 'booking') navigate(`/admin/calendar?patient=${row.id}`)
      else navigate(`/admin/patients/${row.id}`)
    }}><RecordFields/></ActionForm></Panel>
    <Panel title="جست‌وجوی پروندهٔ موجود"><SearchBox value={search} onChange={setSearch} placeholder="نام یا شماره بیمار"/>
      {delayed && <Load query={lookup}>{({ items }) => items.length ? <ul className="simple-list">{items.map((item) => <li key={item.id}><Link to={`/admin/patients/${item.id}`}>{nameOf(item)} · <bdi>{item.record_number}</bdi></Link></li>)}</ul> : <Empty/>}</Load>}
    </Panel></div></Page>
}
const profileTabs = [
  ['profile', 'اطلاعات فردی'], ['visits', 'سوابق مراجعات'], ['exams', 'شرح حال و معاینات'], ['prescriptions', 'نسخه‌ها'],
  ['appointments', 'مشاوره‌ها'], ['invoices', 'صورتحساب‌ها'], ['notes', 'یادداشت‌های پزشک'],
]
export function RecordProfile() {
  const id = Number(useParams().id)
  const role = useIdentity()?.role
  const canManageAccount = role !== 'DOCTOR'
  const clinical = role === 'DOCTOR' || role === 'SUPER_ADMIN'
  const [params, setParams] = useSearchParams()
  const requestedTab = params.get('tab') || 'profile'
  const tab = !clinical && ['exams', 'visits', 'prescriptions', 'notes'].includes(requestedTab) ? 'profile' : requestedTab
  const [modal, setModal] = useState<'edit' | 'archive' | 'link' | null>(null)
  const cache = useQueryClient()
  const row = useQuery({ queryKey: ['record', id], queryFn: ({ signal }) => result(api.GET('/api/v1/patients/{record_id}', { ...patientId(id), signal })) })
  const exams = useQuery({ queryKey: ['exams', id], enabled: ['visits', 'exams', 'prescriptions', 'notes'].includes(tab), queryFn: ({ signal }) =>
    result(api.GET('/api/v1/examinations', { signal, params: { query: { patient_id: id } } })) })
  const appointments = useQuery({ queryKey: ['appointments', 'profile', id], enabled: tab === 'appointments', queryFn: async ({ signal }) => {
    const rows: Schema<'AppointmentResponse'>[] = []
    for (let offset = 0; ; offset += 100) {
      const page = await result(api.GET('/api/v1/appointments', { signal, params: { query: { limit: 100, offset } } }))
      rows.push(...page.items.filter((item) => item.patient_id === id))
      if (offset + page.items.length >= page.total || !page.items.length) return rows
    }
  } })
  const invoices = useQuery({ queryKey: ['invoices', 'profile', id], enabled: tab === 'invoices', queryFn: async ({ signal }) => {
    const rows: Schema<'InvoiceResponse'>[] = []
    for (let offset = 0; ; offset += 100) {
      const page = await result(api.GET('/api/v1/billing/invoices', { signal, params: { query: { limit: 100, offset } } }))
      rows.push(...page.filter((item) => item.patient_id === id))
      if (page.length < 100) return rows
    }
  } })
  const approved = useQuery({ queryKey: ['accounts', 'approved'], enabled: modal === 'link', queryFn: ({ signal }) =>
    result(api.GET('/api/v1/patients/accounts', { signal, params: { query: { status: 'APPROVED', limit: 100 } } })) })
  const refresh = async () => { await Promise.all([cache.invalidateQueries({ queryKey: ['record', id] }), cache.invalidateQueries({ queryKey: ['records'] }), cache.invalidateQueries({ queryKey: ['accounts'] })]); setModal(null) }
  return <Page title="پروندهٔ بیمار"><Load query={row}>{(data) => <>
    <Panel className="profile-hero"><div className="profile-title"><span className="avatar"><UserRound size={25}/></span><div><h2>{nameOf(data)}</h2><bdi>{data.record_number}</bdi></div></div>
      <div className="actions">{clinical && !data.archived_at && <Link className="btn" to={`/admin/patients/${id}/examinations/new`}><FilePlus2 size={17}/> معاینه جدید</Link>}
        {!data.archived_at && <Link className="btn secondary" to={`/admin/calendar?patient=${id}`}>رزرو مشاوره</Link>}
        {(!data.archived_at || role === 'SUPER_ADMIN') && <button className="btn secondary" onClick={() => setModal('edit')}>ویرایش اطلاعات</button>}</div></Panel>
    <nav className="tabs" aria-label="بخش‌های پرونده">{profileTabs.filter(([key]) => clinical || !['notes', 'prescriptions', 'visits', 'exams'].includes(key)).map(([key, title]) =>
      <button key={key} className={tab === key ? 'active' : ''} onClick={() => setParams({ tab: key })}>{title}</button>)}</nav>
    {tab === 'profile' && <Panel title="مشخصات فردی"><dl className="details">
      <div><dt>تلفن همراه</dt><dd><bdi>{data.mobile || '—'}</bdi></dd></div><div><dt>سن</dt><dd>{data.age == null ? '—' : number(data.age)}</dd></div>
      <div><dt>تاریخ تولد</dt><dd>{date(data.birth_date)}</dd></div><div><dt>وضعیت تأهل</dt><dd>{label(data.marital_status)}</dd></div>
      <div><dt>نام معرف</dt><dd>{data.referrer_name || '—'}</dd></div><div><dt>حساب بیمار</dt><dd>{data.account_id ? 'متصل' : 'بدون اتصال'}</dd></div></dl>
      {canManageAccount && !data.archived_at && <div className="actions">{!data.account_id && <button className="btn secondary" onClick={() => setModal('link')}>اتصال به حساب تأییدشده</button>}<button className="btn danger" onClick={() => setModal('archive')}>بایگانی پرونده</button></div>}</Panel>}
    {['visits', 'exams', 'prescriptions', 'notes'].includes(tab) && <Panel title={profileTabs.find(([key]) => key === tab)?.[1]}>
      {tab === 'prescriptions' && <p className="muted">نسخه‌های تازه را از صفحهٔ معاینه ایجاد کنید. شمارهٔ یک نسخهٔ موجود را در صفحهٔ معاینات وارد کنید.</p>}
      <Load query={exams}>{(data) => <Table headings={['زمان', 'نوع مراجعه', 'وضعیت', tab === 'notes' ? 'یادداشت خصوصی' : 'معاینه']} rows={data.map((exam) => ({
        key: exam.id, cells: [date(exam.visit_at), label(exam.visit_type), <Badge value={exam.status}/>, tab === 'notes' ? exam.private_notes || '—' : <Link to={`/admin/examinations/${exam.id}`}>مشاهدهٔ معاینه</Link>],
      }))}/>}</Load>
    </Panel>}
    {tab === 'appointments' && <Panel title="مشاوره‌ها"><Load query={appointments}>{(data) => <Table headings={['تاریخ', 'پزشک', 'نوع', 'وضعیت']} rows={data.map((item) => ({ key: item.id, cells: [date(item.starts_at), item.doctor_name, label(item.visit_type), <Badge value={item.status}/>] }))}/>}</Load></Panel>}
    {tab === 'invoices' && <Panel title="صورتحساب‌ها"><Load query={invoices}>{(data) => <Table headings={['شماره صورتحساب', 'تاریخ', 'وضعیت']} rows={data.map((item) => ({ key: item.id, cells: [<Link to={`/admin/invoices/${item.id}`}><bdi>{item.invoice_number}</bdi></Link>, date(item.created_at), <Badge value={item.status}/>] }))}/>}</Load></Panel>}
    {modal === 'edit' && <Dialog title="ویرایش پرونده" close={() => setModal(null)}><ActionForm run={async (form) => { await result(api.PUT('/api/v1/patients/{record_id}', { ...patientId(id), body: recordBody(form) })); await refresh() }}><RecordFields row={data}/></ActionForm></Dialog>}
    {modal === 'archive' && <Dialog title="بایگانی پرونده" close={() => setModal(null)}><p>آیا این پرونده بایگانی شود؟</p><ActionForm button="تأیید بایگانی" run={async () => { await result(api.DELETE('/api/v1/patients/{record_id}', patientId(id))); await refresh() }}/></Dialog>}
    {modal === 'link' && <Dialog title="اتصال پرونده به حساب بیمار" close={() => setModal(null)}><Load query={approved}>{(accounts) => {
      const available = accounts.filter((account) => !account.record_id)
      return available.length ? <ActionForm button="اتصال حساب" run={async (form) => {
        await result(api.POST('/api/v1/patients/{record_id}/link-account', { ...patientId(id), body: { account_id: int(form, 'account') } })); await refresh()
      }}><Field label="حساب بیمار"><Select name="account" required placeholder="انتخاب حساب" options={available.map((account) => ({ value: String(account.id), title: nameOf(account) + ' · ' + account.mobile }))}/></Field></ActionForm> : <Empty text="حساب تأییدشده و بدون پرونده پیدا نشد."/>
    }}</Load></Dialog>}
  </>}</Load></Page>
}
