import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Plus } from 'lucide-react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ApiError, api, result, type Schema } from '../lib/api'
import { date, label, number, numeric, toman } from '../lib/format'
import { useIdentity } from '../components/session'
import { ActionForm, Badge, Dialog, Empty, Field, int, Load, MoneyInput, optional, Page, Pagination, Panel, SearchBox, Select, str, Table, useDebounce } from '../components/ui'

type Medication = Schema<'MedicationResponse'>
const medParam = (id: number) => ({ params: { path: { medication_id: id } } })
function categoryChoices(categories: Schema<'MedicationCategoryResponse'>[], current?: number) {
  return categories.filter((row) => row.active || row.id === current).map((row) => ({ value: String(row.id), title: row.name }))
}
export function Pharmacy() {
  const role = useIdentity()?.role
  const canEdit = role !== 'RECEPTIONIST'
  const cache = useQueryClient()
  const [offset, setOffset] = useState(0)
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('')
  const [mode, setMode] = useState('')
  const [dialog, setDialog] = useState<'bulk' | 'categories'>()
  const [editingCategory, setEditingCategory] = useState<number>()
  const [deletingCategory, setDeletingCategory] = useState<number>()
  const [chosen, setChosen] = useState<Medication[]>([])
  const delayed = useDebounce(search)
  const categories = useQuery({ queryKey: ['medication-categories'], queryFn: ({ signal }) => result(api.GET('/api/v1/pharmacy/categories', { signal })) })
  const medications = useQuery({ queryKey: ['medications', delayed, category, mode, offset], queryFn: ({ signal }) =>
    result(api.GET('/api/v1/pharmacy/medications', { signal, params: { query: {
      search: delayed || undefined, category_id: category ? Number(category) : undefined,
      active: ['active', 'low'].includes(mode) ? true : mode === 'disabled' ? false : undefined, low_stock: mode === 'low' || undefined, limit: 20, offset,
    } } })) })
  return <Page title="مدیریت داروخانه" summary="فهرست داروها، قیمت‌ها و موجودی" actions={canEdit && <>
    <button className="btn secondary" onClick={() => setDialog('categories')}>دسته‌بندی‌ها</button><button className="btn secondary" disabled={!chosen.length} onClick={() => setDialog('bulk')}>تغییر گروهی قیمت{chosen.length > 0 && ` (${number(chosen.length)})`}</button>
    <Link className="btn" to="/admin/pharmacy/medications/new"><Plus size={18}/> افزودن دارو</Link></>}>
    <Panel><div className="actions filters"><SearchBox placeholder="نام یا کد دارو" value={search} onChange={(value) => { setSearch(value); setOffset(0) }}/>
      <Field label="دسته‌بندی"><Select value={category} onChange={(value) => { setCategory(value); setOffset(0) }} placeholder="همه" options={categoryChoices(categories.data ?? [])}/></Field>
      <Field label="وضعیت"><Select value={mode} onChange={(value) => { setMode(value); setOffset(0) }} placeholder="همه" options={[
        { value: 'active', title: 'فعال' }, { value: 'disabled', title: 'غیرفعال' }, { value: 'low', title: 'کم‌موجودی' },
      ]}/></Field></div>
      <Load query={medications}>{({ items, total }) => <><Table headings={[...(canEdit ? ['انتخاب'] : []), 'دارو', 'کد', 'دسته', 'قیمت', 'موجودی', 'وضعیت', 'عملیات']} rows={items.map((item) => ({
        key: item.id, cells: [...(canEdit ? [<input type="checkbox" aria-label={`انتخاب ${item.name}`} checked={chosen.some((row) => row.id === item.id)} onChange={(event) => setChosen(event.target.checked ? [...chosen, item] : chosen.filter((row) => row.id !== item.id))}/>] : []),
          <strong>{item.name}</strong>, <bdi>{item.code}</bdi>, item.category_name, toman(item.sale_price), number(item.stock_quantity),
          <Badge value={item.active ? 'فعال' : 'غیرفعال'}/>, <Link className="text-link" to={`/admin/pharmacy/medications/${item.id}`}>جزئیات دارو</Link>],
      }))}/><Pagination offset={offset} size={20} last={offset + 20 >= total} onChange={setOffset}/></>}</Load></Panel>
    {dialog === 'bulk' && <Dialog title="تغییر گروهی قیمت" close={() => setDialog(undefined)}><ActionForm button="تأیید قیمت‌ها" run={async (form) => {
      await result(api.POST('/api/v1/pharmacy/medications/bulk-price', { body: { items: chosen.map((row) => ({ medication_id: row.id, sale_price: int(form, String(row.id)) })) } }))
      await cache.invalidateQueries({ queryKey: ['medications'] }); setChosen([]); setDialog(undefined)
    }}>{chosen.map((row) => <Field label={`${row.name} (تومان)`} key={row.id}><MoneyInput name={String(row.id)} defaultValue={row.sale_price} required/></Field>)}</ActionForm></Dialog>}
    {dialog === 'categories' && <Dialog title="دسته‌بندی داروها" close={() => setDialog(undefined)}><Load query={categories}>{(rows) => <div className="stack">
      <ActionForm button="افزودن دسته" success="دسته‌بندی ایجاد شد." run={async (form) => {
        await result(api.POST('/api/v1/pharmacy/categories', { body: { name: str(form, 'name'), active: true } }))
        await cache.invalidateQueries({ queryKey: ['medication-categories'] })
      }}><Field label="نام دسته‌بندی"><input name="name" required maxLength={100}/></Field></ActionForm>
      <ul className="simple-list category-list">{rows.map((row) => <li key={row.id}>
        <div className="category-row">
          <strong>{row.name}</strong>
          <div className="category-actions">
            <button type="button" className="btn" onClick={() => { setEditingCategory(editingCategory === row.id ? undefined : row.id); setDeletingCategory(undefined) }}>{editingCategory === row.id ? 'انصراف' : 'ویرایش'}</button>
            <button type="button" className="btn" onClick={() => { setDeletingCategory(row.id); setEditingCategory(undefined) }}>حذف</button>
            <ActionForm button={row.active ? 'غیرفعال کردن' : 'فعال کردن'} run={async () => {
              await result(api.PATCH('/api/v1/pharmacy/categories/{category_id}', { params: { path: { category_id: row.id }, query: { active: !row.active } } }))
              await cache.invalidateQueries({ queryKey: ['medication-categories'] })
            }}/>
          </div>
        </div>
        {editingCategory === row.id && <ActionForm button="ذخیرهٔ نام" run={async (form) => {
          await result(api.PUT('/api/v1/pharmacy/categories/{category_id}', { params: { path: { category_id: row.id } }, body: { name: str(form, 'name'), active: row.active } }))
          await Promise.all(['medication-categories', 'medications', 'medication'].map((key) => cache.invalidateQueries({ queryKey: [key] })))
          setEditingCategory(undefined)
        }}><Field label="نام دسته‌بندی"><input name="name" defaultValue={row.name} required maxLength={100}/></Field></ActionForm>}
        {deletingCategory === row.id && <ActionForm button="تأیید حذف دسته‌بندی" run={async () => {
          await result(api.DELETE('/api/v1/pharmacy/categories/{category_id}', { params: { path: { category_id: row.id } } }))
          if (category === String(row.id)) { setCategory(''); setOffset(0) }
          await cache.invalidateQueries({ queryKey: ['medication-categories'] })
          setDeletingCategory(undefined)
        }}><p>دسته‌بندی «{row.name}» حذف شود؟</p><button type="button" className="text-link" onClick={() => setDeletingCategory(undefined)}>انصراف</button></ActionForm>}
      </li>)}</ul></div>}</Load></Dialog>}
  </Page>
}
function MedicationFields({ row, categories }: { row?: Medication; categories: Schema<'MedicationCategoryResponse'>[] }) {
  return <div className="form-grid">
    <Field label="نام دارو"><input name="name" defaultValue={row?.name} required/></Field>
    <Field label="دسته‌بندی"><Select name="category_id" options={categoryChoices(categories, row?.category_id)} required placeholder="انتخاب دسته‌بندی" value={row && String(row.category_id)}/></Field>
    <Field label="شکل دارویی"><input name="pharmaceutical_form" defaultValue={row?.pharmaceutical_form} required/></Field>
    <Field label="واحد"><input name="unit" defaultValue={row?.unit} required/></Field>
    <Field label="قیمت (تومان)"><MoneyInput name="sale_price" defaultValue={row?.sale_price ?? ''} readOnly={Boolean(row)} required/></Field>
    <Field label="موجودی اولیه"><input name="stock_quantity" inputMode="numeric" defaultValue={row?.stock_quantity ?? 0} readOnly={Boolean(row)} required/></Field>
    <Field label="آستانهٔ کم‌موجودی"><input name="low_stock_threshold" inputMode="numeric" defaultValue={row?.low_stock_threshold ?? 0} required/></Field>
    <Field label="مقدار مصرف پیش‌فرض"><input name="default_dosage" defaultValue={row?.default_dosage} required/></Field>
    <Field label="زمان مصرف"><input name="default_timing" defaultValue={row?.default_timing ?? ''}/></Field>
    <Field label="توضیحات تکمیلی"><textarea name="additional_instructions" defaultValue={row?.additional_instructions ?? ''}/></Field>
    <Field label="شرح دارو"><textarea name="description" defaultValue={row?.description ?? ''}/></Field>
  </div>
}
function medicationWrite(form: FormData): Schema<'MedicationWrite'> {
  return { name: str(form, 'name'), category_id: int(form, 'category_id'),
    pharmaceutical_form: str(form, 'pharmaceutical_form'), unit: str(form, 'unit'), sale_price: int(form, 'sale_price'),
    stock_quantity: int(form, 'stock_quantity'), low_stock_threshold: int(form, 'low_stock_threshold'),
    default_dosage: str(form, 'default_dosage'), default_timing: optional(form, 'default_timing'),
    additional_instructions: optional(form, 'additional_instructions'), description: optional(form, 'description') }
}
type History = {
  prices: { id: number; old_price: number; new_price: number; created_at: string }[]
  movements: { id: number; movement_type: string; quantity_delta: number; note: string; created_at: string }[]
}
export function MedicationDetail({ create = false }: { create?: boolean }) {
  const id = Number(useParams().id)
  const canEdit = useIdentity()?.role !== 'RECEPTIONIST'
  const navigate = useNavigate()
  const cache = useQueryClient()
  const [action, setAction] = useState<'price' | 'stock' | 'active'>()
  const categories = useQuery({ queryKey: ['medication-categories'], queryFn: ({ signal }) => result(api.GET('/api/v1/pharmacy/categories', { signal })) })
  const medication = useQuery({ queryKey: ['medications', 'detail', id], enabled: !create, queryFn: async ({ signal }) => {
    for (let offset = 0; ; offset += 100) {
      const page = await result(api.GET('/api/v1/pharmacy/medications', { signal, params: { query: { limit: 100, offset } } }))
      const match = page.items.find((item) => item.id === id)
      if (match) return match
      if (offset + page.items.length >= page.total || !page.items.length) throw new ApiError(404, {})
    }
  } })
  const history = useQuery({ queryKey: ['medications', 'history', id], enabled: !create && !!medication.data, queryFn: async ({ signal }) =>
    await result(api.GET('/api/v1/pharmacy/medications/{medication_id}/history', { ...medParam(id), signal })) as History })
  function form(row?: Medication) {
    return <Load query={categories}>{(items) => items.some((item) => item.active) || row ? <ActionForm warnUnsaved button={row ? 'ذخیرهٔ تغییرات' : 'ثبت دارو'} success="مشخصات دارو ثبت شد." run={async (values) => {
      const body = medicationWrite(values)
      const saved = row ? await result(api.PUT('/api/v1/pharmacy/medications/{medication_id}', { ...medParam(id), body }))
        : await result(api.POST('/api/v1/pharmacy/medications', { body }))
      await cache.invalidateQueries({ queryKey: ['medications'] })
      if (!row) navigate(`/admin/pharmacy/medications/${saved.id}`)
    }}><MedicationFields row={row} categories={items}/></ActionForm> : <Empty text="ابتدا در داروخانه یک دسته‌بندی فعال ایجاد کنید."/>}</Load>
  }
  return <Page title={create ? 'افزودن دارو' : medication.data?.name || 'جزئیات دارو'} actions={<Link className="btn secondary" to="/admin/pharmacy">بازگشت به داروخانه</Link>}>
    {create ? <Panel title="مشخصات دارو">{form()}</Panel> : <Load query={medication}>{(row) => <>
      <Panel title="اطلاعات دارو" actions={<Badge value={row.active ? 'فعال' : 'غیرفعال'}/>}><dl className="details"><div><dt>کد دارو</dt><dd><bdi>{row.code}</bdi></dd></div><div><dt>قیمت</dt><dd>{toman(row.sale_price)}</dd></div><div><dt>موجودی</dt><dd>{number(row.stock_quantity)}</dd></div><div><dt>دستور مصرف</dt><dd>{[row.default_dosage, row.default_frequency, row.default_method].filter(Boolean).join(' · ')}</dd></div></dl>
        <div className="actions">{canEdit && <button className="btn secondary" onClick={() => setAction('price')}>تغییر قیمت</button>}
          <button className="btn secondary" onClick={() => setAction('stock')}>اصلاح موجودی</button>
          {canEdit && <button className="btn secondary" onClick={() => setAction('active')}>{row.active ? 'غیرفعال کردن دارو' : 'فعال کردن دارو'}</button>}</div>
      </Panel>
      {canEdit && <Panel title="ویرایش دارو"><div key={row.updated_at}>{form(row)}</div></Panel>}
      <Panel title="تاریخچهٔ قیمت و موجودی"><Load query={history}>{(data) => <><Table headings={['تاریخ تغییر', 'قیمت قبلی', 'قیمت جدید']} rows={data.prices.map((entry) => ({ key: entry.id, cells: [date(entry.created_at), toman(entry.old_price), toman(entry.new_price)] }))}/>
        <Table headings={['تاریخ', 'نوع', 'تغییر موجودی', 'توضیحات']} rows={data.movements.map((entry) => ({ key: entry.id, cells: [date(entry.created_at), label(entry.movement_type), number(entry.quantity_delta), entry.note] }))}/></>}</Load></Panel>
      {action && <Dialog title={action === 'price' ? 'تغییر قیمت' : action === 'stock' ? 'اصلاح موجودی' : 'تغییر وضعیت دارو'} close={() => setAction(undefined)}>
        <ActionForm button="تأیید تغییر" run={async (values) => {
          if (action === 'price') await result(api.POST('/api/v1/pharmacy/medications/{medication_id}/price', { ...medParam(id), body: { sale_price: int(values, 'price') } }))
          else if (action === 'stock') await result(api.POST('/api/v1/pharmacy/medications/{medication_id}/stock', { ...medParam(id), body: { quantity_delta: numeric(str(values, 'quantity')), note: str(values, 'note') } }))
          else await result(api.PATCH('/api/v1/pharmacy/medications/{medication_id}/active', { params: { path: { medication_id: id }, query: { active: !row.active } } }))
          await cache.invalidateQueries({ queryKey: ['medications'] }); setAction(undefined)
        }}>
          {action === 'price' && <Field label="قیمت جدید (تومان)"><MoneyInput name="price" defaultValue={row.sale_price} required/></Field>}
          {action === 'stock' && <><Field label="مقدار تغییر (افزایش مثبت، کاهش منفی)"><input name="quantity" inputMode="text" required/></Field><Field label="دلیل تغییر"><textarea name="note" required/></Field></>}
          {action === 'active' && <p>وضعیت داروی «{row.name}» تغییر کند؟</p>}
        </ActionForm></Dialog>}
    </>}</Load>}</Page>
}
