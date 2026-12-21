import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { CalendarDays, ClipboardList, FileText, HeartPulse, UserRound } from 'lucide-react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, result, session, type Schema } from '../lib/api'
import { ascii, date, label, mobile, number, time } from '../lib/format'
import { PrintLayout } from '../components/layout'
import { ActionForm, Badge, Empty, Field, Load, optional, Page, Panel, Select, str } from '../components/ui'
import { DocumentActions, PrescriptionItems } from './billing'

const profileApi = ({ signal }: { signal: AbortSignal }) => result(api.GET('/api/v1/patients/me/profile', { signal }))
const visitsApi = ({ signal }: { signal: AbortSignal }) => result(api.GET('/api/v1/examinations/me', { signal }))
const prescriptionsApi = ({ signal }: { signal: AbortSignal }) => result(api.GET('/api/v1/prescriptions/me', { signal }))
export function PatientDashboard() {
  const profile = useQuery({ queryKey: ['patient', 'profile'], queryFn: profileApi })
  const appointments = useQuery({ queryKey: ['appointments', 'patient-dashboard'], queryFn: ({ signal }) =>
    result(api.GET('/api/v1/appointments', { signal, params: { query: { limit: 50 } } })) })
  const visits = useQuery({ queryKey: ['patient', 'visits'], queryFn: visitsApi })
  const prescriptions = useQuery({ queryKey: ['patient', 'prescriptions'], queryFn: prescriptionsApi })
  return <Page title={profile.data ? `سلام، ${profile.data.first_name}` : 'خانهٔ بیمار'} summary="نوبت‌ها، نسخه‌ها و سوابق پزشکی شما">
    <section className="dashboard-hero patient-hero"><div><p>مطب طب سنتی حکیم باشی</p><h2>رزرو نوبت مراجعه</h2><Link to="/patient/appointments/book" className="btn hero-btn"><CalendarDays size={18}/> انتخاب تاریخ و ساعت</Link></div><CalendarDays className="hero-art" strokeWidth={0.75} aria-hidden="true"/></section>
    <div className="quick-grid">{[['نوبت‌های من', '/patient/appointments', CalendarDays], ['سوابق ویزیت', '/patient/visits', HeartPulse],
      ['نسخه‌های من', '/patient/prescriptions', FileText], ['توصیه‌های پزشک', '/patient/recommendations', ClipboardList],
    ].map(([title, link, Icon]) => {
      const Graphic = Icon as typeof CalendarDays
      return <Link key={String(link)} to={String(link)} className="panel quick-link"><span className="metric-icon"><Graphic size={22}/></span>{String(title)}</Link>
    })}</div>
    <div className="split-layout"><Panel title="نوبت بعدی"><Load query={appointments}>{({ items }) => {
      const next = items.filter((item) => ['PENDING', 'CONFIRMED', 'CHECKED_IN'].includes(item.status) && Date.parse(item.starts_at) > Date.now()).sort((a, b) => Date.parse(a.starts_at) - Date.parse(b.starts_at))[0]
      return next ? <><p><strong>{date(next.starts_at)} · {time(next.starts_at)}</strong></p><p>{next.doctor_name} · {label(next.visit_type)}</p><Badge value={next.status}/></> : <Empty text="نوبت آینده‌ای ندارید."/>
    }}</Load></Panel>
    <Panel title="آخرین ویزیت"><Load query={visits}>{(rows) => rows[0] ? <Link className="text-link" to={`/patient/visits/${rows[0].id}`}>{date(rows[0].visit_at)} · {rows[0].doctor_name}</Link> : <Empty text="ویزیتی ثبت نشده است."/>}</Load></Panel>
    <Panel title="آخرین نسخه"><Load query={prescriptions}>{(rows) => rows[0] ? <Link className="text-link" to={`/patient/prescriptions/${rows[0].id}`}>نسخهٔ {date(rows[0].created_at)}</Link> : <Empty text="نسخه‌ای برای نمایش وجود ندارد."/>}</Load></Panel>
    <Panel title="توصیه‌های پزشک"><Load query={visits}>{(rows) => <RecommendationsList rows={rows.flatMap((row) => row.treatment_recommendations).slice(0, 3)}/>}</Load>
      <Link to="/patient/recommendations" className="text-link">همهٔ توصیه‌ها</Link></Panel></div>
  </Page>
}
function RecommendationsList({ rows }: { rows: Record<string, string>[] }) {
  return rows.length ? <ul className="recommendations">{rows.map((entry, index) => <li key={index}><strong>{label(entry.category)}</strong><p>{entry.text}</p></li>)}</ul> : <Empty text="توصیه‌ای برای نمایش وجود ندارد."/>
}
export function Visits({ mode = 'list' }: { mode?: 'list' | 'detail' | 'recommendations' }) {
  const id = Number(useParams().id)
  const query = useQuery({ queryKey: ['patient', 'visits'], queryFn: visitsApi })
  return <Page title={mode === 'recommendations' ? 'توصیه‌های پزشک' : mode === 'detail' ? 'جزئیات ویزیت' : 'سوابق ویزیت'}>
    <Load query={query}>{(rows) => {
      if (mode === 'recommendations') return rows.some((row) => row.treatment_recommendations.length) ? rows.filter((row) => row.treatment_recommendations.length).map((row) =>
        <Panel key={row.id} title={`توصیه‌های ویزیت ${date(row.visit_at)}`}><RecommendationsList rows={row.treatment_recommendations}/></Panel>) : <Empty/>
      if (mode === 'list') return rows.length ? <div className="card-list">{rows.map((row) => <Panel key={row.id} title={date(row.visit_at)}
        actions={<Link className="text-link" to={`/patient/visits/${row.id}`}>جزئیات ویزیت</Link>}><p>{row.doctor_name} · {label(row.visit_type)}</p>{row.reason && <p>{row.reason}</p>}</Panel>)}</div> : <Empty/>
      const row = rows.find((item) => item.id === id)
      return row ? <><Panel title={date(row.visit_at)}><dl className="details">
        {[['پزشک', row.doctor_name], ['نوع مراجعه', label(row.visit_type)], ['علت مراجعه', row.reason], ['علائم', row.symptoms],
          ['یافته‌ها', row.observations], ['مزاج', label(row.primary_temperament)], ['تشخیص پزشک', row.diagnosis],
          ['توصیهٔ اختصاصی پزشک', row.patient_notes], ['تاریخ پیگیری', date(row.follow_up_date)]].map(([key, value]) => <div key={String(key)}><dt>{key}</dt><dd>{Array.isArray(value) ? value.join('، ') : value || '—'}</dd></div>)}
      </dl></Panel><Panel title="توصیه‌های تأییدشده"><RecommendationsList rows={row.treatment_recommendations}/></Panel>
      <Link className="btn secondary" to="/patient/prescriptions">مشاهدهٔ نسخه‌های من</Link></> : <Empty text="این ویزیت در سوابق شما موجود نیست."/>
    }}</Load></Page>
}
export function PatientPrescriptions({ detail = false }: { detail?: boolean }) {
  const id = Number(useParams().id)
  const query = useQuery({ queryKey: ['patient', 'prescriptions'], queryFn: prescriptionsApi })
  return <Page title={detail ? 'جزئیات نسخه' : 'نسخه‌های من'}><Load query={query}>{(rows) => {
    if (!detail) return rows.length ? <div className="card-list">{rows.map((row) => <Panel key={row.id} title={`نسخهٔ ${date(row.created_at)}`}
      actions={<Link className="text-link" to={`/patient/prescriptions/${row.id}`}>مشاهدهٔ نسخه</Link>}><p><bdi>{row.prescription_number}</bdi> · {number(row.items.length)} قلم دارو</p></Panel>)}</div> : <Empty/>
    const row = rows.find((item) => item.id === id)
    return row ? <Panel><DocumentActions id={id} document="prescription"/><PrintLayout title="نسخهٔ پزشکی">
      <p><bdi>{row.prescription_number}</bdi> · {date(row.created_at)}</p><PrescriptionItems items={row.items}/>{row.notes && <p className="document-comment">{row.notes}</p>}
    </PrintLayout></Panel> : <Empty text="این نسخه در سوابق شما موجود نیست."/>
  }}</Load></Page>
}
export function PatientProfile() {
  const cache = useQueryClient()
  const navigate = useNavigate()
  const [verifying, setVerifying] = useState(false)
  const profile = useQuery({ queryKey: ['patient', 'profile'], queryFn: profileApi })
  const preferences = useQuery({ queryKey: ['patient', 'preferences'], queryFn: ({ signal }) =>
    result(api.GET('/api/v1/patients/me/preferences', { signal })) })
  return <Page title="پروفایل من" actions={<Link className="btn secondary" to="/patient/invoices">صورتحساب‌های من</Link>}><Load query={profile}>{(row) => <><Panel className="profile-hero"><div className="profile-title"><span className="avatar"><UserRound size={25}/></span><div><h2>{row.first_name} {row.last_name}</h2><bdi>{row.record_number}</bdi></div></div></Panel>
    <Panel title="اطلاعات فردی"><dl className="details"><div><dt>شماره پرونده</dt><dd><bdi>{row.record_number}</bdi></dd></div><div><dt>تاریخ تولد</dt><dd>{date(row.birth_date)}</dd></div><div><dt>شماره تماس پرونده</dt><dd><bdi>{row.mobile || '—'}</bdi></dd></div></dl>
      <ActionForm warnUnsaved success="اطلاعات حساب ذخیره شد." run={async (form) => {
        await result(api.PATCH('/api/v1/patients/me/profile', { body: { first_name: str(form, 'first_name'), last_name: str(form, 'last_name'),
          marital_status: str(form, 'marital_status'), referrer_name: optional(form, 'referrer_name') } }))
        await cache.invalidateQueries({ queryKey: ['patient', 'profile'] })
      }}><div className="form-grid"><Field label="نام"><input name="first_name" defaultValue={row.first_name} maxLength={100} required/></Field>
        <Field label="نام خانوادگی"><input name="last_name" defaultValue={row.last_name} maxLength={100} required/></Field>
        <Field label="وضعیت تأهل"><Select name="marital_status" value={row.marital_status || 'unspecified'} options={['unspecified', 'single', 'married']}/></Field>
        <Field label="نام معرف"><input name="referrer_name" defaultValue={row.referrer_name || ''} maxLength={200}/></Field></div></ActionForm>
    </Panel></>}</Load>
    <Panel title="تنظیمات پیامک"><Load query={preferences}>{(data) => <ActionForm success="تنظیمات پیامک ذخیره شد." run={async (form) => {
      await result(api.PUT('/api/v1/patients/me/preferences', { body: { appointment_reminders: form.has('appointment'), prescription_updates: form.has('prescription') } }))
      await cache.invalidateQueries({ queryKey: ['patient', 'preferences'] })
    }}><label className="check"><input name="appointment" type="checkbox" defaultChecked={data.appointment_reminders}/> یادآوری نوبت</label>
      <label className="check"><input name="prescription" type="checkbox" defaultChecked={data.prescription_updates}/> اطلاع‌رسانی نسخه</label></ActionForm>}</Load></Panel>
    <div className="split-layout"><Panel title="تغییر شماره ورود"><ActionForm key={String(verifying)} button={verifying ? 'تأیید شماره' : 'درخواست کد'} success={verifying ? undefined : 'شماره ورود تغییر کرد.'} run={async (form) => {
      if (verifying) {
        await result(api.POST('/api/v1/auth/mobile-change/verify', { body: { code: ascii(str(form, 'code')) } })); setVerifying(false)
      } else {
        await result(api.POST('/api/v1/auth/mobile-change/request', { body: { mobile: mobile(str(form, 'mobile')) } })); setVerifying(true)
      }
    }}>{verifying ? <Field label="کد پیامک‌شده"><input name="code" dir="ltr" inputMode="numeric" minLength={6} maxLength={6} required/></Field> : <Field label="شماره تلفن همراه جدید"><input name="mobile" dir="ltr" inputMode="tel" required/></Field>}</ActionForm></Panel>
    <Panel title="تغییر رمز عبور"><ActionForm button="تغییر رمز و خروج" run={async (form) => {
      await result(api.POST('/api/v1/auth/change-password', { body: { current_password: String(form.get('current')), new_password: String(form.get('new')) } }))
      try { await session.logout() } finally { navigate('/login', { replace: true }) }
    }}><Field label="رمز فعلی"><input name="current" type="password" dir="ltr" autoComplete="current-password" required/></Field>
      <Field label="رمز جدید"><input name="new" type="password" dir="ltr" autoComplete="new-password" minLength={12} required/></Field></ActionForm></Panel></div>
  </Page>
}

export function PatientBookingPage({ children }: { children: React.ReactNode }) {
  return <Page title="رزرو نوبت" summary="نوع مراجعه، روز و ساعت مناسب را انتخاب کنید." actions={<Link className="btn secondary" to="/patient/appointments">نوبت‌های من</Link>}>{children}</Page>
}
export type PatientMedication = Schema<'PatientPrescriptionItemResponse'>
