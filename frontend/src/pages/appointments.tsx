import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { CalendarDays, CheckCircle2, ChevronLeft, ChevronRight, Clock3, Phone, Plus, Stethoscope } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, ApiError, result, type Schema } from '../lib/api'
import { addDays, date, hour, jalali, jalaliMonthStart, label, monthLabel, number, numeric, time, today, weekStart, weekdays, patientSearch } from '../lib/format'
import { configuredDoctorIds } from '../lib/config'
import { useIdentity } from '../components/session'
import { closureHours, ClosureCalendar, ClosureDetails, isWholeDayClosure } from '../components/closure-calendar'
import { ActionForm, Badge, DateField, dateValue, Dialog, Empty, ErrorState, Field, int, Load, optional, Page, Pagination, Panel, SearchBox, Select, str, Table, useDebounce } from '../components/ui'

type Appointment = Schema<'AppointmentResponse'>
type VisitType = Schema<'VisitType'>
type Slot = Schema<'AvailabilitySlot'>
const visitTypes: VisitType[] = ['IN_PERSON', 'TELEPHONE']
const periods = [['صبح', 0, 12], ['بعدازظهر', 12, 17], ['عصر', 17, 24]] as const
export function CalendarGrid({ start, days = 28, selected, status, choose }: { start: string; days?: number; selected?: string; status: (day: string) => 'past' | 'open' | 'unavailable' | 'unknown'; choose: (day: string) => void }) {
  const current = today()
  return <div className="calendar" role="group" aria-label="تقویم شمسی">
    <div className="calendar-weekdays">{weekdays.map((day) => <span className="weekday" key={day}><span>{day}</span><abbr title={day}>{day.slice(0, 1)}</abbr></span>)}</div>
    <div className="calendar-grid">{Array.from({ length: days }, (_, index) => {
      const day = addDays(start, index)
      const state = status(day)
      return <button type="button" key={day} className={`day-cell ${state} ${selected === day ? 'selected' : ''}`}
        aria-label={date(day)} aria-pressed={selected === day} aria-current={day === current ? 'date' : undefined}
        disabled={state !== 'open'} onClick={() => choose(day)}>
        <span>{number(Number(jalali(day).slice(-2)))}</span>{day === current && <small>امروز</small>}{state === 'open' && <i aria-hidden="true"/>}</button>
    })}</div>
  </div>
}
function DoctorField({ id, setId, self, all = false }: { id: number; setId: (id: number) => void; self?: number; all?: boolean }) {
  const role = useIdentity()?.role
  const staff = useQuery({ queryKey: ['staff'], enabled: role === 'SUPER_ADMIN', queryFn: ({ signal }) => result(api.GET('/api/v1/admin/staff', { signal })) })
  if (self) return <p className="muted">برنامهٔ پزشک واردشده</p>
  const doctors = staff.data?.filter((item) => item.role === 'DOCTOR' && item.active).map((item) => ({ value: String(item.id), title: `${item.first_name} ${item.last_name}` }))
  const options = doctors ?? configuredDoctorIds.map((id) => ({ value: String(id), title: `پزشک ${number(id)}` }))
  return <Field label={options.length || all ? 'پزشک' : 'شناسهٔ پزشک'}>{options.length || all
    ? <Select value={id ? String(id) : ''} onChange={(value) => setId(Number(value))} placeholder={all ? 'همهٔ پزشکان' : 'انتخاب پزشک'} options={options}/>
    : <input value={id ? number(id).replaceAll('٬', '') : ''} onChange={(event) => {
      const next = numeric(event.target.value); if (Number.isSafeInteger(next) && next >= 0) setId(next)
    }} inputMode="numeric" placeholder="شناسهٔ اعلام‌شده از طرف مطب"/>}</Field>
}
export function Booking({ patient = true, reschedule, initialPatient = 0, onComplete }: { patient?: boolean; reschedule?: Appointment; initialPatient?: number; onComplete?: () => void }) {
  const role = useIdentity()
  const [patientId, setPatientId] = useState(initialPatient)
  const [search, setSearch] = useState('')
  const delayed = useDebounce(search)
  const [selectedDoctor] = useState(reschedule?.doctor_id ?? (role?.role === 'DOCTOR' ? role.id : 0))
  const doctors = useQuery({ queryKey: ['bookable-doctors'], enabled: !reschedule,
    queryFn: ({ signal }) => result(api.GET('/api/v1/appointments/doctors', { signal })) })
  const doctor = selectedDoctor || doctors.data?.[0]?.id || 0
  const [type, setType] = useState<VisitType>(reschedule?.visit_type ?? 'IN_PERSON')
  const [purpose, setPurpose] = useState<'EXAMINATION' | 'MANUAL_THERAPY'>(reschedule?.purpose ?? 'EXAMINATION')
  const [start, setStart] = useState(weekStart(today()))
  const [selected, setSelected] = useState('')
  const [slot, setSlot] = useState<Slot>()
  const [review, setReview] = useState(false)
  const [booked, setBooked] = useState<Appointment>()
  const cache = useQueryClient()
  const records = useQuery({ queryKey: ['records', 'booking', delayed], enabled: !patient && !reschedule && !!delayed, queryFn: ({ signal }) =>
    result(api.GET('/api/v1/patients', { signal, params: { query: { search: patientSearch(delayed), limit: 8 } } })) })
  const available = useQuery({ queryKey: ['availability', doctor, start, type], enabled: doctor > 0, staleTime: 0,
    queryFn: ({ signal }) => result(api.GET('/api/v1/appointments/availability', { signal, params: {
      query: { doctor_id: doctor, start_date: start, days: 28, calendar: 'gregorian' },
    } })) })
  const times = available.data?.days.find((day) => day.date_iso === selected)?.slots.filter((item) => item.visit_type === type) ?? []
  function clearSelection() { setSelected(''); setSlot(undefined); setReview(false) }
  async function save(form: FormData) {
    if (!slot) return
    const base = { doctor_id: doctor, starts_at: slot.starts_at, visit_type: type,
      purpose: type === 'IN_PERSON' ? purpose : null, patient_note: optional(form, 'note') }
    try {
      const row = reschedule ? await result(api.POST('/api/v1/appointments/{appointment_id}/reschedule', {
        params: { path: { appointment_id: reschedule.id } }, body: { starts_at: slot.starts_at, reason: optional(form, 'note') },
      })) : patient ? await result(api.POST('/api/v1/appointments/me', { body: base }))
        : await result(api.POST('/api/v1/appointments', { body: { ...base, patient_id: patientId } }))
      setBooked(row); setReview(false)
      await Promise.all(['appointment', 'appointments', 'availability', 'dashboard'].map((key) => cache.invalidateQueries({ queryKey: [key] })))
      onComplete?.()
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) { setSlot(undefined); await available.refetch() }
      throw error
    }
  }
  if (booked) return <Panel className="booking-success"><CheckCircle2 size={40}/><h2>{reschedule ? 'مشاوره جابه‌جا شد' : 'مشاوره ثبت شد'}</h2><p>{booked.doctor_name} · {date(booked.starts_at)} · {time(booked.starts_at)}</p><p>شمارهٔ مشاوره <strong>{number(booked.id)}</strong></p><Badge value={booked.status}/>
    {patient && <Link className="btn secondary" to="/patient/appointments">مشاهدهٔ مشاوره‌ها</Link>}</Panel>
  return <div className="booking-layout"><div className="booking-content">
    {!patient && !reschedule && <Panel title="بیمار"><SearchBox value={search} onChange={(value) => { setSearch(value); setPatientId(0) }} placeholder="جست‌وجوی نام یا شماره پرونده"/>
      {patientId > 0 && <p>پروندهٔ انتخاب‌شده {number(patientId)}</p>}{delayed && <Load query={records}>{({ items }) => <ul className="simple-list">{items.map((item) => <li key={item.id}><button className="text-link" onClick={() => setPatientId(item.id)}>{item.first_name} {item.last_name} · <bdi>{item.record_number}</bdi></button></li>)}</ul>}</Load>}
      <Link className="text-link" to="/admin/patients/new?from=booking">تشکیل پرونده برای بیمار جدید</Link></Panel>}
    <Panel title={reschedule ? 'زمان جدید' : 'نوع مراجعه'}>{!reschedule && <><div className="choice-grid">{visitTypes.map((choice) =>
      <button key={choice} type="button" className={`choice ${choice === type ? 'active' : ''}`} aria-pressed={choice === type} onClick={() => { setType(choice); clearSelection() }}>
        {choice === 'IN_PERSON' ? <Stethoscope size={21}/> : <Phone size={20}/>} {label(choice)}</button>)}</div>
      {type === 'IN_PERSON' && <Field label="نوع خدمت"><Select value={purpose} onChange={(value) => setPurpose(value as typeof purpose)}
        options={[{ value: 'EXAMINATION', title: 'معاینه' }, { value: 'MANUAL_THERAPY', title: 'یداوی' }]}/></Field>}
      {doctors.isError && <ErrorState error={doctors.error}/>}
      {doctors.isSuccess && !doctor && <Empty text="در حال حاضر برنامهٔ قابل رزروی تعریف نشده است."/>}</>}</Panel>
    <Panel title="انتخاب تاریخ"><div className="calendar-toolbar"><button className="icon-btn" aria-label="چهار هفتهٔ قبل" onClick={() => { setStart(addDays(start, -28)); clearSelection() }}><ChevronRight size={21}/></button>
      <h3>{monthLabel(start)}{monthLabel(start) !== monthLabel(addDays(start, 27)) && ` تا ${monthLabel(addDays(start, 27))}`}</h3>
      <button className="icon-btn" aria-label="چهار هفتهٔ بعد" onClick={() => { setStart(addDays(start, 28)); clearSelection() }}><ChevronLeft size={21}/></button></div>
      <CalendarGrid start={start} selected={selected} status={(day) => {
        if (day < today()) return 'past'
        const availability = available.data?.days.find((item) => item.date_iso === day)
        if (!availability) return 'unknown'
        return availability.slots.some((entry) => entry.visit_type === type) ? 'open' : 'unavailable'
      }} choose={(day) => { setSelected(day); setSlot(undefined); setReview(false); void available.refetch() }}/>
      <div className="calendar-legend"><span><i className="legend-open"/> دارای ساعت آزاد</span><span><i/> غیرقابل رزرو</span><span><i className="legend-selected"/> تاریخ انتخاب‌شده</span></div>
      {available.isFetching && <p role="status" className="muted">در حال بررسی ظرفیت مشاوره‌ها…</p>}
      {available.isError && <ErrorState error={available.error} retry={() => void available.refetch()}/>}
    </Panel>
    {selected && <Panel title="انتخاب ساعت">{times.length ? periods.map(([caption, from, to]) => {
      const group = times.filter((item) => { const local = hour(item.starts_at); return local >= from && local < to })
      return group.length > 0 && <section key={caption} className="slot-group"><h3>{caption}</h3><div className="slot-grid">{group.map((entry) =>
        <button className={`choice ${slot?.starts_at === entry.starts_at ? 'active' : ''}`} aria-pressed={slot?.starts_at === entry.starts_at}
          key={entry.starts_at} onClick={() => { setSlot(entry); setReview(false) }}><Clock3 size={17}/>{time(entry.starts_at)}</button>)}</div></section>
    }) : <Empty text="ساعت آزادی برای این روز وجود ندارد."/>}</Panel>}

  </div><aside className="booking-summary"><Panel title="خلاصهٔ مشاوره"><dl className="details compact"><div><dt>نوع مراجعه</dt><dd>{label(type)}</dd></div><div><dt>تاریخ</dt><dd>{date(selected)}</dd></div><div><dt>ساعت</dt><dd>{slot ? time(slot.starts_at) : '—'}</dd></div></dl>
    <button className="btn wide" disabled={!slot || available.isFetching || !times.some((item) => item.starts_at === slot.starts_at) || (!patient && !reschedule && !patientId)} onClick={() => setReview(true)}>بررسی و تأیید مشاوره</button></Panel></aside>
    {review && <Dialog title="تأیید مشاوره" close={() => setReview(false)}><p>{label(type)} · {date(selected)} · {slot ? time(slot.starts_at) : '—'}</p>
      <ActionForm button={reschedule ? 'تأیید جابه‌جایی' : 'ثبت مشاوره'} disabled={!slot || available.isFetching} run={save}><Field label={reschedule ? 'دلیل جابه‌جایی' : purpose === 'MANUAL_THERAPY' && type === 'IN_PERSON' ? 'توضیحات یداوی (ماساژ، بادکش، حجامت و ...)' : 'یادداشت مشاوره'}><textarea name="note" required={!reschedule && type === 'IN_PERSON' && purpose === 'MANUAL_THERAPY'} maxLength={reschedule ? 500 : 1000}/></Field></ActionForm></Dialog>}
  </div>
}

const transition = { confirm: 'تأیید مشاوره', 'check-in': 'ثبت پذیرش', complete: 'تکمیل مشاوره', 'no-show': 'ثبت عدم مراجعه', cancel: 'لغو مشاوره' } as const
const transitionPaths = {
  confirm: '/api/v1/appointments/{appointment_id}/confirm', 'check-in': '/api/v1/appointments/{appointment_id}/check-in',
  complete: '/api/v1/appointments/{appointment_id}/complete', 'no-show': '/api/v1/appointments/{appointment_id}/no-show', cancel: '/api/v1/appointments/{appointment_id}/cancel',
} as const
type Transition = keyof typeof transition
export function AppointmentList({ patient = false }: { patient?: boolean }) {
  const role = useIdentity()
  const [params] = useSearchParams()
  const initialPatient = Number(params.get('patient') || 0)
  const [modal, setModal] = useState<'new' | 'reschedule' | 'detail' | Transition | null>(initialPatient ? 'new' : null)
  const [active, setActive] = useState<Appointment>()
  const [view, setView] = useState<'daily' | 'weekly' | 'monthly'>('weekly')
  const [day, setDay] = useState(today())
  const [offset, setOffset] = useState(0)
  const [filter, setFilter] = useState('')
  const cache = useQueryClient()
  const confirm = useMutation({
    mutationFn: (id: number) => result(api.POST('/api/v1/appointments/{appointment_id}/confirm', {
      params: { path: { appointment_id: id } },
    })),
    onSuccess: async () => {
      await Promise.all(['appointment', 'appointments', 'availability', 'dashboard'].map((key) => cache.invalidateQueries({ queryKey: [key] })))
    },
  })
  const start = view === 'daily' ? day : view === 'weekly' ? weekStart(day) : weekStart(jalaliMonthStart(day))
  const end = addDays(start, view === 'daily' ? 0 : view === 'weekly' ? 6 : 41)
  const query = useQuery({ queryKey: ['appointments', patient, start, end, filter, offset], queryFn: ({ signal }) =>
    result(api.GET('/api/v1/appointments', { signal, params: { query: {
      start: patient ? undefined : start, end: patient ? undefined : end, calendar: 'gregorian', offset, limit: 20,
      status: (filter || undefined) as Schema<'AppointmentStatus'> | undefined,
    } } })) })
  const appointment = useQuery({ queryKey: ['appointment', active?.id], enabled: Boolean(active && modal === 'detail'), queryFn: ({ signal }) =>
    result(api.GET('/api/v1/appointments/{appointment_id}', { signal, params: { path: { appointment_id: active!.id } } })) })
  const doctor = role?.role === 'DOCTOR'
  function move(amount: number) { setDay(addDays(day, amount)); setOffset(0) }
  return <Page title={patient ? 'مشاوره‌های من' : 'تقویم مشاوره‌ها'} actions={patient ? <Link className="btn" to="/patient/appointments/book"><Plus size={18}/> رزرو مشاوره</Link> : <button className="btn" onClick={() => setModal('new')}><Plus size={18}/> مشاوره جدید</button>}>
    {!patient && <Panel><div className="tabs">{([['daily', 'روزانه'], ['weekly', 'هفتگی'], ['monthly', 'ماهانه']] as const).map(([key, title]) =>
      <button className={view === key ? 'active' : ''} key={key} onClick={() => { setView(key); setOffset(0) }}>{title}</button>)}</div>
      <div className="calendar-toolbar"><button className="icon-btn" aria-label="بازهٔ قبل" onClick={() => { if (view === 'monthly') { setDay(jalaliMonthStart(day, -1)); setOffset(0) } else move(view === 'daily' ? -1 : -7) }}><ChevronRight size={22}/></button>
        <h3>{date(start)}{start !== end && ` تا ${date(end)}`}</h3>
        <button className="icon-btn" aria-label="بازهٔ بعد" onClick={() => { if (view === 'monthly') { setDay(jalaliMonthStart(day, 1)); setOffset(0) } else move(view === 'daily' ? 1 : 7) }}><ChevronLeft size={22}/></button></div>
      {view !== 'daily' && <div className="admin-calendar"><div className="calendar-weekdays">{weekdays.map((title) => <span key={title}>{title}</span>)}</div><div className="calendar-grid">
        {Array.from({ length: view === 'weekly' ? 7 : 42 }, (_, index) => {
          const key = addDays(start, index)
          const items = query.data?.items.filter((item) => today(new Date(item.starts_at)) === key) || []
          return <div className={`admin-day ${key === today() ? 'current' : ''}`} key={key}><button className="text-link" aria-label={date(key)} onClick={() => { setDay(key); setView('daily'); setOffset(0) }}>{number(Number(jalali(key).slice(-2)))}</button>
            {items.slice(0, 3).map((item) => <span className="calendar-event" key={item.id}>{time(item.starts_at)} · {item.patient_name}</span>)}</div>
        })}</div></div>}
    </Panel>}
    <Panel title={patient ? 'مشاوره‌های پیش رو و گذشته' : 'فهرست مشاوره‌ها'}>{confirm.isError && <ErrorState error={confirm.error}/>}<Field label="وضعیت مشاوره"><Select value={filter} onChange={(value) => { setFilter(value); setOffset(0) }} placeholder="همه" options={['PENDING', 'CONFIRMED', 'CHECKED_IN', 'COMPLETED', 'CANCELLED', 'NO_SHOW']}/></Field>
      <Load query={query}>{({ items, total }) => <><Table headings={patient ? ['پزشک', 'زمان', 'نوع', 'وضعیت', 'عملیات'] : ['بیمار', 'پزشک', 'زمان', 'نوع', 'وضعیت', 'عملیات']} rows={items.map((row) => {
        const mutable = row.status === 'PENDING' || row.status === 'CONFIRMED'
        const next: (Transition | 'reschedule')[] = []
        if (mutable && (!patient || Date.parse(row.starts_at) > Date.now())) next.push('reschedule', 'cancel')
        if (!patient && row.status === 'PENDING') next.push('confirm')
        if (!patient && row.status === 'CONFIRMED') next.push('check-in')
        if (!patient && row.status === 'CHECKED_IN') {
          if (role?.role !== 'RECEPTIONIST') next.push('complete')
          next.push('no-show')
        }
        return { key: row.id, cells: [...(patient ? [] : [<Link to={`/admin/patients/${row.patient_id}`}>{row.patient_name}</Link>]), row.doctor_name,
          `${date(row.starts_at)} · ${time(row.starts_at)}`, `${label(row.visit_type)}${row.purpose ? ` · ${row.purpose === 'MANUAL_THERAPY' ? 'یداوی' : 'معاینه'}` : ''}`, <Badge value={row.status}/>,
          <div className="row-actions"><button className="text-link" onClick={() => { setActive(row); setModal('detail') }}>جزئیات</button>{next.map((action) => <button className="text-link" key={action} disabled={action === 'confirm' && confirm.isPending} onClick={() => {
            if (action === 'confirm') { confirm.mutate(row.id); return }
            setActive(row); setModal(action)
          }}>{action === 'reschedule' ? 'جابه‌جایی' : transition[action]}</button>)}
          {!patient && (doctor || role?.role === 'SUPER_ADMIN') && ['CHECKED_IN', 'COMPLETED'].includes(row.status) &&
            <Link to={`/admin/patients/${row.patient_id}/examinations/new?appointment=${row.id}&type=${row.visit_type}`}>شروع معاینه</Link>}</div>] }
      })}/><Pagination offset={offset} size={20} last={offset + 20 >= total} onChange={setOffset}/></>}</Load>
    </Panel>
    {(modal === 'new' || modal === 'reschedule') && <Dialog title={modal === 'new' ? 'ثبت مشاوره' : 'جابه‌جایی مشاوره'} close={() => setModal(null)}><Booking patient={patient} initialPatient={initialPatient} reschedule={modal === 'reschedule' ? active : undefined}/></Dialog>}
    {modal === 'detail' && <Dialog title="جزئیات مشاوره" close={() => setModal(null)}><Load query={appointment}>{(row) => <dl className="details">
      <div><dt>شمارهٔ مشاوره</dt><dd>{number(row.id)}</dd></div><div><dt>پزشک</dt><dd>{row.doctor_name}</dd></div>
      <div><dt>تاریخ و ساعت</dt><dd>{date(row.starts_at)} · {time(row.starts_at)}</dd></div><div><dt>نوع مراجعه</dt><dd>{label(row.visit_type)}</dd></div>
      <div><dt>وضعیت</dt><dd><Badge value={row.status}/></dd></div><div><dt>نوع خدمت</dt><dd>{row.purpose === 'MANUAL_THERAPY' ? 'یداوی' : row.purpose === 'EXAMINATION' ? 'معاینه' : '—'}</dd></div><div><dt>یادداشت مشاوره</dt><dd>{row.patient_note || '—'}</dd></div>
    </dl>}</Load></Dialog>}
    {modal && modal in transition && active && <Dialog title={transition[modal as Transition]} close={() => setModal(null)}><ActionForm button="تأیید" run={async (form) => {
      await result(api.POST(transitionPaths[modal as Transition], { params: { path: { appointment_id: active.id } }, body: { reason: optional(form, 'reason') } }))
      await Promise.all(['appointment', 'appointments', 'availability', 'dashboard'].map((key) => cache.invalidateQueries({ queryKey: [key] }))); setModal(null)
    }}><p>{date(active.starts_at)} · {time(active.starts_at)}</p><Field label="توضیحات"><textarea name="reason" maxLength={500}/></Field></ActionForm></Dialog>}
  </Page>
}

export function Schedule() {
  const identity = useIdentity()
  const self = identity?.role === 'DOCTOR' ? identity.id : undefined
  const [doctor, setDoctor] = useState(self || 0)
  const [specific, setSpecific] = useState(false)
  const [closure, setClosure] = useState('')
  const [modal, setModal] = useState(false)
  const [detailDay, setDetailDay] = useState('')
  const [wholeDay, setWholeDay] = useState(true)
  const [from, setFrom] = useState('')
  const [to, setTo] = useState('')
  const [month, setMonth] = useState(() => jalaliMonthStart(today()))
  const [removing, setRemoving] = useState<number>()
  const [deleting, setDeleting] = useState<number>()
  const cache = useQueryClient()
  const rows = useQuery({ queryKey: ['schedule', doctor], queryFn: ({ signal }) =>
    result(api.GET('/api/v1/appointments/schedule', { signal, params: { query: { doctor_id: doctor || undefined } } })) })
  const closures = useQuery({ queryKey: ['schedule', 'closures', doctor], queryFn: ({ signal }) =>
    result(api.GET('/api/v1/appointments/schedule/closures', { signal, params: { query: { doctor_id: doctor || undefined } } })) })
  const validRange = wholeDay || (!!from && !!to && from < to)
  const conflicts = useQuery({ queryKey: ['appointments', 'closure', closure, doctor, wholeDay, from, to], enabled: modal && !!closure && validRange, queryFn: ({ signal }) =>
    result(api.GET('/api/v1/appointments/schedule/close-day/conflicts', { signal, params: { query: { day: closure, calendar: 'gregorian', doctor_id: doctor || undefined,
      starts_at: wholeDay ? undefined : from, ends_at: wholeDay ? undefined : to } } })) })
  const refresh = () => Promise.all(['schedule', 'appointments', 'availability', 'dashboard'].map((key) => cache.invalidateQueries({ queryKey: [key] })))
  function openClosure(day = '', fullDay = true) { setDetailDay(''); setClosure(day); setWholeDay(fullDay); setFrom(''); setTo(''); setModal(true) }
  return <Page title="برنامهٔ کاری" summary="ساعت‌های مشاوره، وقفه‌ها و تعطیلی مطب" actions={<button className="btn secondary" onClick={() => openClosure()}><CalendarDays size={18}/> تعطیلی روز</button>}>
    <Panel title="برنامهٔ پیش‌فرض مطب"><p>شنبه تا پنجشنبه، ساعت ۱۳ تا ۲۲ · مشاوره‌های حضوری ۳۰ دقیقه‌ای</p><p className="muted">جمعه‌ها تعطیل است. بازهٔ اختصاصی پزشک در هر روز جایگزین برنامهٔ پیش‌فرض همان روز می‌شود.</p>
      <DoctorField id={doctor} setId={setDoctor} self={self} all/></Panel>
    <Panel title="تقویم تعطیلات" actions={<><button className="icon-btn" aria-label="ماه قبل" onClick={() => setMonth(jalaliMonthStart(month, -1))}><ChevronRight size={20}/></button><strong>{monthLabel(month)}</strong><button className="icon-btn" aria-label="ماه بعد" onClick={() => setMonth(jalaliMonthStart(month, 1))}><ChevronLeft size={20}/></button></>}>
      <p className="muted">برای مشاهده یا افزودن بازه‌های تعطیلی، یک تاریخ را انتخاب کنید. هر روز می‌تواند چند تعطیلی ساعتی داشته باشد.</p>
      <Load query={closures}>{(items) => <><ClosureCalendar month={month} items={items} choose={setDetailDay}/>
        <Table headings={['تاریخ', 'نوع', 'ساعت', 'پزشک', 'دلیل', 'عملیات']} rows={items.map((item) => ({ key: item.id, cells: [date(item.starts_at),
          isWholeDayClosure(item) ? 'تمام روز' : 'ساعتی', closureHours(item), item.doctor_id ? number(item.doctor_id) : 'همهٔ پزشکان', item.reason,
          <button className="text-link danger-text" onClick={() => setRemoving(item.id)}>حذف تعطیلی</button>] }))} empty="تعطیلی ثبت نشده است."/></>}</Load>
    </Panel>
    {detailDay && <ClosureDetails day={detailDay} items={closures.data ?? []} close={() => setDetailDay('')}
      add={(fullDay) => openClosure(detailDay, fullDay)} remove={(id) => { setDetailDay(''); setRemoving(id) }}/>}
    <Panel title="ثبت بازهٔ کاری اختصاصی">
      {!doctor && <p className="muted">برای ثبت بازهٔ اختصاصی، پزشک را انتخاب کنید.</p>}
      {doctor > 0 && <ActionForm button="ثبت بازه" success="بازهٔ کاری ثبت شد." run={async (form) => {
        const breakStart = str(form, 'break_start'); const breakEnd = str(form, 'break_end')
        if (Boolean(breakStart) !== Boolean(breakEnd)) throw new ApiError(422, {})
        await result(api.POST('/api/v1/appointments/schedule', { body: {
          doctor_id: doctor, weekday: specific ? null : int(form, 'weekday'), specific_date: specific ? dateValue(form, 'specific') : null,
          starts_at: str(form, 'start'), ends_at: str(form, 'end'), appointment_minutes: int(form, 'duration'),
          visit_type: str(form, 'type') as VisitType, breaks: breakStart ? [{ starts_at: breakStart, ends_at: breakEnd }] : [],
        } })); await refresh()
      }}><div className="form-grid">
        <label className="check"><input type="checkbox" checked={specific} onChange={(event) => setSpecific(event.target.checked)}/> فقط در یک تاریخ مشخص</label>
        {specific ? <DateField caption="تاریخ شمسی" name="specific" required/> : <Field label="روز هفته"><Select name="weekday" options={weekdays.map((title, index) => ({ value: String(index), title }))}/></Field>}
        <Field label="آغاز مشاوره"><input name="start" type="time" defaultValue="15:00" required/></Field><Field label="پایان مشاوره"><input name="end" type="time" defaultValue="21:00" required/></Field>
        <Field label="مدت هر مشاوره (دقیقه)"><input name="duration" inputMode="numeric" defaultValue="۴۵" required/></Field><Field label="نوع مراجعه"><Select name="type" options={visitTypes}/></Field>
        <Field label="شروع استراحت (اختیاری)"><input name="break_start" type="time"/></Field><Field label="پایان استراحت (اختیاری)"><input name="break_end" type="time"/></Field>
      </div></ActionForm>}
    </Panel>
    <Panel title="بازه‌های فعال"><Load query={rows}>{(periods) => <Table headings={['پزشک', 'روز', 'از', 'تا', 'دقیقه', 'نوع', 'عملیات']} rows={periods.map((row) => ({ key: row.id,
      cells: [number(row.doctor_id), row.specific_date ? date(row.specific_date) : weekdays[row.weekday ?? 0], <bdi>{row.starts_at.slice(0, 5)}</bdi>,
        <bdi>{row.ends_at.slice(0, 5)}</bdi>, number(row.appointment_minutes), label(row.visit_type), <button className="text-link danger-text" onClick={() => setDeleting(row.id)}>حذف بازه</button>],
    }))}/>}</Load></Panel>
    {deleting && <Dialog title="حذف بازهٔ کاری" close={() => setDeleting(undefined)}><ActionForm button="تأیید حذف" run={async () => {
      await result(api.DELETE('/api/v1/appointments/schedule/{period_id}', { params: { path: { period_id: deleting } } })); await refresh(); setDeleting(undefined)
    }}/></Dialog>}
    {removing && <Dialog title="حذف تعطیلی" close={() => setRemoving(undefined)}><p>این بازه دوباره طبق برنامهٔ کاری قابل رزرو می‌شود. مشاوره‌های لغوشده بازگردانده نمی‌شوند.</p><ActionForm button="تأیید حذف" run={async () => {
      await result(api.DELETE('/api/v1/appointments/schedule/closures/{closure_id}', { params: { path: { closure_id: removing } } })); await refresh(); setRemoving(undefined)
    }}/></Dialog>}
    {modal && <Dialog title="تعطیل کردن روز کاری" close={() => setModal(false)}><DateField caption="تاریخ تعطیلی" name="day" initial={closure} onChange={setClosure} required/>
      <label className="check"><input type="checkbox" checked={wholeDay} onChange={(event) => setWholeDay(event.target.checked)}/> تعطیلی تمام روز</label>
      {!wholeDay && <div className="form-grid"><Field label="شروع تعطیلی"><input type="time" value={from} onChange={(event) => setFrom(event.target.value)} required/></Field>
        <Field label="پایان تعطیلی"><input type="time" value={to} onChange={(event) => setTo(event.target.value)} required/></Field>{from && to && !validRange && <p role="alert">پایان باید پس از شروع باشد.</p>}</div>}
      <p className="muted">{doctor ? `تعطیلی برای پزشک ${number(doctor)} اعمال می‌شود.` : 'تعطیلی برای همهٔ پزشکان اعمال می‌شود.'}</p>
      {closure && validRange && <Load query={conflicts}>{(data) => <><Table headings={['مشاوره‌های تحت تأثیر', 'ساعت']} rows={data.appointments.map((row) => ({ key: row.id, cells: [row.patient_name, time(row.starts_at)] }))} empty="هیچ مشاوره‌ای در این بازه تحت تأثیر نیست."/>
        <ActionForm button="تأیید تعطیلی و لغو مشاوره‌های فهرست" run={async (form) => {
          try {
            await result(api.POST('/api/v1/appointments/schedule/close-day', { body: { date: closure, calendar: 'gregorian', doctor_id: doctor || null,
              starts_at: wholeDay ? null : from, ends_at: wholeDay ? null : to, reason: str(form, 'reason'), appointment_ids: data.appointments.map((row) => row.id) } }))
            await refresh(); setModal(false); setDetailDay(closure)
          } catch (error) { await conflicts.refetch(); throw error }
        }}><Field label="دلیل تعطیلی"><input name="reason" required maxLength={200}/></Field></ActionForm></>}</Load>}</Dialog>}
  </Page>
}
