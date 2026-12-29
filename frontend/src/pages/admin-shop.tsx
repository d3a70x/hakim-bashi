import { useEffect, useState, type ReactNode } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowUpLeft, Boxes, ImageIcon, ListOrdered, Package, Plus, Tags, Truck } from 'lucide-react'
import { Link, NavLink, useParams, useSearchParams } from 'react-router-dom'
import { ActionForm, Badge, Dialog, Empty, Field, int, Load, MoneyInput, Page, Pagination, Panel, SearchBox, Select, str, Table, useDebounce } from '../components/ui'
import { ApiError, api, result, type Schema } from '../lib/api'
import { date, number, time, toman } from '../lib/format'
import './admin-shop.css'

type Category = Schema<'CategoryResponse'>
type Product = Schema<'ProductResponse'>
type Order = Schema<'OrderResponse'>
type Status = Schema<'OrderStatus'>

const pageSize = 20
const stockLimit = 1_000_000_000
const priceLimit = 9_000_000_000_000
const statuses: Record<Status, { title: string; tone: string }> = {
  AWAITING_PAYMENT: { title: 'در انتظار پرداخت', tone: 'warn' },
  PAID: { title: 'پرداخت شده، آمادهٔ ارسال', tone: 'good' },
  SHIPPED: { title: 'ارسال شده', tone: 'neutral' },
}
const productParams = (product_id: number) => ({ path: { product_id } })
const categoryParams = (category_id: number) => ({ path: { category_id } })
const orderParams = (order_id: number) => ({ path: { order_id } })

function ShopPage({ title, actions, children }: { title: string; actions?: ReactNode; children: ReactNode }) {
  return <Page title={title} actions={actions}>
    <nav className="admin-shop-nav" aria-label="بخش‌های مدیریت فروشگاه">
      <NavLink to="/admin/shop" end><Package size={18} aria-hidden="true"/> محصولات</NavLink>
      <NavLink to="/admin/shop/categories"><Tags size={18} aria-hidden="true"/> دسته‌بندی‌ها</NavLink>
      <NavLink to="/admin/shop/orders"><ListOrdered size={18} aria-hidden="true"/> سفارش‌ها</NavLink>
    </nav>
    {children}
  </Page>
}

function useCategories() {
  return useQuery({
    queryKey: ['admin-shop', 'categories'],
    queryFn: ({ signal }) => result(api.GET('/api/v1/admin/shop/categories', { signal })),
  })
}

function useImageUrl(blob?: Blob | File) {
  const [url, setUrl] = useState('')
  useEffect(() => {
    if (!blob) return
    const next = URL.createObjectURL(blob)
    setUrl(next)
    return () => URL.revokeObjectURL(next)
  }, [blob])
  return blob ? url : ''
}

function ProductPhoto({ id }: { id: number }) {
  const image = useQuery({
    queryKey: ['admin-shop', 'image', id],
    queryFn: ({ signal }) => result(api.GET('/api/v1/admin/shop/products/{product_id}/image', {
      params: productParams(id), parseAs: 'blob', signal,
    })),
  })
  const url = useImageUrl(image.data)
  return url ? <img src={url} alt=""/> : <ImageIcon size={22} aria-hidden="true"/>
}

function readImage(file: File) {
  return new Promise<string>((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result))
    reader.onerror = () => reject(new ApiError(422, {}))
    reader.readAsDataURL(file)
  })
}

function ProductForm({ row, categories, save }: {
  row?: Product; categories: Category[]
  save: (body: Schema<'ProductUpdate'>, stock: number) => Promise<void>
}) {
  const [file, setFile] = useState<File>()
  const [fileError, setFileError] = useState('')
  const preview = useImageUrl(file)
  return <ActionForm button={row ? 'ذخیرهٔ تغییرات' : 'ثبت محصول'} disabled={Boolean(fileError)} run={async (form) => {
    const price = int(form, 'price')
    const stock = row ? row.stock : int(form, 'stock')
    if (!Number.isSafeInteger(price) || price < 0 || price > priceLimit || !str(form, 'name') ||
        !Number.isSafeInteger(stock) || stock < 0 || stock > stockLimit) throw new ApiError(422, {})
    await save({
      name: str(form, 'name'), category_id: int(form, 'category'), size: str(form, 'size'),
      description: str(form, 'description'), price, active: form.has('active'),
      image_data: file ? await readImage(file) : undefined,
    }, stock)
  }}>
    <div className="admin-shop-image-field">
      <div className="admin-shop-photo large">{preview ? <img src={preview} alt="پیش‌نمایش تصویر"/> : row ? <ProductPhoto id={row.id}/> : <ImageIcon aria-hidden="true"/>}</div>
      <div>
        <Field label="تصویر محصول" error={fileError || undefined}>
          <input type="file" accept="image/jpeg,image/png,image/webp" required={!row} aria-invalid={Boolean(fileError)} onChange={(event) => {
            const picked = event.target.files?.[0]
            setFileError(picked && (!['image/jpeg', 'image/png', 'image/webp'].includes(picked.type) || picked.size > 2_000_000)
              ? 'یک تصویر JPEG، PNG یا WebP تا ۲ مگابایت انتخاب کنید.' : '')
            setFile(picked && picked.size <= 2_000_000 && ['image/jpeg', 'image/png', 'image/webp'].includes(picked.type) ? picked : undefined)
          }}/>
        </Field>
        <small className="muted">JPEG، PNG یا WebP تا ۲ مگابایت</small>
      </div>
    </div>
    <div className="form-grid">
      <Field label="نام محصول"><input name="name" defaultValue={row?.name} required maxLength={200}/></Field>
      <Field label="دسته‌بندی"><Select name="category" required placeholder="انتخاب دسته‌بندی" value={row && String(row.category.id)}
        options={categories.map((category) => ({ value: String(category.id), title: category.active ? category.name : `${category.name} (غیرفعال)` }))}/></Field>
      <Field label="قیمت (تومان)"><MoneyInput name="price" defaultValue={row?.price} required maxLength={17}/></Field>
      <Field label="اندازهٔ بسته‌بندی"><input name="size" defaultValue={row?.size} maxLength={100} placeholder="مثلاً ۵۰۰ گرم"/></Field>
      {!row && <Field label="موجودی اولیه"><input name="stock" inputMode="numeric" dir="ltr" defaultValue={0} required maxLength={10}/></Field>}
    </div>
    <Field label="توضیحات"><textarea name="description" rows={3} defaultValue={row?.description} maxLength={5000}/></Field>
    <label className="check"><input type="checkbox" name="active" defaultChecked={row?.active ?? true}/> محصول فعال باشد</label>
  </ActionForm>
}

type ProductAction = { kind: 'new' } | { kind: 'edit' | 'stock' | 'delete'; row: Product }

export function ShopProducts() {
  const cache = useQueryClient()
  const categories = useCategories()
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('')
  const [visibility, setVisibility] = useState('')
  const [offset, setOffset] = useState(0)
  const [action, setAction] = useState<ProductAction>()
  const [notice, setNotice] = useState('')
  const delayed = useDebounce(search)
  const products = useQuery({
    queryKey: ['admin-shop', 'products', delayed, category, visibility, offset],
    queryFn: ({ signal }) => result(api.GET('/api/v1/admin/shop/products', { signal, params: { query: {
      search: delayed.trim() || undefined, category_id: category ? Number(category) : undefined,
      active: visibility ? visibility === 'active' : undefined, limit: pageSize, offset,
    } } })),
  })
  function open(next: ProductAction) { setNotice(''); setAction(next) }
  async function complete(message: string) {
    await cache.invalidateQueries({ queryKey: ['admin-shop', 'products'] })
    setNotice(message)
    setAction(undefined)
  }
  return <ShopPage title="محصولات فروشگاه" actions={<>
    <Link className="btn secondary" to="/shop"><ArrowUpLeft size={17} aria-hidden="true"/> مشاهدهٔ فروشگاه</Link>
    <button className="btn" onClick={() => open({ kind: 'new' })}><Plus size={18} aria-hidden="true"/> افزودن محصول</button>
  </>}>
    {notice && <p className="notice good" role="status">{notice}</p>}
    <Panel>
      <div className="actions filters admin-shop-filters">
        <SearchBox placeholder="جست‌وجوی محصول" value={search} onChange={(value) => { setSearch(value); setOffset(0) }}/>
        <Field label="دسته‌بندی"><Select value={category} onChange={(value) => { setCategory(value); setOffset(0) }} placeholder="همهٔ دسته‌ها"
          options={(categories.data ?? []).map((row) => ({ value: String(row.id), title: row.name }))}/></Field>
        <Field label="وضعیت"><Select value={visibility} onChange={(value) => { setVisibility(value); setOffset(0) }} placeholder="همهٔ وضعیت‌ها"
          options={[{ value: 'active', title: 'فعال' }, { value: 'inactive', title: 'غیرفعال' }]}/></Field>
      </div>
      <Load query={products}>{({ items, total }) => <>
        <p className="muted admin-shop-count">{number(total)} محصول</p>
        {items.length ? <ul className="admin-shop-products">{items.map((row) => <li key={row.id} className="admin-shop-product">
          <div className="admin-shop-product-main">
            <div className="admin-shop-photo"><ProductPhoto id={row.id}/></div>
            <div className="admin-shop-product-title"><h2>{row.name}</h2><p>{row.category.name}{row.size && <> · {row.size}</>}</p></div>
            <Badge value={row.active ? 'فعال' : 'غیرفعال'}/>
          </div>
          <dl className="admin-shop-product-metrics">
            <div><dt>قیمت</dt><dd>{toman(row.price)}</dd></div>
            <div><dt>موجودی</dt><dd>{row.stock ? `${number(row.stock)} عدد` : <span className="danger-text">ناموجود</span>}</dd></div>
          </dl>
          {!row.category.active && row.active && <small className="muted">دسته‌بندی غیرفعال است</small>}
          <div className="actions admin-shop-product-actions">
            <button className="btn small secondary" onClick={() => open({ kind: 'edit', row })}>ویرایش</button>
            <button className="btn small secondary" onClick={() => open({ kind: 'stock', row })}><Boxes size={16} aria-hidden="true"/> تغییر موجودی</button>
            <button className="btn small danger" onClick={() => open({ kind: 'delete', row })}>حذف</button>
          </div>
        </li>)}</ul> : <Empty text="محصولی با این فیلترها پیدا نشد."/>}
        {(offset > 0 || total > pageSize) && <Pagination offset={offset} size={pageSize} last={offset + pageSize >= total} onChange={setOffset}/>}
      </>}</Load>
    </Panel>
    {action && (action.kind === 'new' || action.kind === 'edit') &&
      <Dialog title={action.kind === 'new' ? 'افزودن محصول' : 'ویرایش محصول'} close={() => setAction(undefined)}>
        <Load query={categories}>{(rows) => rows.length ? <ProductForm row={action.kind === 'edit' ? action.row : undefined} categories={rows}
          save={async (body, stock) => {
            if (action.kind === 'edit') {
              await result(api.PUT('/api/v1/admin/shop/products/{product_id}', { params: productParams(action.row.id), body }))
              if (body.image_data) await cache.invalidateQueries({ queryKey: ['admin-shop', 'image', action.row.id] })
            } else {
              if (!body.image_data) throw new ApiError(422, {})
              await result(api.POST('/api/v1/admin/shop/products', { body: { ...body, image_data: body.image_data, stock } }))
              setOffset(0)
            }
            await complete(action.kind === 'edit' ? 'تغییرات محصول ذخیره شد.' : 'محصول ثبت شد.')
          }}/> : <div className="stack"><Empty text="برای ثبت محصول ابتدا یک دسته‌بندی بسازید."/>
          <Link className="text-link" to="/admin/shop/categories">رفتن به دسته‌بندی‌ها</Link></div>}</Load>
      </Dialog>}
    {action?.kind === 'stock' && <Dialog title="تغییر موجودی" close={() => setAction(undefined)}>
      <p>{action.row.name} · موجودی فعلی {number(action.row.stock)} عدد</p>
      <ActionForm button="ثبت تغییر موجودی" run={async (form) => {
        const quantity = int(form, 'quantity')
        if (!Number.isSafeInteger(quantity) || quantity <= 0 || quantity > stockLimit) throw new ApiError(422, {})
        await result(api.PATCH('/api/v1/admin/shop/products/{product_id}/stock', {
          params: productParams(action.row.id), body: { quantity_delta: str(form, 'direction') === 'decrease' ? -quantity : quantity },
        }))
        await complete('موجودی محصول به‌روز شد.')
      }}><div className="form-grid">
        <Field label="نوع تغییر"><Select name="direction" options={[{ value: 'increase', title: 'افزایش موجودی' }, { value: 'decrease', title: 'کاهش موجودی' }]}/></Field>
        <Field label="تعداد"><input name="quantity" inputMode="numeric" dir="ltr" required maxLength={10}/></Field>
      </div></ActionForm>
    </Dialog>}
    {action?.kind === 'delete' && <Dialog title="حذف محصول" close={() => setAction(undefined)}>
      <ActionForm button="تأیید حذف محصول" run={async () => {
        await result(api.DELETE('/api/v1/admin/shop/products/{product_id}', { params: productParams(action.row.id) }))
        if (products.data?.items.length === 1 && offset) setOffset(offset - pageSize)
        await complete('محصول از فروشگاه حذف شد.')
      }}><p>«{action.row.name}» از فروشگاه حذف شود؟ سوابق سفارش این محصول حفظ می‌شود.</p></ActionForm>
    </Dialog>}
  </ShopPage>
}

type CategoryAction = { kind: 'new' } | { kind: 'edit' | 'delete'; row: Category }

export function ShopCategories() {
  const cache = useQueryClient()
  const categories = useCategories()
  const [action, setAction] = useState<CategoryAction>()
  const [notice, setNotice] = useState('')
  function open(next: CategoryAction) { setNotice(''); setAction(next) }
  async function complete(message: string) {
    await cache.invalidateQueries({ queryKey: ['admin-shop'] })
    setNotice(message)
    setAction(undefined)
  }
  const editing = action?.kind === 'edit' ? action.row : undefined
  return <ShopPage title="دسته‌بندی‌های فروشگاه" actions={<button className="btn" onClick={() => open({ kind: 'new' })}><Plus size={18} aria-hidden="true"/> افزودن دسته‌بندی</button>}>
    {notice && <p className="notice good" role="status">{notice}</p>}
    <Panel><Load query={categories}>{(rows) => rows.length ? <ul className="simple-list admin-shop-categories">
      {rows.map((row) => <li key={row.id}>
        <div className="admin-shop-category-name"><span className="metric-icon"><Tags size={18} aria-hidden="true"/></span><strong>{row.name}</strong>
          <Badge value={row.active ? 'فعال' : 'غیرفعال'}/></div>
        <div className="actions">
          <button className="btn small secondary" onClick={() => open({ kind: 'edit', row })}>ویرایش</button>
          <button className="btn small danger" onClick={() => open({ kind: 'delete', row })}>حذف</button>
        </div>
      </li>)}
    </ul> : <Empty text="هنوز دسته‌بندی‌ای ثبت نشده است."/>}</Load></Panel>
    {action && action.kind !== 'delete' && <Dialog title={editing ? 'ویرایش دسته‌بندی' : 'افزودن دسته‌بندی'} close={() => setAction(undefined)}>
      <ActionForm button={editing ? 'ذخیرهٔ تغییرات' : 'ثبت دسته‌بندی'} run={async (form) => {
        const body = { name: str(form, 'name'), active: form.has('active') }
        if (editing) await result(api.PUT('/api/v1/admin/shop/categories/{category_id}', { params: categoryParams(editing.id), body }))
        else await result(api.POST('/api/v1/admin/shop/categories', { body }))
        await complete(editing ? 'تغییرات دسته‌بندی ذخیره شد.' : 'دسته‌بندی ثبت شد.')
      }}>
        <Field label="نام دسته‌بندی"><input name="name" required maxLength={100} defaultValue={editing?.name}/></Field>
        <label className="check"><input name="active" type="checkbox" defaultChecked={editing?.active ?? true}/> دسته‌بندی فعال باشد</label>
        <p className="muted">محصولات دسته‌بندی غیرفعال در فروشگاه نمایش داده نمی‌شوند.</p>
      </ActionForm>
    </Dialog>}
    {action?.kind === 'delete' && <Dialog title="حذف دسته‌بندی" close={() => setAction(undefined)}>
      <ActionForm button="تأیید حذف دسته‌بندی" run={async () => {
        await result(api.DELETE('/api/v1/admin/shop/categories/{category_id}', { params: categoryParams(action.row.id) }))
        await complete('دسته‌بندی حذف شد.')
      }}><p>«{action.row.name}» حذف شود؟</p></ActionForm>
    </Dialog>}
  </ShopPage>
}

function OrderBadge({ status }: { status: Status }) {
  const { title, tone } = statuses[status]
  return <span className={`badge ${tone}`}>{title}</span>
}

const orderTabs = [
  { title: 'همهٔ سفارش‌ها', status: '' },
  { title: 'در انتظار پرداخت', status: 'AWAITING_PAYMENT' },
  { title: 'آمادهٔ ارسال', status: 'PAID' },
  { title: 'ارسال شده', status: 'SHIPPED' },
] as const

export function ShopOrders() {
  const [params, setParams] = useSearchParams()
  const status = orderTabs.find((tab) => tab.status === params.get('status'))?.status || undefined
  const offset = Number(params.get('offset')) || 0
  const currentOffset = Number.isSafeInteger(offset) && offset > 0 && offset <= 1_000_000 && offset % pageSize === 0 ? offset : 0
  const orders = useQuery({
    queryKey: ['admin-shop', 'orders', status, currentOffset],
    queryFn: ({ signal }) => result(api.GET('/api/v1/admin/shop/orders', {
      signal, params: { query: { status, limit: pageSize, offset: currentOffset } },
    })),
  })
  return <ShopPage title="سفارش‌های فروشگاه">
    <Panel>
      <div className="tabs" role="group" aria-label="فیلتر وضعیت سفارش">
        {orderTabs.map((tab) => <button key={tab.status} type="button" className={(status ?? '') === tab.status ? 'active' : undefined}
          aria-pressed={(status ?? '') === tab.status} onClick={() => setParams(tab.status ? { status: tab.status } : {})}>{tab.title}</button>)}
      </div>
      <Load query={orders}>{({ items, total }) => <>
        <p className="muted admin-shop-count">{number(total)} سفارش</p>
        <Table headings={['سفارش', 'گیرنده', 'زمان ثبت', 'مبلغ', 'وضعیت', 'عملیات']} empty="سفارشی در این وضعیت وجود ندارد."
          rows={items.map((row) => ({
            key: row.id, cells: [number(row.id), `${row.first_name} ${row.last_name}`, <span className="admin-shop-keep">{date(row.created_at)} · {time(row.created_at)}</span>,
              <span className="admin-shop-keep">{toman(row.total)}</span>, <OrderBadge status={row.status}/>,
              <Link className="text-link admin-shop-keep" to={{ pathname: `/admin/shop/orders/${row.id}`, search: params.toString() }}
                aria-label={`جزئیات سفارش ${number(row.id)}`}>جزئیات سفارش</Link>],
          }))}/>
        {(currentOffset > 0 || total > pageSize) && <Pagination offset={currentOffset} size={pageSize} last={currentOffset + pageSize >= total}
          onChange={(next) => setParams({ ...(status ? { status } : {}), ...(next ? { offset: String(next) } : {}) })}/>}
      </>}</Load>
    </Panel>
  </ShopPage>
}

function OrderDetails({ row }: { row: Order }) {
  return <>
    <div className="admin-shop-order-layout">
      <Panel title="اطلاعات ارسال">
        <dl className="details compact">
          <div><dt>گیرنده</dt><dd>{row.first_name} {row.last_name}</dd></div>
          <div><dt>شماره تماس</dt><dd><a className="text-link" href={`tel:${row.phone}`}><bdi dir="ltr">{row.phone}</bdi></a></dd></div>
          <div><dt>نشانی ارسال</dt><dd>{row.address}</dd></div>
        </dl>
      </Panel>
      <Panel title="وضعیت سفارش" actions={<OrderBadge status={row.status}/>}>
        <dl className="details">
          <div><dt>زمان ثبت</dt><dd>{date(row.created_at)} · {time(row.created_at)}</dd></div>
          <div><dt>مبلغ سفارش</dt><dd>{toman(row.total)}</dd></div>
          {row.paid_at && <div><dt>زمان تأیید پرداخت</dt><dd>{date(row.paid_at)} · {time(row.paid_at)}</dd></div>}
          {row.payment_reference && <div><dt>مرجع پرداخت</dt><dd><bdi>{row.payment_reference}</bdi></dd></div>}
          {row.shipped_at && <div><dt>زمان تأیید ارسال</dt><dd>{date(row.shipped_at)} · {time(row.shipped_at)}</dd></div>}
        </dl>
      </Panel>
    </div>
    <Panel title="اقلام سفارش">
      <Table headings={['محصول', 'تعداد', 'قیمت واحد', 'جمع']} rows={row.items.map((item) => ({
        key: item.product_id, cells: [item.product_name, number(item.quantity), toman(item.unit_price), toman(item.unit_price * item.quantity)],
      }))}/>
      <div className="admin-shop-order-total"><span>مبلغ کل</span><strong>{toman(row.total)}</strong></div>
    </Panel>
  </>
}

export function ShopOrderDetail() {
  const id = Number(useParams().id)
  const [params] = useSearchParams()
  const cache = useQueryClient()
  const [action, setAction] = useState<'pay' | 'ship'>()
  const [notice, setNotice] = useState('')
  const invalid = !Number.isSafeInteger(id) || id < 1
  const order = useQuery({
    queryKey: ['admin-shop', 'order', id],
    enabled: !invalid,
    queryFn: ({ signal }) => result(api.GET('/api/v1/admin/shop/orders/{order_id}', { params: orderParams(id), signal })),
  })
  return <ShopPage title={invalid ? 'سفارش پیدا نشد' : `سفارش ${number(id)}`} actions={<>
    <Link className="btn secondary" to={{ pathname: '/admin/shop/orders', search: params.toString() }}>بازگشت به سفارش‌ها</Link>
    {order.data?.status === 'AWAITING_PAYMENT' && <button className="btn" onClick={() => setAction('pay')}>ثبت پرداخت دستی</button>}
    {order.data?.status === 'PAID' && <button className="btn" onClick={() => setAction('ship')}><Truck size={18} aria-hidden="true"/> تأیید ارسال</button>}
  </>}>
    {notice && <p className="notice good" role="status">{notice}</p>}
    {invalid ? <Empty text="شمارهٔ سفارش معتبر نیست."/> : <Load query={order}>{(row) => <OrderDetails row={row}/>}</Load>}
    {action && <Dialog title={action === 'pay' ? 'ثبت پرداخت دستی' : 'تأیید ارسال سفارش'} close={() => setAction(undefined)}>
      <ActionForm button={action === 'pay' ? 'تأیید پرداخت' : 'ثبت ارسال'} run={async (form) => {
        const updated = action === 'pay'
          ? await result(api.POST('/api/v1/admin/shop/orders/{order_id}/confirm-payment', {
            params: orderParams(id), body: { reference: str(form, 'reference') },
          }))
          : await result(api.POST('/api/v1/admin/shop/orders/{order_id}/confirm-shipment', { params: orderParams(id) }))
        cache.setQueryData(['admin-shop', 'order', id], updated)
        await Promise.all(['orders', 'products'].map((key) => cache.invalidateQueries({ queryKey: ['admin-shop', key] })))
        setAction(undefined)
        setNotice(action === 'pay' ? 'پرداخت ثبت شد و موجودی محصولات کاهش یافت.' : 'ارسال سفارش تأیید شد.')
      }}>{action === 'pay' ? <>
        <p>پس از دریافت مبلغ {toman(order.data?.total ?? 0)}، مرجع پرداخت را وارد کنید. با تأیید پرداخت، تعداد اقلام از موجودی کم می‌شود.</p>
        <Field label="مرجع پرداخت"><input name="reference" required maxLength={120}/></Field>
      </> : <p>اگر بسته را ارسال کرده‌اید، ارسال سفارش را تأیید کنید.</p>}
      </ActionForm>
    </Dialog>}
  </ShopPage>
}
