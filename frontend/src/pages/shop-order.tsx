import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { ArrowLeft, ArrowRight, Minus, Plus, ShoppingBag, Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Field, str } from '../components/ui'
import { ascii, number, toman } from '../lib/format'
import { apiPrefix } from '../lib/config'
import { requestOtp, resendDelay, type SentCode } from '../lib/otp'
import { OtpVerification } from '../components/otp-verification'
import { useShopCart } from './shop'

function OrderSteps({ active }: { active: number }) {
  return <ol className="shop-order-steps" aria-label="مراحل خرید">
    {['سبد خرید', 'اطلاعات ارسال', 'پرداخت'].map((step, index) => <li key={step} aria-current={active === index ? 'step' : undefined}>
      <span>{number(index + 1)}</span> {step}
    </li>)}
  </ol>
}

function EmptyCart() {
  return <section className="shop-empty shop-cart-empty">
    <ShoppingBag size={36} aria-hidden="true"/>
    <h2>سبد خرید خالی است</h2>
    <Link className="clinic-cta clinic-cta-dark" to="/shop">مشاهدهٔ محصولات <ArrowLeft size={17} aria-hidden="true"/></Link>
  </section>
}

function OrderSummary({ showItems, children }: { showItems?: boolean; children?: ReactNode }) {
  const { count, lines, total } = useShopCart()
  return <aside className="shop-order-panel shop-order-summary" aria-label="خلاصهٔ سفارش">
    <h2>خلاصهٔ سفارش</h2>
    {showItems && <ul className="shop-summary-items">
      {lines.map(({ product, quantity }) => <li key={product.id}>
        <span>{product.name} <small>× {number(quantity)}</small></span>
        <span>{toman(product.price * quantity)}</span>
      </li>)}
    </ul>}
    <dl>
      <div><dt>تعداد کالا</dt><dd>{number(count)}</dd></div>
      <div className="shop-order-total"><dt>جمع کالاها</dt><dd className="shop-price">{toman(total)}</dd></div>
    </dl>
    {children}
  </aside>
}

export function ShopCart() {
  const { lines, changeQuantity } = useShopCart()

  return <section className="clinic-wrap shop-order">
    <OrderSteps active={0}/>
    <div className="shop-order-heading">
      <h1>سبد خرید</h1>
      <Link className="shop-back" to="/shop"><ArrowRight size={17} aria-hidden="true"/> ادامهٔ خرید</Link>
    </div>
    {lines.length ? <div className="shop-order-layout">
      <ul className="shop-order-panel shop-cart-list" aria-label="کالاهای سبد خرید">
        {lines.map(({ product, quantity }) => <li key={product.id} className="shop-cart-line">
          <img src={product.image} width={80} height={80} alt=""/>
          <div className="shop-cart-item">
            <h2>{product.name}</h2>
            <p>{product.size} · {toman(product.price)} برای هر بسته</p>
          </div>
          <div className="shop-quantity" role="group" aria-label={`تعداد ${product.name}`}>
            <button type="button" aria-label={`افزایش تعداد ${product.name}`} onClick={() => changeQuantity(product.id, 1)}><Plus size={16} aria-hidden="true"/></button>
            <span>{number(quantity)}</span>
            <button type="button" aria-label={`کاهش تعداد ${product.name}`} onClick={() => changeQuantity(product.id, -1)}><Minus size={16} aria-hidden="true"/></button>
          </div>
          <strong className="shop-price shop-line-price">{toman(product.price * quantity)}</strong>
          <button type="button" className="shop-remove" aria-label={`حذف ${product.name}`} onClick={() => changeQuantity(product.id, 'remove')}>
            <Trash2 size={18} aria-hidden="true"/>
          </button>
        </li>)}
      </ul>
      <OrderSummary>
        <Link className="clinic-cta clinic-cta-dark wide" to="/shop/checkout">ادامه و اطلاعات ارسال <ArrowLeft size={18} aria-hidden="true"/></Link>
        <p className="shop-order-note">خرید بدون ساخت حساب انجام می‌شود.</p>
      </OrderSummary>
    </div> : <EmptyCart/>}
  </section>
}

function orderKey() {
  const bytes = crypto.getRandomValues(new Uint8Array(16))
  bytes[6] = (bytes[6] & 15) | 64
  bytes[8] = (bytes[8] & 63) | 128
  const hex = Array.from(bytes, (byte) => byte.toString(16).padStart(2, '0')).join('')
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`
}

type CheckoutField = 'firstName' | 'lastName' | 'phone' | 'address'

export function ShopCheckout() {
  const { count, lines, clearCart } = useShopCart()
  const [receipt, setReceipt] = useState<{ id: number; total: number }>()
  const [busy, setBusy] = useState(false)
  const [submitError, setSubmitError] = useState('')
  const [sent, setSent] = useState<SentCode>()
  const [verify, setVerify] = useState(false)
  const retryKey = useRef<{ body: string; key: string } | undefined>(undefined)
  const paymentPreview = Boolean(receipt)
  const [errors, setErrors] = useState<Partial<Record<CheckoutField, string>>>({})
  const paymentHeading = useRef<HTMLHeadingElement>(null)
  const phoneInput = useRef<HTMLInputElement>(null)
  useEffect(() => {
    if (paymentPreview) paymentHeading.current?.focus()
  }, [paymentPreview])

  async function sendCode(phone: string) {
    await requestOtp('/api/v1/shop/orders/verify/request', phone)
    setSent({ mobile: phone, sentAt: Date.now() })
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const values = new FormData(form)
    const phone = ascii(str(values, 'phone')).replace(/[\s()-]/g, '')
    const nextErrors: typeof errors = {}
    if (!str(values, 'firstName')) nextErrors.firstName = 'نام را وارد کنید.'
    if (!str(values, 'lastName')) nextErrors.lastName = 'نام خانوادگی را وارد کنید.'
    if (!/^09[0-9]{9}$/.test(phone)) nextErrors.phone = 'شماره همراه ۱۱ رقمی معتبر وارد کنید.'
    if (!str(values, 'address')) nextErrors.address = 'نشانی ارسال را وارد کنید.'
    setErrors(nextErrors)
    const invalid = Object.keys(nextErrors)[0]
    if (invalid) {
      const field = form.elements.namedItem(invalid)
      if (field instanceof HTMLElement) field.focus()
      return
    }
    if (busy) return
    const body = JSON.stringify({
      first_name: str(values, 'firstName'), last_name: str(values, 'lastName'),
      phone, address: str(values, 'address'),
      items: lines.map(({ product, quantity }) => ({ product_id: Number(product.id), quantity })),
    })
    if (retryKey.current?.body !== body) retryKey.current = { body, key: orderKey() }
    setBusy(true)
    setSubmitError('')
    try {
      if (!verify) {
        if (sent?.mobile !== phone || Date.now() - sent.sentAt >= resendDelay) await sendCode(phone)
        setVerify(true)
        return
      }
      const code = ascii(str(values, 'code'))
      if (!/^[0-9]{6}$/.test(code)) {
        setSubmitError('کد تأیید ۶ رقمی را وارد کنید.')
        return
      }
      const response = await fetch(`${apiPrefix}/shop/orders`, {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'Idempotency-Key': retryKey.current.key },
        body: JSON.stringify({ ...JSON.parse(body), code }),
      })
      if (!response.ok) {
        setSubmitError(response.status === 401 ? 'کد تأیید اشتباه است یا اعتبار آن پایان یافته است.' : response.status === 409
          ? 'موجودی یا وضعیت محصولات تغییر کرده است. سبد خرید را دوباره بررسی کنید.'
          : 'ثبت سفارش ممکن نشد. اطلاعات را بررسی و دوباره تلاش کنید.')
        return
      }
      const result = await response.json() as { id: number; total: number }
      setReceipt(result)
      clearCart()
      retryKey.current = undefined
    } catch (error) {
      setSubmitError(error instanceof Error ? error.message : 'ارتباط برقرار نشد. دوباره تلاش کنید.')
    } finally {
      setBusy(false)
    }
  }

  return <section className="clinic-wrap shop-order">
    <OrderSteps active={paymentPreview ? 2 : 1}/>
    <div className="shop-order-heading">
      <div>
        <h1 ref={paymentHeading} tabIndex={paymentPreview ? -1 : undefined}>{paymentPreview ? 'تأیید سفارش' : verify ? 'تأیید اطلاعات ارسال' : 'اطلاعات ارسال'}</h1>
        {!paymentPreview && !verify && <p>برای ادامهٔ خرید، مشخصات گیرنده را وارد کنید.</p>}
      </div>
      <Link className="shop-back" to="/shop/cart"><ArrowRight size={17} aria-hidden="true"/> بازگشت به سبد</Link>
    </div>
    {receipt ? <div className="shop-order-panel shop-payment-preview" role="status">
      <h2>سفارش ثبت شد</h2>
      <p>شماره سفارش {number(receipt.id)} · {toman(receipt.total)}</p>
      <p>سفارش در انتظار پرداخت است. درگاه پرداخت هنوز فعال نیست.</p>
      <Link className="clinic-cta clinic-cta-dark" to="/shop">بازگشت به فروشگاه</Link>
    </div> : count ? <div className="shop-order-layout">
      <div className="shop-order-panel shop-checkout-panel">
        <form id="shop-guest-checkout" className="form" onSubmit={submit} noValidate onChange={(event) => {
          const field = event.target
          if (!(field instanceof HTMLInputElement || field instanceof HTMLTextAreaElement)) return
          const name = field.name as CheckoutField
          if (field.name === 'code') setSubmitError('')
          if (errors[name]) setErrors((current) => ({ ...current, [name]: undefined }))
        }}>
          <fieldset className="fields otp-details" hidden={verify} disabled={busy}>
            <div className="form-grid">
              <Field label="نام" error={errors.firstName}><input name="firstName" required autoComplete="given-name" aria-invalid={Boolean(errors.firstName)}/></Field>
              <Field label="نام خانوادگی" error={errors.lastName}><input name="lastName" required autoComplete="family-name" aria-invalid={Boolean(errors.lastName)}/></Field>
            </div>
            <Field label="شماره تماس" error={errors.phone}><input ref={phoneInput} name="phone" type="tel" dir="ltr" autoComplete="tel" placeholder="۰۹xxxxxxxxx" required aria-invalid={Boolean(errors.phone)}/></Field>
            <Field label="نشانی کامل ارسال" error={errors.address}><textarea name="address" autoComplete="street-address" rows={4} required aria-invalid={Boolean(errors.address)}/></Field>
          </fieldset>
          {verify && sent && <fieldset className="fields" disabled={busy}>
            <OtpVerification sent={sent} resend={() => sendCode(sent.mobile)} changeNumber={() => {
              setSubmitError('')
              setVerify(false)
              requestAnimationFrame(() => phoneInput.current?.focus())
            }}/>
          </fieldset>}
          {submitError && <p className="notice error" role="alert">{submitError}</p>}
          {verify && <button className="clinic-cta clinic-cta-dark wide" type="submit" disabled={busy}>
            {busy ? 'در حال تأیید…' : 'تأیید و ادامه خرید'} <ArrowLeft size={18} aria-hidden="true"/>
          </button>}
        </form>
      </div>
      <OrderSummary showItems>
        {!verify && <button className="clinic-cta clinic-cta-dark wide" type="submit" form="shop-guest-checkout" disabled={busy}>
          {busy ? 'در حال ارسال کد…' : 'دریافت کد تأیید'} <ArrowLeft size={18} aria-hidden="true"/>
        </button>}
      </OrderSummary>
    </div> : <EmptyCart/>}
  </section>
}
