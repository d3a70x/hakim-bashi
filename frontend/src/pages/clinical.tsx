import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { FilePlus2, Plus, Stethoscope, Trash2 } from 'lucide-react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api, result, type Schema } from '../lib/api'
import { date, label, number, time, toman } from '../lib/format'
import { PrintLayout } from '../components/layout'
import { useIdentity } from '../components/session'
import { ActionForm, Badge, DateField, dateValue, Dialog, Empty, ErrorState, Field, int, Load, optional, optionalInt, Page, Panel, SearchBox, Select, str, Table, useDebounce } from '../components/ui'
import { DocumentActions, PrescriptionItems } from './billing'

const temperaments = ['DAMAVI', 'SAFRAVI', 'BALGHAMI', 'SODAVI'] as const
const qualities = ['گرم و تر', 'گرم و خشک', 'سرد و تر', 'سرد و خشک']
const recommendationCategories = ['DIETARY_RESTRICTION', 'DIETARY_RECOMMENDATION', 'LIFESTYLE'] as const
type Exam = Schema<'ExaminationResponse'>
type Problem = Schema<'ProblemWrite'>
type Recommendation = Schema<'RecommendationWrite'>
type Medication = Schema<'MedicationResponse'>
type RxItem = Schema<'PatientPrescriptionItemResponse'>
type Temperament = Schema<'Temperament'>
const examinationParam = (id: number) => ({ params: { path: { examination_id: id } } })
const prescriptionParam = (id: number) => ({ params: { path: { prescription_id: id } } })
const lines = (form: FormData, key: string) => str(form, key).split('\n').map((line) => line.trim()).filter(Boolean)
export function Examinations() {
  const role = useIdentity()?.role
  const canWrite = role === 'DOCTOR' || role === 'SUPER_ADMIN'
  const navigate = useNavigate()
  const rows = useQuery({ queryKey: ['exams'], queryFn: ({ signal }) => result(api.GET('/api/v1/examinations', { signal })) })
  return <Page title="معاینه و صدور نسخه" actions={canWrite && <Link className="btn" to="/admin/patients"><FilePlus2 size={18}/> انتخاب بیمار برای معاینه</Link>}>
    {canWrite && <Panel title="باز کردن نسخهٔ موجود"><ActionForm button="باز کردن نسخه" run={async (form) => navigate(`/admin/prescriptions/${int(form, 'id')}`)}><Field label="شناسهٔ نسخه"><input name="id" inputMode="numeric" required/></Field></ActionForm></Panel>}
    <Panel title="معاینات"><Load query={rows}>{(items) => <Table headings={['بیمار', 'تاریخ ویزیت', 'نوع', 'وضعیت', 'پرونده']} rows={items.map((item) => ({
      key: item.id, cells: [<Link to={`/admin/patients/${item.patient_id}`}>پروندهٔ {number(item.patient_id)}</Link>, date(item.visit_at), label(item.visit_type), <Badge value={item.status}/>, <Link to={`/admin/examinations/${item.id}`}>مشاهدهٔ معاینه</Link>],
    }))}/>}</Load></Panel></Page>
}
function ExamForm({ patient, current }: { patient: number; current?: Exam }) {
  const cache = useQueryClient()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [primary, setPrimary] = useState<Temperament | null>(current?.primary_temperament ?? null)
  const [recommendations, setRecommendations] = useState<Recommendation[]>(current?.treatment_recommendations.map((item) => ({ category: item.category as Recommendation['category'], text: item.text })) ?? [])
  const [problems, setProblems] = useState<Problem[]>(current?.problems.map((record) => ({
    category_id: Number(record.category_id), title: String(record.title), anatomical_location: record.anatomical_location as string | null,
    spinal_region: record.spinal_region as string | null, vertebrae: record.vertebrae as string | null,
    severity: record.severity as number | null, observations: record.observations as string | null, notes: record.notes as string | null,
  })) ?? [])
  const [templateError, setTemplateError] = useState<unknown>(null)
  const [templateBusy, setTemplateBusy] = useState(false)
  const [visitAt] = useState(current?.visit_at ?? new Date().toISOString())
  const categories = useQuery({ queryKey: ['medical-categories', 'active'], queryFn: ({ signal }) => result(api.GET('/api/v1/problem-categories', { signal, params: { query: { active_only: true } } })) })
  function updateProblem(index: number, patch: Partial<Problem>) {
    setProblems((rows) => rows.map((row, position) => position === index ? { ...row, ...patch } : row))
  }
  async function choose(temperament: Temperament) {
    setPrimary(temperament); setTemplateError(null); setTemplateBusy(true)
    try {
      const templates = await cache.fetchQuery({ queryKey: ['templates', temperament], queryFn: ({ signal }) =>
        result(api.GET('/api/v1/temperament-templates', { signal, params: { query: { temperament } } })) })
      setRecommendations((rows) => [...rows, ...templates.filter((item) => item.active && !rows.some((row) =>
        row.template_id === item.id || (row.category === item.category && row.text === item.text))).map((item) => ({
        category: item.category, text: item.text, template_id: item.id,
      }))])
    } catch (error) { setTemplateError(error) } finally { setTemplateBusy(false) }
  }
  return <Panel title="اطلاعات معاینه"><ActionForm warnUnsaved button="ذخیرهٔ پیش‌نویس" success="پیش‌نویس ذخیره شد." run={async (form) => {
    const body: Schema<'ExaminationWrite'> = {
      patient_id: patient, appointment_id: current?.appointment_id ?? (Number(params.get('appointment')) || null),
      visit_type: str(form, 'visit_type'), visit_at: visitAt, reason: optional(form, 'reason'),
      medical_history: lines(form, 'medical_history'), conditions: lines(form, 'conditions'), allergies: lines(form, 'allergies'), symptoms: lines(form, 'symptoms'),
      observations: optional(form, 'observations'), primary_temperament: primary,
      secondary_temperament: (optional(form, 'secondary') as Temperament | null), temperament_notes: optional(form, 'temperament_notes'),
      diagnosis: optional(form, 'diagnosis'), private_notes: optional(form, 'private_notes'), patient_notes: optional(form, 'patient_notes'),
      follow_up_date: dateValue(form, 'follow_up'), treatment_recommendations: recommendations.filter((item) => item.text.trim()), problems,
    }
    const row = current ? await result(api.PUT('/api/v1/examinations/{examination_id}', { ...examinationParam(current.id), body }))
      : await result(api.POST('/api/v1/examinations', { body }))
    cache.setQueryData(['examination', row.id], row)
    await cache.invalidateQueries({ queryKey: ['exams'] })
    if (!current) navigate(`/admin/examinations/${row.id}`, { replace: true })
  }}>
    <div className="form-grid"><Field label="نوع مراجعه"><Select name="visit_type" value={current?.visit_type ?? params.get('type') ?? 'IN_PERSON'} options={['IN_PERSON', 'TELEPHONE']}/></Field>
      <Field label="زمان ثبت ویزیت"><input readOnly value={`${date(visitAt)} · ${time(visitAt)}`}/></Field>
      <Field label="علت مراجعه"><textarea name="reason" defaultValue={current?.reason ?? ''}/></Field>
      <Field label="شرح حال"><textarea name="medical_history" defaultValue={current?.medical_history.join('\n')}/></Field>
      <Field label="سوابق بیماری"><textarea name="conditions" defaultValue={current?.conditions.join('\n')}/></Field>
      <Field label="حساسیت‌های دارویی"><textarea name="allergies" defaultValue={current?.allergies.join('\n')}/></Field>
      <Field label="علائم بیمار"><textarea name="symptoms" defaultValue={current?.symptoms.join('\n')}/></Field>
      <Field label="مشاهدات پزشک"><textarea name="observations" defaultValue={current?.observations ?? ''}/></Field>
    </div>
    <section className="form-section"><h3>بررسی مزاج</h3><div className="temperament-grid">{temperaments.map((item, index) =>
      <button key={item} type="button" className={`temperament ${item.toLowerCase()} ${primary === item ? 'active' : ''}`}
        aria-pressed={primary === item} disabled={templateBusy} onClick={() => void choose(item)}>
        <span className="temperament-symbol"><Stethoscope size={21}/></span><strong>{label(item)}</strong><small>{qualities[index]}</small>
      </button>)}</div>
      {templateBusy && <p role="status">در حال دریافت توصیه‌های مطب…</p>}{templateError !== null && <ErrorState error={templateError}/>}
      <div className="form-grid"><Field label="مزاج دوم"><Select name="secondary" value={current?.secondary_temperament ?? ''} options={[...temperaments]} placeholder="بدون مزاج دوم"/></Field>
        <Field label="یادداشت بررسی مزاج"><textarea name="temperament_notes" defaultValue={current?.temperament_notes ?? ''}/></Field></div></section>
    <section className="form-section"><div className="panel-heading"><h3>پرهیزات و تدابیر</h3><button type="button" className="btn secondary small" onClick={() =>
      setRecommendations([...recommendations, { category: 'DIETARY_RESTRICTION', text: '' }])}><Plus size={16}/> افزودن توصیه</button></div>
      {recommendations.map((item, index) => <div className="inline-editor" key={index}><Field label="گروه توصیه"><Select value={item.category} options={[...recommendationCategories]} onChange={(value) => setRecommendations(recommendations.map((row, i) => i === index ? { category: value as Recommendation['category'], text: row.text } : row))}/></Field>
        <Field label="متن توصیه"><textarea value={item.text} required maxLength={1000} onChange={(event) => setRecommendations(recommendations.map((row, i) => i === index ? { category: row.category, text: event.target.value } : row))}/></Field>
        <button type="button" className="icon-btn danger-text" aria-label="حذف توصیه" onClick={() => setRecommendations(recommendations.filter((_, i) => i !== index))}><Trash2 size={18}/></button></div>)}
    </section>
    <section className="form-section"><div className="panel-heading"><h3>بررسی مشکلات خاص</h3>
      <button className="btn secondary small" type="button" disabled={!categories.data?.length} onClick={() => setProblems([...problems, { title: '', category_id: categories.data![0].id }])}><Plus size={16}/> افزودن مشکل</button></div>
      {categories.isError && <ErrorState error={categories.error}/>}
      {problems.map((problem, index) => <div key={index} className="problem-card"><div className="panel-heading"><h4>مشکل {number(index + 1)}</h4><button type="button" className="icon-btn danger-text" aria-label="حذف مشکل" onClick={() => setProblems(problems.filter((_, i) => i !== index))}><Trash2 size={18}/></button></div>
        <div className="form-grid">
          <Field label="دستهٔ مشکل"><Select value={String(problem.category_id)} onChange={(value) => updateProblem(index, { category_id: Number(value) })}
            options={[...(categories.data ?? []), ...(!(categories.data ?? []).some((category) => category.id === problem.category_id) ? [{ id: problem.category_id, name: `دستهٔ ${number(problem.category_id)}` }] : [])].map((category) => ({ value: String(category.id), title: category.name }))}/></Field>
          <Field label="عنوان مشکل"><input required value={problem.title} onChange={(event) => updateProblem(index, { title: event.target.value })}/></Field>
          <Field label="محل آناتومیک"><input value={problem.anatomical_location || ''} onChange={(event) => updateProblem(index, { anatomical_location: event.target.value || null })}/></Field>
          <Field label="شدت"><Select value={String(problem.severity ?? '')} onChange={(value) => updateProblem(index, { severity: value ? Number(value) : null })} placeholder="انتخاب شدت" options={[1, 2, 3, 4, 5].map((value) => ({ value: String(value), title: number(value) }))}/></Field>
          <Field label="ناحیهٔ ستون فقرات"><Select value={problem.spinal_region || ''} onChange={(value) => updateProblem(index, { spinal_region: value || null })} placeholder="انتخاب ناحیه"
            options={['گردنی', 'سینه‌ای', 'کمری', 'خاجی']}/></Field>
          <Field label="مهره"><input value={problem.vertebrae ?? ''} onChange={(event) => updateProblem(index, { vertebrae: event.target.value || null })}/></Field>
          <Field label="مشاهدات بالینی"><textarea value={problem.observations ?? ''} onChange={(event) => updateProblem(index, { observations: event.target.value || null })}/></Field>
          <Field label="یادداشت تکمیلی"><textarea value={problem.notes ?? ''} onChange={(event) => updateProblem(index, { notes: event.target.value || null })}/></Field>
        </div></div>)}</section>
    <section className="form-section form-grid"><Field label="تشخیص پزشک"><textarea name="diagnosis" defaultValue={current?.diagnosis ?? ''}/></Field>
      <Field label="یادداشت خصوصی پزشک"><textarea name="private_notes" defaultValue={current?.private_notes ?? ''}/></Field>
      <Field label="یادداشت قابل مشاهده برای بیمار"><textarea name="patient_notes" defaultValue={current?.patient_notes ?? ''}/></Field>
      <DateField caption="تاریخ مراجعهٔ بعدی" name="follow_up" initial={current?.follow_up_date}/></section>
  </ActionForm></Panel>
}
export function Examination({ create = false }: { create?: boolean }) {
  const { id } = useParams()
  const currentId = Number(id)
  const role = useIdentity()?.role
  const canEdit = role === 'DOCTOR' || role === 'SUPER_ADMIN'
  const query = useQuery({ queryKey: ['examination', currentId], enabled: !create, queryFn: ({ signal }) =>
    result(api.GET('/api/v1/examinations/{examination_id}', { ...examinationParam(currentId), signal })) })
  const patient = create ? currentId : query.data?.patient_id
  const record = useQuery({ queryKey: ['record', patient], enabled: Boolean(patient), queryFn: ({ signal }) =>
    result(api.GET('/api/v1/patients/{record_id}', { signal, params: { path: { record_id: patient! } } })) })
  const [action, setAction] = useState<'finalize' | 'prescription' | 'amend'>()
  const cache = useQueryClient()
  const navigate = useNavigate()
  const recorded = [record.data?.first_name, record.data?.last_name].filter(Boolean).join(' ')
  return <Page title={create ? 'معاینهٔ جدید' : 'پروندهٔ معاینه'} actions={patient && <Link className="btn secondary" to={`/admin/patients/${patient}`}>پروندهٔ بیمار</Link>}>
    {recorded && <Panel className="sticky-record"><div className="profile-title"><span className="avatar"><Stethoscope size={23}/></span><div><h2>{recorded}</h2><bdi>{record.data?.record_number}</bdi></div></div>{query.data && <Badge value={query.data.status}/>}</Panel>}
    {create ? <ExamForm patient={currentId}/> : <Load query={query}>{(row) => <>
      {row.status === 'DRAFT' && canEdit ? <ExamForm patient={row.patient_id} current={row}/> : <Panel title="شرح ویزیت">
        <dl className="details">{[['زمان', date(row.visit_at)], ['نوع مراجعه', label(row.visit_type)], ['علت مراجعه', row.reason], ['تشخیص پزشک', row.diagnosis],
          ['مزاج', label(row.primary_temperament)], ['یادداشت قابل مشاهده', row.patient_notes], ['تاریخ پیگیری', date(row.follow_up_date)],
          ...(canEdit ? [['یادداشت خصوصی پزشک', row.private_notes]] : [])].map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{value || '—'}</dd></div>)}</dl>
        {row.treatment_recommendations.map((item, index) => <p key={index}>{label(item.category)} · {item.text}</p>)}
      </Panel>}
      {canEdit && <Panel title="اقدامات معاینه"><div className="actions">{row.status === 'DRAFT'
        ? <button className="btn" onClick={() => setAction('finalize')}>نهایی کردن معاینه</button>
        : <><button className="btn" onClick={() => setAction('prescription')}>ایجاد نسخه</button><button className="btn secondary" onClick={() => setAction('amend')}>اصلاح معاینه</button></>}</div></Panel>}
      {action && <Dialog title={action === 'finalize' ? 'نهایی کردن معاینه' : action === 'prescription' ? 'ایجاد نسخه' : 'اصلاح معاینهٔ نهایی'} close={() => setAction(undefined)}>
        <ActionForm button="تأیید" run={async (form) => {
          if (action === 'prescription') {
            const rx = await result(api.POST('/api/v1/prescriptions', { body: { examination_id: row.id, notes: optional(form, 'notes') } }))
            navigate(`/admin/prescriptions/${rx.id}`); return
          }
          if (action === 'finalize') await result(api.POST('/api/v1/examinations/{examination_id}/finalize', examinationParam(row.id)))
          else await result(api.POST('/api/v1/examinations/{examination_id}/amend', { ...examinationParam(row.id), body: {
            reason: str(form, 'reason'), diagnosis: optional(form, 'diagnosis'), patient_notes: optional(form, 'notes'),
          } }))
          await Promise.all([cache.invalidateQueries({ queryKey: ['examination', row.id] }), cache.invalidateQueries({ queryKey: ['exams'] })]); setAction(undefined)
        }}>
          {action === 'finalize' && <p>تشخیص، مشکلات و توصیه‌ها را مرور کرده‌اید و پیش‌نویس را ذخیره کرده‌اید؟</p>}
          {action === 'amend' && <><Field label="دلیل اصلاح"><textarea name="reason" required/></Field><Field label="تشخیص پزشک"><textarea name="diagnosis" defaultValue={row.diagnosis ?? ''}/></Field></>}
          {action !== 'finalize' && <Field label="یادداشت برای بیمار"><textarea name="notes" defaultValue={action === 'amend' ? row.patient_notes ?? '' : ''}/></Field>}
        </ActionForm></Dialog>}
    </>}</Load>}
  </Page>
}

function instructionFields(medication?: Medication, item?: RxItem) {
  return <div className="form-grid">
    <Field label="تعداد"><input name="quantity" inputMode="numeric" defaultValue={item?.quantity ?? 1} required/></Field>
    <Field label="مقدار مصرف"><input name="dosage" defaultValue={item?.dosage ?? medication?.default_dosage ?? ''} required/></Field>
    <Field label="دفعات مصرف"><input name="frequency" defaultValue={item?.frequency ?? medication?.default_frequency ?? ''} required/></Field>
    <Field label="زمان مصرف"><input name="timing" defaultValue={item?.timing ?? medication?.default_timing ?? ''}/></Field>
    <Field label="مدت مصرف (روز)"><input name="duration" inputMode="numeric" defaultValue={item?.duration_days ?? medication?.default_duration_days ?? ''}/></Field>
    <Field label="روش مصرف"><input name="method" defaultValue={item?.administration_method ?? medication?.default_method ?? ''}/></Field>
    <Field label="توضیحات مصرف"><textarea name="instructions" defaultValue={item?.instructions ?? medication?.default_instructions ?? ''}/></Field>
  </div>
}
function itemBody(form: FormData) {
  return { quantity: int(form, 'quantity'), dosage: str(form, 'dosage'), frequency: str(form, 'frequency'), timing: optional(form, 'timing'),
    duration_days: optionalInt(form, 'duration'), administration_method: optional(form, 'method'), instructions: optional(form, 'instructions') }
}
export function Prescription() {
  const id = Number(useParams().id)
  const cache = useQueryClient()
  const [search, setSearch] = useState('')
  const [medication, setMedication] = useState<Medication>()
  const [editing, setEditing] = useState<RxItem>()
  const [action, setAction] = useState<'finalize' | 'remove' | 'restore'>()
  const [customized, setCustomized] = useState<number[]>([])
  const delayed = useDebounce(search)
  const query = useQuery({ queryKey: ['prescription', id], queryFn: ({ signal }) =>
    result(api.GET('/api/v1/prescriptions/{prescription_id}', { ...prescriptionParam(id), signal })) })
  const options = useQuery({ queryKey: ['medications', 'prescription', delayed], enabled: Boolean(delayed) && query.data?.status === 'DRAFT',
    queryFn: ({ signal }) => result(api.GET('/api/v1/pharmacy/medications', { signal, params: { query: { search: delayed, active: true, limit: 12 } } })) })
  const refresh = () => cache.invalidateQueries({ queryKey: ['prescription', id] })
  return <Page title="نسخهٔ پزشکی"><Load query={query}>{(row) => <>
    <Panel title={`نسخهٔ ${date(row.created_at)}`} actions={<Badge value={row.status}/>}>
      <p><bdi>{row.prescription_number}</bdi> · شناسهٔ نسخه {number(row.id)}</p>
      {row.notes && <p>{row.notes}</p>}
      <PrescriptionItems items={row.items} showPrice action={row.status === 'DRAFT' ? (item) => <div className="row-actions">
        {customized.includes(item.id) && <span className="badge neutral">سفارشی</span>}
        <button className="text-link" onClick={() => setEditing(item)}>ویرایش دستور مصرف</button>
        <button className="text-link" onClick={() => { setEditing(item); setAction('restore') }}>بازنشانی پیش‌فرض</button>
        <button className="text-link danger-text" onClick={() => { setEditing(item); setAction('remove') }}>حذف دارو</button></div> : undefined}/>
      {row.status === 'FINALIZED' && <><DocumentActions id={id} document="prescription"/><div className="print-only"><PrintLayout title="نسخهٔ پزشکی"><p><bdi>{row.prescription_number}</bdi> · {date(row.created_at)}</p><PrescriptionItems items={row.items}/>{row.notes && <p>{row.notes}</p>}</PrintLayout></div>
        <div className="actions"><Link className="btn" to={`/admin/invoices?prescription=${id}`}>ایجاد صورتحساب</Link><Link className="btn secondary" to={`/admin/examinations/${row.examination_id}`}>مشاهدهٔ معاینه</Link></div></>}
    </Panel>
    {row.status === 'DRAFT' && <><Panel title="افزودن دارو"><SearchBox placeholder="جست‌وجوی دارو در داروخانه" value={search} onChange={setSearch}/>
      {delayed && <Load query={options}>{({ items }) => items.length ? <ul className="simple-list">{items.map((item) => <li key={item.id}><button className="text-link" onClick={() => setMedication(item)}>{item.name}</button><span>{toman(item.sale_price)}</span></li>)}</ul> : <Empty/>}</Load>}
    </Panel><button className="btn" disabled={!row.items.length} onClick={() => setAction('finalize')}>نهایی کردن نسخه</button></>}
    {medication && <Dialog title={`افزودن ${medication.name}`} close={() => setMedication(undefined)}><p>قیمت واحد {toman(medication.sale_price)}</p>
      <ActionForm button="افزودن به نسخه" run={async (form) => {
        const body = itemBody(form)
        const added = await result(api.POST('/api/v1/prescriptions/{prescription_id}/items', { ...prescriptionParam(id), body: { medication_id: medication.id, ...body } }))
        if (body.dosage !== medication.default_dosage || body.frequency !== medication.default_frequency || body.instructions !== medication.default_instructions ||
          body.timing !== medication.default_timing || body.administration_method !== medication.default_method || body.duration_days !== medication.default_duration_days) {
          setCustomized((previous) => [...previous, added.id])
        }
        await refresh(); setMedication(undefined); setSearch('')
      }}>{instructionFields(medication)}</ActionForm></Dialog>}
    {editing && !action && <Dialog title="ویرایش دستور مصرف" close={() => setEditing(undefined)}>
      <ActionForm run={async (form) => {
        await result(api.PATCH('/api/v1/prescriptions/{prescription_id}/items/{item_id}', { params: { path: { prescription_id: id, item_id: editing.id } }, body: itemBody(form) }))
        setCustomized((previous) => [...previous, editing.id]); await refresh(); setEditing(undefined)
      }}>{instructionFields(undefined, editing)}</ActionForm></Dialog>}
    {action && <Dialog title={action === 'finalize' ? 'نهایی کردن نسخه' : action === 'remove' ? 'حذف دارو از نسخه' : 'بازنشانی دستور مصرف'} close={() => { setAction(undefined); setEditing(undefined) }}>
      <ActionForm button="تأیید" run={async () => {
        if (action === 'finalize') await result(api.POST('/api/v1/prescriptions/{prescription_id}/finalize', prescriptionParam(id)))
        else if (editing) {
          const options = { params: { path: { prescription_id: id, item_id: editing.id } } }
          if (action === 'remove') await result(api.DELETE('/api/v1/prescriptions/{prescription_id}/items/{item_id}', options))
          else await result(api.POST('/api/v1/prescriptions/{prescription_id}/items/{item_id}/restore-defaults', options))
          setCustomized((previous) => previous.filter((item) => item !== editing.id))
        }
        await refresh(); setAction(undefined); setEditing(undefined)
      }}><p>{action === 'finalize' ? 'نام، تعداد و دستور مصرف داروها بازبینی شده‌اند؟' : editing?.medication_name}</p></ActionForm></Dialog>}
  </>}</Load></Page>
}

export function ClinicalSettings({ problems = false }: { problems?: boolean }) {
  const cache = useQueryClient()
  const [template, setTemplate] = useState<Schema<'TemplateResponse'>>()
  const [category, setCategory] = useState<Schema<'ProblemCategoryResponse'>>()
  const templates = useQuery({ queryKey: ['templates', 'all'], enabled: !problems, queryFn: ({ signal }) =>
    result(api.GET('/api/v1/temperament-templates', { signal, params: { query: { include_inactive: true } } })) })
  const categories = useQuery({ queryKey: ['medical-categories', 'all'], enabled: problems, queryFn: ({ signal }) =>
    result(api.GET('/api/v1/problem-categories', { signal })) })
  const saveCategory = async (form: FormData) => {
    const body = { name: str(form, 'name'), active: form.has('active') }
    if (category) await result(api.PUT('/api/v1/problem-categories/{category_id}', { params: { path: { category_id: category.id } }, body }))
    else await result(api.POST('/api/v1/problem-categories', { body }))
    await cache.invalidateQueries({ queryKey: ['medical-categories'] }); setCategory(undefined)
  }
  const saveTemplate = async (form: FormData) => {
    const body = { temperament: str(form, 'temperament') as Temperament, category: str(form, 'category') as Recommendation['category'],
      text: str(form, 'text'), active: form.has('active') }
    if (template) await result(api.PUT('/api/v1/temperament-templates/{template_id}', { params: { path: { template_id: template.id } }, body }))
    else await result(api.POST('/api/v1/temperament-templates', { body }))
    await cache.invalidateQueries({ queryKey: ['templates'] }); setTemplate(undefined)
  }
  return <Page title={problems ? 'مدیریت مشکلات خاص' : 'مدیریت مزاج‌ها و پرهیزات'} actions={<Link className="btn secondary" to="/admin/settings">تنظیمات مطب</Link>}>
    {problems ? <><Panel title={category ? 'ویرایش دسته‌بندی' : 'افزودن دسته‌بندی'}>
      <ActionForm key={category?.id ?? 'new'} button={category ? 'ذخیرهٔ دسته' : 'ثبت دسته'} success="دسته‌بندی ذخیره شد." run={saveCategory}>
        <Field label="نام دسته"><input name="name" defaultValue={category?.name} required maxLength={100}/></Field>
        <label className="check"><input name="active" type="checkbox" defaultChecked={category?.active ?? true}/> فعال</label>
      </ActionForm></Panel><Panel title="دسته‌های پزشکی"><Load query={categories}>{(rows) => <Table headings={['نام دسته', 'وضعیت', 'عملیات']} rows={rows.map((row) => ({
        key: row.id, cells: [row.name, <Badge value={row.active ? 'فعال' : 'غیرفعال'}/>, <button className="text-link" onClick={() => setCategory(row)}>ویرایش دسته</button>],
      }))}/>}</Load></Panel></> : <><Panel title={template ? 'ویرایش الگو' : 'افزودن الگوی توصیه'}>
        <ActionForm key={template?.id ?? 'new'} button={template ? 'ذخیرهٔ الگو' : 'ثبت الگو'} success="الگوی توصیه ذخیره شد." run={saveTemplate}>
          <div className="form-grid"><Field label="مزاج"><Select name="temperament" value={template?.temperament} options={[...temperaments]}/></Field>
            <Field label="گروه توصیه"><Select name="category" value={template?.category} options={[...recommendationCategories]}/></Field></div>
          <Field label="متن الگو"><textarea name="text" defaultValue={template?.text ?? ''} required maxLength={1000}/></Field>
          <label className="check"><input name="active" type="checkbox" defaultChecked={template?.active ?? true}/> فعال</label>
        </ActionForm></Panel><Panel title="الگوهای ثبت‌شده"><Load query={templates}>{(rows) => <Table headings={['مزاج', 'دسته', 'متن', 'وضعیت', 'عملیات']} rows={rows.map((row) => ({
          key: row.id, cells: [label(row.temperament), label(row.category), row.text, <Badge value={row.active ? 'فعال' : 'غیرفعال'}/>, <button className="text-link" onClick={() => setTemplate(row)}>ویرایش الگو</button>],
        }))}/>}</Load></Panel></>}
  </Page>
}
