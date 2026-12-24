import { CalendarDays, Plus } from 'lucide-react'
import { addDays, date, jalali, number, time, today, weekStart, weekdays } from '../lib/format'
import type { Schema } from '../lib/api'
import { Dialog, Table } from './ui'

type Closure = Schema<'ClosureResponse'>

export const isWholeDayClosure = (item: Closure) => today(new Date(item.starts_at)) !== today(new Date(item.ends_at))
export const closureHours = (item: Closure) => isWholeDayClosure(item)
  ? 'تمام روز' : `${time(item.starts_at)} تا ${time(item.ends_at)}`

export function closuresOnDay(items: Closure[], day: string) {
  return items.filter((item) => today(new Date(item.starts_at)) <= day && today(new Date(Date.parse(item.ends_at) - 1)) >= day)
    .sort((a, b) => Date.parse(a.starts_at) - Date.parse(b.starts_at))
}

export function ClosureCalendar({ month, items, choose }: { month: string; items: Closure[]; choose: (day: string) => void }) {
  return <div className="calendar" role="group" aria-label="تقویم تعطیلات">
    <div className="calendar-weekdays">{weekdays.map((day) => <span className="weekday" key={day}><span>{day}</span><abbr title={day}>{day.slice(0, 1)}</abbr></span>)}</div>
    <div className="calendar-grid">{Array.from({ length: 42 }, (_, index) => {
      const day = addDays(weekStart(month), index)
      const entries = closuresOnDay(items, day)
      const full = entries.some(isWholeDayClosure)
      const caption = full ? 'تعطیلی تمام روز' : entries.length ? `تعطیلی ساعتی${entries.length > 1 ? ` · ${number(entries.length)}` : ''}` : ''
      return <button type="button" className={`day-cell closure-day ${full ? 'has-full' : entries.length ? 'has-hourly' : ''}`} key={day}
        aria-label={`${date(day)}${caption ? `، ${caption}` : ''}`} onClick={() => choose(day)}>
        <span>{number(Number(jalali(day).slice(-2)))}</span>{caption && <small>{caption}</small>}
      </button>
    })}</div>
  </div>
}

export function ClosureDetails({ day, items, close, add, remove }: {
  day: string; items: Closure[]; close: () => void; add: (wholeDay: boolean) => void; remove: (id: number) => void
}) {
  return <Dialog title={`تعطیلی‌های ${date(day)}`} close={close}>
    <Table headings={['نوع', 'ساعت', 'پزشک', 'دلیل', 'عملیات']} rows={closuresOnDay(items, day).map((item) => ({ key: item.id,
      cells: [isWholeDayClosure(item) ? 'تمام روز' : 'ساعتی', closureHours(item), item.doctor_id ? number(item.doctor_id) : 'همهٔ پزشکان', item.reason,
        <button className="text-link danger-text" onClick={() => remove(item.id)}>حذف تعطیلی</button>],
    }))} empty="تعطیلی برای این روز ثبت نشده است."/>
    <button className="btn secondary" onClick={() => add(false)}><Plus size={18}/> افزودن تعطیلی ساعتی</button>
    <button className="btn secondary" onClick={() => add(true)}><Plus size={18}/> افزودن تعطیلی تمام روز</button>
    <button className="btn secondary" onClick={close}><CalendarDays size={18}/> بازگشت به تقویم</button>
  </Dialog>
}
