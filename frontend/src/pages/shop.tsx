import { useEffect, useId, useRef, useState } from 'react'
import { ArrowDown, ArrowLeft, ArrowUpLeft, LayoutGrid, Leaf, Minus, Plus, ShoppingBag } from 'lucide-react'
import { Link, Outlet, useLocation, useOutletContext } from 'react-router-dom'
import { Brand, EnamadSeal } from '../components/layout'
import { Dialog, SearchBox } from '../components/ui'
import { number, toman } from '../lib/format'
import { apiPrefix } from '../lib/config'
import './landing.css'
import './shop.css'
import hero from '../assets/shop/hero.webp'

type Category = { id: number; name: string; active: boolean }
type Product = {
  id: string
  category: number
  name: string
  size: string
  price: number
  stock: number
  image: string
  description: string
}
type CatalogProduct = Omit<Product, 'id' | 'category' | 'image'> & {
  id: number
  category: Category
  image_url: string
}
type Quantities = Record<string, number>
type Cart = {
  lines: { product: Product; quantity: number }[]
  count: number
  total: number
  changeQuantity: (id: string, change: number | 'remove') => void
  clearCart: () => void
}

function ProductDescription({ description }: { description: string }) {
  const [expanded, setExpanded] = useState(false)
  const [overflows, setOverflows] = useState(false)
  const paragraph = useRef<HTMLParagraphElement>(null)
  const id = useId()
  useEffect(() => {
    const element = paragraph.current
    if (!element || expanded) return
    const measure = () => setOverflows(element.scrollHeight > element.clientHeight + 1)
    measure()
    const observer = new ResizeObserver(measure)
    observer.observe(element)
    return () => observer.disconnect()
  }, [description, expanded])
  return <>
    <p ref={paragraph} id={id} className={`shop-detail-description${expanded ? '' : ' collapsed'}`} dir="auto">{description}</p>
    {overflows && <button type="button" className="shop-description-toggle" aria-expanded={expanded} aria-controls={id} onClick={() => setExpanded(!expanded)}>
      {expanded ? 'کمتر' : 'بیشتر…'}
    </button>}
  </>
}

const cartKey = 'hakim-shop-cart'

function readCart(): Quantities {
  try {
    const stored: unknown = JSON.parse(localStorage.getItem(cartKey) ?? '{}')
    if (!stored || typeof stored !== 'object') return {}
    return Object.fromEntries(Object.entries(stored).filter(([id, quantity]) =>
      /^[1-9][0-9]*$/.test(id) && typeof quantity === 'number' && Number.isSafeInteger(quantity) && quantity > 0,
    )) as Quantities
  } catch {
    return {}
  }
}

async function loadCatalog(signal: AbortSignal) {
  const categoriesResponse = await fetch(`${apiPrefix}/shop/categories`, { signal })
  if (!categoriesResponse.ok) throw new Error('catalog')
  const categories = await categoriesResponse.json() as Category[]
  const products: Product[] = []
  let offset = 0
  while (true) {
    const response = await fetch(`${apiPrefix}/shop/products?limit=100&offset=${offset}`, { signal })
    if (!response.ok) throw new Error('catalog')
    const page = await response.json() as { items: CatalogProduct[]; total: number }
    products.push(...page.items.map(({ id, category, image_url, ...product }) => ({
      ...product, id: String(id), category: category.id, image: image_url,
    })))
    offset += page.items.length
    if (!page.items.length || offset >= page.total) break
  }
  return { categories, products }
}

export function useShopCart() {
  return useOutletContext<Cart>()
}

export function ShopLayout() {
  const [quantities, setQuantities] = useState(readCart)
  const [catalog, setCatalog] = useState<{ categories: Category[]; products: Product[] }>()
  const [failed, setFailed] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const { pathname, hash } = useLocation()
  useEffect(() => {
    const controller = new AbortController()
    setFailed(false)
    loadCatalog(controller.signal).then((data) => {
      setCatalog(data)
      setQuantities((current) => Object.fromEntries(data.products.flatMap((product) => {
        const quantity = Math.min(current[product.id] ?? 0, product.stock, 1000)
        return quantity > 0 ? [[product.id, quantity]] : []
      })))
    }).catch(() => { if (!controller.signal.aborted) setFailed(true) })
    return () => controller.abort()
  }, [attempt])
  useEffect(() => {
    if (catalog) {
      try { localStorage.setItem(cartKey, JSON.stringify(quantities)) } catch { /* Storage is optional. */ }
    }
  }, [quantities, catalog])
  useEffect(() => {
    if (!hash) window.scrollTo(0, 0)
  }, [pathname, hash])

  const lines = (catalog?.products ?? []).flatMap((product) => {
    const quantity = quantities[product.id] ?? 0
    return quantity > 0 ? [{ product, quantity }] : []
  })
  const count = lines.reduce((sum, line) => sum + line.quantity, 0)
  const total = lines.reduce((sum, line) => sum + line.quantity * line.product.price, 0)
  function clearCart() { setQuantities({}) }
  function changeQuantity(id: string, change: number | 'remove') {
    setQuantities((current) => {
      const next = { ...current }
      const stock = catalog?.products.find((product) => product.id === id)?.stock ?? 0
      const quantity = change === 'remove' ? 0 : Math.min(stock, 1000, (current[id] ?? 0) + change)
      if (quantity > 0) next[id] = quantity
      else delete next[id]
      return next
    })
  }

  return <div className="clinic-landing shop">
    <a className="clinic-skip" href="#shop-main">پرش به محتوای اصلی</a>
    <header className="clinic-header">
      <div className="clinic-wrap clinic-header-inner">
        <Link to="/" aria-label="حکیم‌باشی، صفحهٔ اصلی"><Brand/></Link>
        <nav className="shop-header-actions" aria-label="فروشگاه">
          <Link className="shop-home-link" to="/">صفحهٔ اصلی <ArrowUpLeft size={16} aria-hidden="true"/></Link>
          <Link className="clinic-entry shop-cart-link" to="/shop/cart">
            <ShoppingBag size={18} aria-hidden="true"/> سبد خرید
            <span className="shop-cart-count" aria-live="polite" aria-label={`${number(count)} کالا`}>{number(count)}</span>
          </Link>
        </nav>
      </div>
    </header>
    <main id="shop-main" tabIndex={-1}>
      {failed ? <section className="clinic-wrap shop-empty" role="alert">
        <p>دریافت محصولات ممکن نشد.</p>
        <button className="btn secondary" onClick={() => setAttempt((value) => value + 1)}>تلاش دوباره</button>
      </section> : !catalog ? <p className="clinic-wrap" role="status">در حال دریافت محصولات…</p> :
        <Outlet context={{ lines, count, total, changeQuantity, clearCart, categories: catalog.categories, products: catalog.products } satisfies Cart & { categories: Category[]; products: Product[] }}/>}
    </main>
    <footer className="clinic-footer">
      <div className="clinic-wrap clinic-footer-inner">
        <Link to="/" aria-label="حکیم‌باشی، صفحهٔ اصلی"><Brand/></Link>
        <EnamadSeal/>
      </div>
    </footer>
  </div>
}

function searchKey(value: string) {
  return value.trim().replace(/ي/g, 'ی').replace(/ك/g, 'ک').replace(/[\s\u200c]+/g, '')
}

function ShopProductQuantity({ product }: { product: Product }) {
  const { lines, changeQuantity } = useShopCart()
  const increase = useRef<HTMLButtonElement>(null)
  const quantity = lines.find((line) => line.product.id === product.id)?.quantity ?? 0
  const canIncrease = quantity < Math.min(product.stock, 1000)
  return <div
    className={quantity ? 'shop-add shop-quantity shop-product-quantity' : 'shop-add'}
    role={quantity ? 'group' : undefined}
    aria-label={quantity ? `تعداد ${product.name} در سبد خرید` : undefined}
  >
    <button type="button" ref={increase} className={quantity ? undefined : 'btn wide'}
      aria-disabled={quantity && !canIncrease ? true : undefined}
      disabled={!product.stock}
      aria-label={quantity ? `افزایش تعداد ${product.name}` : product.stock ? `افزودن ${product.name} به سبد` : `${product.name} ناموجود`}
      onClick={() => { if (canIncrease) changeQuantity(product.id, 1) }}>
      <Plus size={16} aria-hidden="true"/>
      {quantity === 0 && (product.stock ? 'افزودن به سبد' : 'ناموجود')}
    </button>
    {quantity > 0 && <>
      <span>{number(quantity)}</span>
      <button type="button" aria-label={`کاهش تعداد ${product.name}`} onClick={() => {
        if (quantity === 1) increase.current?.focus()
        changeQuantity(product.id, -1)
      }}><Minus size={16} aria-hidden="true"/></button>
    </>}
  </div>
}

export function Shop() {
  const { categories, products } = useOutletContext<Cart & { categories: Category[]; products: Product[] }>()
  const [category, selectCategory] = useState<number | 'all'>('all')
  const [search, setSearch] = useState('')
  const [sort, setSort] = useState('catalog')
  const [selected, setSelected] = useState<Product>()
  const searchTerm = searchKey(search)
  const visible = products.filter((product) =>
    (category === 'all' || product.category === category) &&
    searchKey(product.name + (categories.find((item) => item.id === product.category)?.name ?? '')).includes(searchTerm),
  )
  if (sort === 'price-asc') visible.sort((a, b) => a.price - b.price)
  if (sort === 'price-desc') visible.sort((a, b) => b.price - a.price)

  return <>
      <section className="clinic-wrap shop-hero">
        <div className="shop-hero-copy">
          <h1>فروشگاه <span>حکیم‌باشی</span></h1>
          <p>عسل، عرقیات گیاهی و دمنوش‌ها را ببینید و قیمت و اندازهٔ بسته‌بندی را مقایسه کنید.</p>
          <a className="clinic-cta clinic-cta-light" href="#shop-products">مشاهدهٔ محصولات <ArrowDown size={18} aria-hidden="true"/></a>
        </div>
        <img src={hero} alt="" width={1200} height={800} fetchPriority="high"/>
      </section>

      <section className="clinic-wrap shop-catalog" id="shop-products" aria-labelledby="shop-products-title">
        <div className="shop-section-heading">
          <div>
            <h2 id="shop-products-title">محصولات فروشگاه</h2>
            <p>محصولات و قیمت‌های فروشگاه را مرور کنید.</p>
          </div>
          <SearchBox placeholder="جست‌وجوی محصول" value={search} onChange={setSearch}/>
        </div>

        <div className="shop-filters">
          <div className="shop-categories" role="group" aria-label="دسته‌بندی محصولات">
            <button type="button" aria-pressed={category === 'all'} onClick={() => selectCategory('all')}>
              <LayoutGrid size={17} aria-hidden="true"/> همهٔ محصولات
            </button>
            {categories.map(({ id, name }) => <button key={id} type="button" aria-pressed={category === id} onClick={() => selectCategory(id)}>
              <Leaf size={17} aria-hidden="true"/> {name}
            </button>)}
          </div>
          <label className="shop-sort">
            <span>مرتب‌سازی</span>
            <select value={sort} onChange={(event) => setSort(event.target.value)}>
              <option value="catalog">ترتیب پیش‌فرض</option>
              <option value="price-asc">کمترین قیمت</option>
              <option value="price-desc">بیشترین قیمت</option>
            </select>
          </label>
        </div>

        <p className="shop-count" role="status">{number(visible.length)} محصول</p>
        {visible.length ? <div className="shop-grid">
          {visible.map((product) => (
            <article className="shop-card" key={product.id}>
              <img src={product.image} alt="" width={506} height={506} loading="lazy"/>
              <div className="shop-card-copy">
                <div className="shop-card-meta"><span>{categories.find((item) => item.id === product.category)?.name}</span><span>{product.size}</span></div>
                <h3>{product.name}</h3>
                <div className="shop-card-bottom">
                  <strong className="shop-price">{toman(product.price)}</strong>
                  <button type="button" className="shop-details-link" aria-label={`جزئیات ${product.name}`} onClick={() => setSelected(product)}>
                    جزئیات <ArrowLeft size={15} aria-hidden="true"/>
                  </button>
                </div>
                <ShopProductQuantity product={product}/>
              </div>
            </article>
          ))}
        </div> : <div className="shop-empty">
          <h3>محصولی پیدا نشد</h3>
          <button type="button" className="btn secondary" onClick={() => { selectCategory('all'); setSearch('') }}>پاک کردن فیلترها</button>
        </div>}
      </section>
    {selected && <Dialog title={selected.name} className="shop-detail-dialog" close={() => setSelected(undefined)}>
      <div className="shop-detail-image">
        <img src={selected.image} alt="" width={506} height={506}/>
      </div>
      <div className="shop-detail-scroll" key={selected.id} tabIndex={0} aria-label="محتوای جزئیات محصول">
        <p className="shop-card-meta">{categories.find((item) => item.id === selected.category)?.name} · {selected.size}</p>
        <ProductDescription description={selected.description}/>
      </div>
      <footer className="shop-detail-footer">
        <p className="shop-detail-price"><span>قیمت محصول</span><strong className="shop-price">{toman(selected.price)}</strong></p>
        <ShopProductQuantity product={selected}/>
      </footer>
    </Dialog>}
  </>
}
