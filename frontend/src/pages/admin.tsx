import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowDownLeft, CalendarDays, ClipboardPlus, Clock3, Package, UserRound, Users, Wallet } from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'
import { api, result, type Schema } from '../lib/api'
import { addDays, date, label, mobile, number, time, today, toman, patientSearch } from '../lib/format'
import { PatientDeletion } from '../components/patient-deletion'
import { useIdentity } from '../components/session'
import { ActionForm, Badge, Dialog, Empty, Field, int, Load, MoneyInput, optional, Page, Pagination, Panel, SearchBox, Select, str, Table, useDebounce } from '../components/ui'

const dashboardMetrics = [
  ['today_appointments', 'مشاوره‌های امروز', CalendarDays],
  ['upcoming_appointments', 'مشاوره‌های آینده', Clock3],
  ['total_patients', 'تعداد بیماران', Users],
  ['pending_registrations', 'درخواست‌های عضویت', UserRound],
  ['completed_visits_today', 'مراجعات تکمیل‌شده', ClipboardPlus],
  ['cancelled_appointments_today', 'مشاوره‌های لغوشده', CalendarDays],
  ['low_stock_medications', 'داروهای کم‌موجودی', Package],
  ['payments_received_today', 'دریافتی امروز', Wallet],
] as const
export function AdminDashboard() {
  const role = useIdentity()?.role
  const allowed = role !== 'RECEPTIONIST'
  const day = today()
  const dashboard = useQuery({ queryKey: ['dashboard'], enabled: allowed, queryFn: ({ signal }) => result(api.GET('/api/v1/admin/dashboard', { signal })) })
  const schedule = useQuery({ queryKey: ['appointments', 'dashboard', day], queryFn: ({ signal }) => result(api.GET('/api/v1/appointments', {
    signal, params: { query: { start: day, end: addDays(day, 8), calendar: 'gregorian', limit: 50 } },
  })) })
  const records = useQuery({ queryKey: ['records', 'dashboard'], queryFn: ({ signal }) => result(api.GET('/api/v1/patients', { signal, params: { query: { limit: 5 } } })) })
  return <Page title="داشبورد مطب" summary="مرور مشاوره‌ها و کارهای امروز" actions={role !== 'DOCTOR' && <Link className="btn" to="/admin/patients/new"><ClipboardPlus size={18}/> تشکیل پرونده</Link>}>
    <section className="dashboard-hero"><div><p>{date(day)}</p><h2>مدیریت مطب حکیم باشی</h2><Link to="/admin/calendar" className="btn hero-btn">مشاهدهٔ تقویم <ArrowDownLeft size={17}/></Link></div><CalendarDays className="hero-art" strokeWidth={0.75} aria-hidden="true"/></section>
    {allowed && <Load query={dashboard}>{(data) => <div className="metric-grid">{dashboardMetrics.map(([key, title, Icon]) =>
      <article className="panel metric" key={key}><span className="metric-icon"><Icon size={20}/></span><div><p>{title}</p><strong>{key === 'payments_received_today' ? toman(data[key]) : number(data[key])}</strong>
      {key === 'pending_registrations' && role === 'SUPER_ADMIN' && <Link className="text-link" to="/admin/users/pending">بررسی درخواست‌ها</Link>}</div></article>)}</div>}</Load>}
    <div className="split-layout"><Panel title="برنامهٔ امروز" actions={<Link className="text-link" to="/admin/calendar">تقویم</Link>}><Load query={schedule}>{({ items }) => {
      const current = items.filter((item) => today(new Date(item.starts_at)) === day)
      return current.length ? <ul className="timeline">{current.map((item) => <li key={item.id}><time>{time(item.starts_at)}</time><div><strong>{item.patient_name}</strong><small>{item.doctor_name} · {label(item.visit_type)}</small></div><Badge value={item.status}/></li>)}</ul> : <Empty text="مشاوره‌ای برای امروز ثبت نشده است."/>
    }}</Load></Panel>
    <Panel title="پرونده‌های اخیر"><Load query={records}>{({ items }) => items.length ? <ul className="simple-list">{items.map((item) => <li key={item.id}><Link to={`/admin/patients/${item.id}`}>{item.first_name} {item.last_name}</Link><span>{date(item.created_at)}</span></li>)}</ul> : <Empty/>}</Load></Panel></div>
    <Panel title="مشاوره‌های پیش رو"><Load query={schedule}>{({ items }) => <Table headings={['بیمار', 'پزشک', 'تاریخ', 'ساعت', 'وضعیت']} rows={items.filter((item) => Date.parse(item.starts_at) > Date.now()).slice(0, 10).map((item) => ({ key: item.id, cells: [item.patient_name, item.doctor_name, date(item.starts_at), time(item.starts_at), <Badge value={item.status}/>] }))}/>}</Load></Panel>
  </Page>
}
const accountStatuses = ['PENDING', 'APPROVED', 'REJECTED', 'SUSPENDED'] as const
type AccountStatus = Schema<'AccountStatus'>
type AccountAction = 'approve' | 'reject' | 'suspend' | 'reactivate'
const accountAction = { approve: 'تأیید عضویت', reject: 'رد درخواست', suspend: 'مسدودسازی', reactivate: 'رفع مسدودیت' }
export function Accounts() {
  const canDelete = useIdentity()?.role === 'SUPER_ADMIN'
  const [deleting, setDeleting] = useState<Schema<'AccountResponse'>>()
  const [deleted, setDeleted] = useState(false)
  const location = useLocation()
  const cache = useQueryClient()
  const [filter, setFilter] = useState<AccountStatus | ''>(location.pathname.endsWith('/pending') ? 'PENDING' : '')
  const [offset, setOffset] = useState(0)
  const [search, setSearch] = useState('')
  const [selected, setSelected] = useState<Schema<'AccountResponse'> | null>(null)
  const [action, setAction] = useState<AccountAction | 'history' | 'link' | 'profile' | null>(null)
  const delayed = useDebounce(search)
  const list = useQuery({ queryKey: ['accounts', filter, delayed, offset], queryFn: ({ signal }) => result(api.GET('/api/v1/patients/accounts', {
    signal, params: { query: { status: filter || undefined, search: delayed ? patientSearch(delayed) : undefined, limit: 20, offset } },
  })) })
  const count = useQuery({ queryKey: ['accounts', 'counts'], queryFn: async ({ signal }) => {
    const all: Partial<Record<AccountStatus, number>> = {}
    for (let offset = 0; ; offset += 100) {
      const rows = await result(api.GET('/api/v1/patients/accounts', { signal, params: { query: { limit: 100, offset } } }))
      for (const row of rows) { const status = row.status as AccountStatus; all[status] = (all[status] || 0) + 1 }
      if (rows.length < 100) return all
    }
  } })
  const history = useQuery({ queryKey: ['accounts', 'history', selected?.id], enabled: Boolean(selected && action === 'history'), queryFn: ({ signal }) =>
    result(api.GET('/api/v1/patients/accounts/{account_id}/history', { signal, params: { path: { account_id: selected!.id } } })) })
  function choose(row: Schema<'AccountResponse'>, next: typeof action) { setSelected(row); setAction(next) }
  async function done() { await Promise.all([cache.invalidateQueries({ queryKey: ['accounts'] }), cache.invalidateQueries({ queryKey: ['dashboard'] }), cache.invalidateQueries({ queryKey: ['records'] })]); setSelected(null) }
  return <Page title="مدیریت کاربران" summary="بررسی درخواست‌های عضویت و وضعیت حساب بیماران">
    {deleted && <p className="notice good" role="status">حساب کاربر و اطلاعات مرتبط به‌صورت دائمی حذف شد.</p>}
    <div className="metric-grid">{accountStatuses.map((status) => <button className="panel metric metric-button" key={status} onClick={() => { setFilter(status); setOffset(0) }}><span className="metric-icon"><Users size={20}/></span><div><p>{label(status)}</p><strong>{count.data ? number(count.data[status] ?? 0) : '—'}</strong></div></button>)}</div>
    <Panel><div className="tabs">{(['', ...accountStatuses] as const).map((value) => <button className={value === filter ? 'active' : ''} key={value} onClick={() => { setFilter(value); setOffset(0) }}>{value ? label(value) : 'همه کاربران'}</button>)}</div>
    <SearchBox value={search} onChange={(value) => { setSearch(value); setOffset(0) }} placeholder="نام یا شماره همراه"/>
    <Load query={list}>{(items) => <><Table headings={['بیمار', 'تلفن همراه', 'ثبت‌نام', 'شماره پرونده', 'معرف', 'وضعیت', 'عملیات']} rows={items.map((row) => ({
      key: row.id, cells: [`${row.first_name} ${row.last_name}`, <bdi>{row.mobile}</bdi>, date(row.created_at), row.record_id ? <Link to={`/admin/patients/${row.record_id}`}><bdi>{row.record_number}</bdi></Link> : '—', row.referrer_name || '—', <Badge value={row.status}/>,
        <div className="row-actions">
          <button className="text-link" onClick={() => choose(row, 'profile')}>ویرایش مشخصات</button>
          {row.status === 'PENDING' && <><button className="text-link" onClick={() => choose(row, 'approve')}>تأیید عضویت</button><button className="text-link danger-text" onClick={() => choose(row, 'reject')}>رد درخواست</button></>}
          {row.status === 'APPROVED' && <><button className="text-link" onClick={() => choose(row, 'suspend')}>مسدودسازی</button>{!row.record_id && <button className="text-link" onClick={() => choose(row, 'link')}>اتصال پرونده</button>}</>}
          {['SUSPENDED', 'REJECTED'].includes(row.status) && <button className="text-link" onClick={() => choose(row, 'reactivate')}>رفع مسدودیت</button>}
          {row.record_id && <Link className="text-link" to={`/admin/patients/${row.record_id}`}>ویرایش پرونده</Link>}
          <button className="text-link" onClick={() => choose(row, 'history')}>تاریخچه</button>
          {canDelete && <button className="text-link danger-text" onClick={() => { setDeleted(false); setDeleting(row) }}>حذف دائمی</button>}
        </div>],
    }))}/><Pagination offset={offset} size={20} last={items.length < 20} onChange={setOffset}/></>}</Load></Panel>
    {deleting && <PatientDeletion target={{ kind: 'account', id: deleting.id, name: `${deleting.first_name} ${deleting.last_name}` }}
      close={() => setDeleting(undefined)} deleted={() => {
        if (offset > 0 && list.data?.length === 1) setOffset(Math.max(0, offset - 20))
        setDeleting(undefined); setDeleted(true)
      }}/>}
    {selected && action && <Dialog title={action === 'profile' ? 'ویرایش مشخصات کاربر' : action === 'history' ? 'تاریخچهٔ وضعیت' : action === 'link' ? 'اتصال به پرونده' : accountAction[action]} close={() => setSelected(null)}>
      <p>{selected.first_name} {selected.last_name}</p>
      {action === 'profile' ? <ActionForm button="ذخیرهٔ مشخصات" run={async (form) => {
        await result(api.PATCH('/api/v1/patients/accounts/{account_id}/profile', { params: { path: { account_id: selected.id } }, body: {
          first_name: str(form, 'first_name'), last_name: str(form, 'last_name'),
          marital_status: optional(form, 'marital_status'), referrer_name: optional(form, 'referrer_name'),
        } }))
        await done()
      }}><Field label="نام"><input name="first_name" defaultValue={selected.first_name} required maxLength={100}/></Field>
        <Field label="نام خانوادگی"><input name="last_name" defaultValue={selected.last_name} required maxLength={100}/></Field>
        <Field label="وضعیت تأهل"><Select name="marital_status" value={selected.marital_status ?? ''} placeholder="مشخص نشده" options={[{ value: 'single', title: 'مجرد' }, { value: 'married', title: 'متأهل' }]}/></Field>
        <Field label="معرف"><input name="referrer_name" defaultValue={selected.referrer_name ?? ''} maxLength={200}/></Field></ActionForm>
        : action === 'history' ? <Load query={history}>{(rows) => <Table headings={['تاریخ', 'وضعیت قبلی', 'وضعیت جدید', 'دلیل']} rows={rows.map((event, index) => ({ key: index, cells: [date(event.created_at), label(event.old_status), <Badge value={event.new_status}/>, event.reason || '—'] }))}/>}</Load>
        : action === 'link' ? <ActionForm button="اتصال پرونده" run={async (form) => {
          await result(api.POST('/api/v1/patients/{record_id}/link-account', { params: { path: { record_id: int(form, 'record') } }, body: { account_id: selected.id } })); await done()
        }}><Field label="شناسهٔ پرونده"><input name="record" required inputMode="numeric"/></Field><Link to="/admin/patients">جست‌وجوی پرونده</Link></ActionForm>
        : <ActionForm button={accountAction[action]} run={async (form) => {
          const options = { params: { path: { account_id: selected.id } }, body: { reason: optional(form, 'reason') } }
          const paths = { approve: '/api/v1/patients/accounts/{account_id}/approve', reject: '/api/v1/patients/accounts/{account_id}/reject',
            suspend: '/api/v1/patients/accounts/{account_id}/suspend', reactivate: '/api/v1/patients/accounts/{account_id}/reactivate' } as const
          await result(api.POST(paths[action], options)); await done()
        }}><Field label={action === 'reject' ? 'دلیل رد درخواست' : 'توضیحات'}><textarea name="reason" maxLength={500} required={action === 'reject'}/></Field></ActionForm>}
    </Dialog>}
  </Page>
}

export function ClinicSettings() {
  const identity = useIdentity()
  const cache = useQueryClient()
  const settings = useQuery({ queryKey: ['settings'], queryFn: ({ signal }) => result(api.GET('/api/v1/admin/settings', { signal })) })
  const canEdit = identity?.role === 'SUPER_ADMIN' || identity?.role === 'DOCTOR'
  return <Page title="تنظیمات مطب"><div className="actions settings-links"><Link className="btn secondary" to="/admin/schedule">برنامه کاری و تعطیلات</Link><Link className="btn secondary" to="/admin/settings/temperaments">مزاج‌ها و پرهیزات</Link><Link className="btn secondary" to="/admin/settings/medical-problems">مشکلات خاص</Link>
    {canEdit && <><Link className="btn secondary" to="/admin/settings/clinical-options/HISTORY">سوابق بیماری</Link><Link className="btn secondary" to="/admin/settings/clinical-options/SYMPTOM">علائم بیماری</Link><Link className="btn secondary" to="/admin/settings/clinical-options/GROUP">گروه‌های توصیه</Link></>}
    {canEdit && <Link className="btn secondary" to="/admin/settings/staff">کارکنان و نقش‌ها</Link>}</div>
    <Panel title="اطلاعات و سیاست‌های مطب"><Load query={settings}>{(row) => canEdit ? <ActionForm warnUnsaved success="تنظیمات ذخیره شد." run={async (form) => {
      if (!confirm('تنظیمات جدید مطب ذخیره شود؟')) return
      await result(api.PATCH('/api/v1/admin/settings', { body: {
        clinic_name: str(form, 'clinic_name'), phone: optional(form, 'phone'), address: optional(form, 'address'),
        appointment_duration_minutes: int(form, 'duration'), cancellation_hours: int(form, 'cancel'), rescheduling_hours: int(form, 'reschedule'),
        consultation_fee: int(form, 'fee'), sms_enabled: form.has('sms'), sms_reminder_hours: int(form, 'reminder'),
        document_paper_size: str(form, 'paper') as 'A4' | 'A5',
      } })); await cache.invalidateQueries({ queryKey: ['settings'] })
    }}><div className="form-grid">
      <Field label="نام مطب"><input name="clinic_name" defaultValue={row.clinic_name} required/></Field>
      <Field label="تلفن مطب"><input name="phone" dir="ltr" defaultValue={row.phone || ''}/></Field>
      <Field label="نشانی"><input name="address" defaultValue={row.address || ''}/></Field>
      <Field label="مدت مشاوره (دقیقه)"><input name="duration" inputMode="numeric" defaultValue={row.appointment_duration_minutes} required/></Field>
      <Field label="مهلت لغو (ساعت)"><input name="cancel" inputMode="numeric" defaultValue={row.cancellation_hours} required/></Field>
      <Field label="مهلت جابه‌جایی (ساعت)"><input name="reschedule" inputMode="numeric" defaultValue={row.rescheduling_hours} required/></Field>
      <Field label="هزینه مشاوره (تومان)"><MoneyInput name="fee" defaultValue={row.consultation_fee} required/></Field>
      <Field label="یادآوری پیش از مشاوره (ساعت)"><input name="reminder" inputMode="numeric" defaultValue={row.sms_reminder_hours} required/></Field>
      <Field label="اندازهٔ چاپ"><Select name="paper" value={row.document_paper_size} options={['A4', 'A5']}/></Field>
      <label className="check"><input name="sms" type="checkbox" defaultChecked={row.sms_enabled}/> ارسال پیامک فعال باشد</label>
    </div></ActionForm> : <dl className="details"><div><dt>نام مطب</dt><dd>{row.clinic_name}</dd></div><div><dt>هزینهٔ مشاوره</dt><dd>{toman(row.consultation_fee)}</dd></div><div><dt>تلفن مطب</dt><dd><bdi>{row.phone || '—'}</bdi></dd></div></dl>}</Load></Panel>
  </Page>
}
export function Staff() {
  const cache = useQueryClient()
  const list = useQuery({ queryKey: ['staff'], queryFn: ({ signal }) => result(api.GET('/api/v1/admin/staff', { signal })) })
  return <Page title="کارکنان و نقش‌ها"><Panel title="افزودن کارمند"><ActionForm button="ثبت کارمند" success="کارمند ثبت شد." run={async (form) => {
    await result(api.POST('/api/v1/admin/staff', { body: {
      username: str(form, 'username'), first_name: str(form, 'first_name'), last_name: str(form, 'last_name'),
      role: str(form, 'role') as Schema<'StaffCreate'>['role'], password: String(form.get('password')),
      mobile: str(form, 'mobile') ? mobile(str(form, 'mobile')) : null,
    } })); await cache.invalidateQueries({ queryKey: ['staff'] })
  }}><div className="form-grid">
    <Field label="نام"><input name="first_name" required/></Field><Field label="نام خانوادگی"><input name="last_name" required/></Field>
    <Field label="نام کاربری"><input name="username" required dir="ltr" autoComplete="off"/></Field>
    <Field label="تلفن همراه"><input name="mobile" inputMode="tel" dir="ltr"/></Field>
    <Field label="رمز عبور"><input name="password" type="password" minLength={12} required dir="ltr" autoComplete="new-password"/></Field>
    <Field label="نقش"><Select name="role" options={['DOCTOR', 'RECEPTIONIST']}/></Field>
  </div></ActionForm></Panel>
  <Panel title="کارکنان مطب"><Load query={list}>{(rows) => <Table headings={['نام', 'نام کاربری', 'نقش', 'وضعیت']} rows={rows.map((row) => ({ key: row.id, cells: [`${row.first_name} ${row.last_name}`, <bdi>{row.username}</bdi>, label(row.role), <Badge value={row.active ? 'فعال' : 'غیرفعال'}/>] }))}/>}</Load></Panel></Page>
}
