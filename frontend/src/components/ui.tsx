import { useEffect, useRef, useState, type FormEvent, type InputHTMLAttributes, type ReactNode } from 'react'
import { AlertCircle, CalendarDays, ChevronLeft, ChevronRight, ClipboardList, LoaderCircle, Search, X } from 'lucide-react'
import { ApiError } from '../lib/api'
import { addDays, amountDigits, ascii, date, formatAmount, gregorian, jalali, jalaliMonthStart, label, monthLabel, number, numeric, today, weekStart, weekdays } from '../lib/format'

export function Page({ title, summary, actions, children }: { title: string; summary?: string; actions?: ReactNode; children: ReactNode }) {
  return <section className="page"><header className="page-heading"><div><h1>{title}</h1>{summary && <p>{summary}</p>}</div>{actions && <div className="actions">{actions}</div>}</header>{children}</section>
}
export function Panel({ title, children, actions, className = '' }: { title?: string; children: ReactNode; actions?: ReactNode; className?: string }) {
  return <section className={`panel ${className}`}>{(title || actions) && <header className="panel-heading">{title && <h2>{title}</h2>}{actions}</header>}{children}</section>
}
export function Field({ label: name, children, error }: { label: string; children: ReactNode; error?: string }) {
  return <label className="field"><span>{name}</span>{children}{error && <small className="field-error" role="alert">{error}</small>}</label>
}
export const Input = (props: InputHTMLAttributes<HTMLInputElement>) => <input {...props} />
export function MoneyInput({ defaultValue = '', ...props }: Omit<InputHTMLAttributes<HTMLInputElement>, 'type' | 'value' | 'defaultValue'> & { defaultValue?: string | number }) {
  return <input {...props} type="text" dir="ltr" inputMode="numeric" defaultValue={formatAmount(defaultValue)} onChange={(event) => {
    const input = event.currentTarget
    const digitsBefore = amountDigits(input.value.slice(0, input.selectionStart ?? input.value.length)).length
    const formatted = formatAmount(input.value)
    input.value = formatted
    let position = 0, digits = 0
    while (position < formatted.length && digits < digitsBefore) {
      if (formatted[position] !== ' ') digits++
      position++
    }
    input.setSelectionRange(position, position)
    props.onChange?.(event)
  }}/>
}
export function Select({ name, options, value, onChange, required, placeholder }: {
  name?: string; options: (string | { value: string; title: string })[]; value?: string; onChange?: (value: string) => void; required?: boolean; placeholder?: string
}) {
  const values = options.map((item) => typeof item === 'string' ? { value: item, title: label(item) } : item)
  return <select name={name} defaultValue={onChange ? undefined : value} value={onChange ? value : undefined} onChange={(event) => onChange?.(event.target.value)} required={required}>
    {placeholder && <option value="">{placeholder}</option>}{values.map(({ value, title }) => <option key={value} value={value}>{title}</option>)}
  </select>
}
export function DateField({ name, caption, initial, required, onChange }: { name: string; caption: string; initial?: string | null; required?: boolean; onChange?: (value: string) => void }) {
  const [value, setValue] = useState(initial ? jalali(initial) : '')
  const [open, setOpen] = useState(false)
  const [month, setMonth] = useState(() => jalaliMonthStart(initial || today()))
  const [yearText, setYearText] = useState('')
  const input = useRef<HTMLInputElement>(null)
  function change(text: string) {
    setValue(text)
    input.current?.setCustomValidity(!text || gregorian(text) ? '' : 'تاریخ شمسی معتبر وارد کنید.')
    onChange?.(gregorian(text) || '')
  }
  return <><Field label={caption} error={value && !gregorian(value) ? 'تاریخ شمسی معتبر وارد کنید.' : undefined}>
    <span className="date-input">
      <input ref={input} name={name} dir="ltr" inputMode="numeric" placeholder="۱۴۰۵/۰۱/۰۱" required={required} value={value}
        onChange={(event) => change(event.target.value)} />
      <button type="button" className="icon-btn" aria-label="باز کردن تقویم شمسی" onClick={() => {
        const selected = jalaliMonthStart(gregorian(value) || today())
        setMonth(selected); setYearText(jalali(selected).slice(0, 4)); setOpen(true)
      }}><CalendarDays size={18}/></button>
    </span>
  </Field>
  {open && <Dialog title={caption} close={() => setOpen(false)}>
    <div className="calendar-toolbar"><button type="button" className="icon-btn" aria-label="ماه قبل" onClick={() => { const next = jalaliMonthStart(month, -1); setMonth(next); setYearText(jalali(next).slice(0, 4)) }}><ChevronRight size={20}/></button>
      <h3>{monthLabel(month)}</h3><button type="button" className="icon-btn" aria-label="ماه بعد" onClick={() => { const next = jalaliMonthStart(month, 1); setMonth(next); setYearText(jalali(next).slice(0, 4)) }}><ChevronLeft size={20}/></button></div>
    <div className="form-grid">
      <Field label="سال شمسی"><input dir="ltr" inputMode="numeric" value={yearText} maxLength={4}
        onChange={(event) => {
          const text = ascii(event.target.value).replace(/\D/g, '')
          setYearText(text)
          if (text.length === 4) {
            const next = gregorian(`${text}-${jalali(month).slice(5, 7)}-01`)
            if (next) setMonth(next)
          }
        }}/></Field>
      <Field label="ماه شمسی"><select value={jalali(month).slice(5, 7)} onChange={(event) => {
        const next = gregorian(`${jalali(month).slice(0, 4)}-${event.target.value}-01`)
        if (next) setMonth(next)
      }}>{['فروردین','اردیبهشت','خرداد','تیر','مرداد','شهریور','مهر','آبان','آذر','دی','بهمن','اسفند'].map((title, index) =>
        <option key={title} value={String(index + 1).padStart(2, '0')}>{title}</option>)}</select></Field>
    </div>
    <div className="calendar-weekdays">{weekdays.map((day) => <span className="weekday" key={day}><span>{day}</span><abbr title={day}>{day.slice(0, 1)}</abbr></span>)}</div>
    <div className="calendar-grid">{Array.from({ length: 42 }, (_, index) => {
      const day = addDays(weekStart(month), index)
      const current = jalali(day)
      return <button type="button" className={`day-cell ${gregorian(value) === day ? 'selected' : 'open'}`}
        aria-label={date(day)} key={day} disabled={!current.startsWith(jalali(month).slice(0, 7))}
        onClick={() => { change(current); setOpen(false); input.current?.focus() }}>{number(Number(current.slice(-2)))}</button>
    })}</div>
  </Dialog>}</>
}

export function Badge({ value }: { value?: string | null }) {
  const tone = ['APPROVED', 'CONFIRMED', 'COMPLETED', 'PAID', 'FINALIZED', 'فعال'].includes(value ?? '') ? 'good'
    : ['SUSPENDED', 'REJECTED', 'CANCELLED', 'NO_SHOW', 'غیرفعال'].includes(value ?? '') ? 'danger'
    : ['PENDING', 'PARTIALLY_PAID', 'DRAFT', 'UNPAID'].includes(value ?? '') ? 'warn' : 'neutral'
  return <span className={`badge ${tone}`}>{label(value)}</span>
}
export function Pending() { return <div role="status" className="skeleton"><LoaderCircle className="spin" size={20}/> در حال دریافت اطلاعات…</div> }
export function Empty({ text = 'موردی برای نمایش وجود ندارد.' }: { text?: string }) { return <div className="empty"><ClipboardList size={26}/><p>{text}</p></div> }
export function ErrorState({ error, retry }: { error: unknown; retry?: () => void }) {
  const message = error instanceof ApiError ? error.message : 'امکان انجام درخواست وجود ندارد. دوباره تلاش کنید.'
  return <div className="notice error" role="alert"><AlertCircle size={18}/><div>{message}
    {error instanceof ApiError && error.status === 422 && error.problem.errors && <ul>{error.problem.errors.map((item, index) => {
      const field = Array.isArray(item.location) ? item.location.at(-1) : null
      return <li key={index}>{typeof field === 'string' ? fieldNames[field] || 'یکی از فیلدها' : 'یکی از فیلدها'} را بررسی کنید.</li>
    })}</ul>}</div>{retry && <button className="btn small secondary" onClick={retry}>تلاش دوباره</button>}</div>
}
const fieldNames: Record<string, string> = { first_name: 'نام', last_name: 'نام خانوادگی', mobile: 'تلفن همراه', birth_date: 'تاریخ تولد', password: 'رمز عبور', doctor_id: 'پزشک', patient_id: 'بیمار', starts_at: 'ساعت شروع', ends_at: 'ساعت پایان', reason: 'دلیل', name: 'نام', code: 'کد', quantity: 'تعداد', amount: 'مبلغ', sale_price: 'قیمت' }

export function Load<T>({ query, children }: { query: { data?: T; isPending: boolean; isError: boolean; error: unknown; refetch: () => unknown }; children: (data: T) => ReactNode }) {
  if (query.isPending) return <Pending />
  if (query.isError) return <ErrorState error={query.error} retry={() => void query.refetch()} />
  return query.data === undefined ? <Empty/> : children(query.data)
}
export function Table({ headings, rows, empty }: { headings: string[]; rows: { key: number | string; cells: ReactNode[] }[]; empty?: string }) {
  if (!rows.length) return <Empty text={empty}/>
  return <div className="table-scroll" tabIndex={0} role="region" aria-label="جدول اطلاعات"><table><thead><tr>{headings.map((heading) => <th scope="col" key={heading}>{heading}</th>)}</tr></thead><tbody>
    {rows.map((row) => <tr key={row.key}>{row.cells.map((cell, index) => <td key={index}>{cell}</td>)}</tr>)}
  </tbody></table></div>
}
export function SearchBox({ value, onChange, placeholder = 'جست‌وجو…' }: { value: string; onChange: (value: string) => void; placeholder?: string }) {
  return <label className="search-field"><Search size={18}/><input aria-label={placeholder} placeholder={placeholder} value={value} onChange={(event) => onChange(event.target.value)} /></label>
}
export function Pagination({ offset, size, last, onChange }: { offset: number; size: number; last: boolean; onChange: (offset: number) => void }) {
  return <div className="pagination"><button className="btn small secondary" disabled={!offset} onClick={() => onChange(Math.max(offset - size, 0))}><ChevronRight size={16}/> قبلی</button>
    <span>صفحهٔ {number(Math.floor(offset / size) + 1)}</span><button className="btn small secondary" disabled={last} onClick={() => onChange(offset + size)}>بعدی <ChevronLeft size={16}/></button></div>
}
export function Dialog({ title, close, children, className }: { title: string; close: () => void; children: ReactNode; className?: string }) {
  const node = useRef<HTMLDialogElement>(null)
  useEffect(() => { node.current?.showModal() }, [])
  return <dialog ref={node} className={className} aria-label={title} onCancel={(event) => { event.preventDefault(); close() }}>
    <header className="panel-heading"><h2>{title}</h2><button className="icon-btn" type="button" aria-label="بستن" onClick={close}><X size={20}/></button></header>{children}</dialog>
}
export function ActionForm({ run, children, button = 'ذخیره', success, onSuccess, warnUnsaved = false, disabled = false, destructive = false, extraAction }: {
  run: (values: FormData) => Promise<unknown>; children?: ReactNode; button?: string; success?: string; onSuccess?: (value: unknown) => void; warnUnsaved?: boolean; disabled?: boolean; destructive?: boolean; extraAction?: { label: string; value: string }
}) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<unknown>(null)
  const [saved, setSaved] = useState(false)
  const [dirty, setDirty] = useState(false)
  useUnsaved(warnUnsaved && dirty)
  useEffect(() => {
    if (!saved) return
    const hide = setTimeout(() => setSaved(false), 4500)
    return () => clearTimeout(hide)
  }, [saved])
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy || disabled) return
    const values = new FormData(event.currentTarget, event.nativeEvent instanceof SubmitEvent ? event.nativeEvent.submitter : undefined)
    setBusy(true); setError(null); setSaved(false)
    try { const response = await run(values); setSaved(true); setDirty(false); onSuccess?.(response) }
    catch (failure) { setError(failure) }
    finally { setBusy(false) }
  }
  return <form className="form" onSubmit={(event) => void submit(event)} onChange={() => { setDirty(true); setSaved(false) }}>
    <fieldset disabled={busy} className="fields">{children}</fieldset>
    {error !== null && <ErrorState error={error}/>}
    {saved && success && <div className="notice good toast" role="status">{success}</div>}
    <div className="actions"><button type="submit" className={destructive ? 'btn danger' : 'btn'} disabled={busy || disabled}>{busy && <LoaderCircle size={16} className="spin"/>}{button}</button>{extraAction && <button type="submit" className="btn secondary" name="next" value={extraAction.value} disabled={busy || disabled}>{extraAction.label}</button>}</div>
  </form>
}
export function useUnsaved(active: boolean) {
  useEffect(() => {
    if (!active) return
    const warn = (event: BeforeUnloadEvent) => { event.preventDefault(); event.returnValue = '' }
    const warnLink = (event: MouseEvent) => {
      const link = event.target instanceof Element && event.target.closest('a[href]')
      if (link && !event.ctrlKey && !event.metaKey && !window.confirm('تغییرات ذخیره نشده‌اند. از این صفحه خارج می‌شوید؟')) {
        event.preventDefault(); event.stopPropagation()
      }
    }
    window.addEventListener('beforeunload', warn)
    document.addEventListener('click', warnLink, true)
    return () => { window.removeEventListener('beforeunload', warn); document.removeEventListener('click', warnLink, true) }
  }, [active])
}
export function useDebounce(value: string) {
  const [output, setOutput] = useState(value)
  useEffect(() => { const timer = setTimeout(() => setOutput(value.trim()), 300); return () => clearTimeout(timer) }, [value])
  return output
}
export const str = (form: FormData, key: string) => String(form.get(key) ?? '').trim()
export const optional = (form: FormData, key: string) => str(form, key) || null
export const int = (form: FormData, key: string) => numeric(str(form, key))
export const optionalInt = (form: FormData, key: string) => str(form, key) ? int(form, key) : null
export const dateValue = (form: FormData, key: string) => gregorian(str(form, key)) ?? null
export const timeValue = (form: FormData, key: string) => ascii(str(form, key))
export const todayJalali = () => jalali(today())
