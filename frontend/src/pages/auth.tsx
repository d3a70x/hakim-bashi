import { useRef, useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Eye, EyeOff, Hourglass, KeyRound, UserRound } from 'lucide-react'
import { z } from 'zod'
import { api, ApiError, result, session } from '../lib/api'
import { ascii, mobile } from '../lib/format'
import { ActionForm, Badge, ErrorState, Field, str } from '../components/ui'
import { useIdentity } from '../components/session'
import { requestOtp, resendDelay, type SentCode } from '../lib/otp'
import { OtpVerification } from '../components/otp-verification'

function Password({ name, autoComplete = 'new-password', minLength = 12 }: { name: string; autoComplete?: string; minLength?: number }) {
  const [visible, setVisible] = useState(false)
  return <span className="date-input"><input aria-label={name === 'password_confirmation' ? 'تکرار رمز عبور' : 'رمز عبور'} name={name} dir="ltr" type={visible ? 'text' : 'password'} required minLength={minLength} maxLength={200} autoComplete={autoComplete}/>
    <button className="icon-btn" type="button" aria-label={visible ? 'پنهان کردن رمز عبور' : 'نمایش رمز عبور'} onClick={() => setVisible(!visible)}>{visible ? <EyeOff size={19}/> : <Eye size={19}/>}</button></span>
}
const staffLogin = z.object({ identifier: z.string().trim().min(1, 'نام کاربری را وارد کنید.').max(80), password: z.string().min(1, 'رمز عبور را وارد کنید.') })
const patientLogin = staffLogin.extend({ identifier: z.string().refine((value) => /^09\d{9}$/.test(mobile(value)), 'شماره همراه ۱۱ رقمی معتبر وارد کنید.') })

export function Login({ admin = false }: { admin?: boolean }) {
  const identity = useIdentity()
  const navigate = useNavigate()
  const location = useLocation()
  const [show, setShow] = useState(false)
  const [failure, setFailure] = useState<unknown>(null)
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<z.input<typeof staffLogin>>({ resolver: zodResolver(admin ? staffLogin : patientLogin) })
  if (identity) return <Navigate replace to={identity.role === 'PATIENT' ? '/patient/dashboard' : '/admin/dashboard'}/>
  const field = admin ? 'نام کاربری' : 'شماره تلفن همراه'
  return <div className="auth-card">
    <span className="auth-icon">{admin ? <KeyRound size={25}/> : <UserRound size={25}/>}</span>
    <h1>{admin ? 'ورود کارکنان' : 'ورود به حساب'}</h1>
    <p>{admin ? 'با نام کاربری وارد شوید.' : 'برای مشاهدهٔ مشاوره‌های خود وارد شوید.'}</p>
    <form className="form" noValidate onSubmit={handleSubmit(async (values) => {
      setFailure(null)
      try {
        const pair = admin
          ? await result(api.POST('/api/v1/auth/admin/login', { body: { username: values.identifier, password: values.password } }))
          : await result(api.POST('/api/v1/auth/patients/login', { body: { mobile: mobile(values.identifier), password: values.password } }))
        await session.login(pair)
        const next = (location.state as { next?: string } | null)?.next
        navigate(next?.startsWith(admin ? '/admin/' : '/patient/') ? next : admin ? '/admin/dashboard' : '/patient/dashboard', { replace: true })
      } catch (error) {
        setFailure(error)
        if (!admin && error instanceof ApiError && error.problem.detail === 'This account is awaiting approval.') navigate('/registration-status', { state: { status: 'PENDING' } })
      }
    })}>
      <Field label={field} error={errors.identifier?.message}><input {...register('identifier')} dir="ltr" autoComplete="username" inputMode={admin ? 'text' : 'tel'} placeholder={admin ? '' : '۰۹xxxxxxxxx'}/></Field>
      <Field label="رمز عبور" error={errors.password?.message}><span className="date-input"><input {...register('password')} dir="ltr" type={show ? 'text' : 'password'} autoComplete="current-password"/>
        <button className="icon-btn" type="button" aria-label={show ? 'پنهان کردن رمز عبور' : 'نمایش رمز عبور'} onClick={() => setShow(!show)}>{show ? <EyeOff size={19}/> : <Eye size={19}/>}</button></span></Field>
      {failure !== null && <ErrorState error={failure}/>}
      <Link to="/forgot-password" className="text-link">رمز عبور را فراموش کرده‌ام</Link>
      <button type="submit" className="btn wide" disabled={isSubmitting}>{isSubmitting ? 'در حال ورود…' : 'ورود'}</button>
    </form>
    <div className="auth-links">{admin ? <Link to="/login">ورود</Link> : <Link to="/register">ساخت حساب</Link>}</div>
  </div>
}
export function Register() {
  const navigate = useNavigate()
  const [sent, setSent] = useState<SentCode>()
  const [verify, setVerify] = useState(false)
  const phoneInput = useRef<HTMLInputElement>(null)
  async function sendCode(phone: string) {
    await requestOtp('/api/v1/auth/patients/register/request', phone)
    setSent({ mobile: phone, sentAt: Date.now() })
  }
  return <div className="auth-card"><h1>ثبت‌نام</h1><p>پس از تأیید مطب می‌توانید وارد حساب خود شوید.</p>
    <ActionForm button={verify ? 'تأیید و ثبت‌نام' : 'دریافت کد تأیید'} run={async (form) => {
      const phone = mobile(str(form, 'mobile'))
      if (!/^09\d{9}$/.test(phone) || form.get('password') !== form.get('password_confirmation')) {
        throw new ApiError(422, { errors: [{ location: [!/^09\d{9}$/.test(phone) ? 'mobile' : 'password'] }] })
      }
      const details = {
        first_name: str(form, 'first_name'), last_name: str(form, 'last_name'), mobile: phone,
        referrer_name: str(form, 'referrer_name') || null,
        password: String(form.get('password')), password_confirmation: String(form.get('password_confirmation')),
      }
      if (verify) {
        const response = await result(api.POST('/api/v1/auth/patients/register', {
          body: { ...details, code: str(form, 'code') },
        }))
        navigate('/registration-status', { replace: true, state: { status: response.user.status } })
      } else {
        if (sent?.mobile !== phone || Date.now() - sent.sentAt >= resendDelay) await sendCode(phone)
        setVerify(true)
      }
    }}>
      <div className="fields otp-details" hidden={verify}>
        <div className="form-grid"><Field label="نام"><input name="first_name" required maxLength={100} autoComplete="given-name"/></Field><Field label="نام خانوادگی"><input name="last_name" required maxLength={100} autoComplete="family-name"/></Field></div>
        <Field label="شماره تلفن همراه"><input ref={phoneInput} name="mobile" dir="ltr" inputMode="tel" autoComplete="tel" required/></Field>
        <Field label="نام معرف"><input name="referrer_name" maxLength={200}/></Field>
        <Field label="رمز عبور"><Password name="password" minLength={1}/></Field><Field label="تکرار رمز عبور"><Password name="password_confirmation" minLength={1}/></Field>
      </div>
      {verify && sent && <OtpVerification sent={sent} resend={() => sendCode(sent.mobile)} changeNumber={() => {
        setVerify(false)
        requestAnimationFrame(() => phoneInput.current?.focus())
      }}/>}
    </ActionForm><div className="auth-links"><Link to="/login">بازگشت به ورود</Link></div></div>
}
export function RegistrationStatus() {
  const state = useLocation().state as { status?: string } | null
  const status = state?.status
  return <div className="auth-card"><span className="auth-icon"><Hourglass size={25}/></span><h1>وضعیت عضویت</h1>
    {status && <Badge value={status}/>}<p>{status === 'PENDING' ? 'درخواست شما ثبت شده است. پس از تأیید دوباره وارد شوید.' : 'برای بررسی دسترسی خود وارد شوید یا وضعیت عضویت را پیگیری کنید.'}</p>
    <Link className="btn wide" to="/login">بازگشت به ورود</Link></div>
}
export function Recovery({ reset = false }: { reset?: boolean }) {
  const navigate = useNavigate()
  const { state } = useLocation()
  const sent = state as SentCode | null
  if (reset && !sent?.mobile) return <Navigate to="/forgot-password" replace/>
  return <div className="auth-card"><h1>{reset ? 'تنظیم رمز عبور جدید' : 'بازیابی رمز عبور'}</h1>
    {!reset && <p>شماره تلفن حساب خود را وارد کنید.</p>}
    <ActionForm key={reset ? 'reset' : 'request'} button={reset ? 'ثبت رمز جدید' : 'دریافت کد تأیید'} run={async (form) => {
      const phone = reset && sent ? sent.mobile : mobile(str(form, 'mobile'))
      if (!/^09\d{9}$/.test(phone)) throw new ApiError(422, { errors: [{ location: ['mobile'] }] })
      if (reset) {
        await result(api.POST('/api/v1/auth/recovery/complete', { body: {
          mobile: phone, code: ascii(str(form, 'code')), new_password: String(form.get('password')),
        } }))
        navigate('/login', { replace: true })
      } else {
        if (sent?.mobile === phone && Date.now() - sent.sentAt < resendDelay) {
          navigate('/reset-password', { state: sent })
        } else {
          await requestOtp('/api/v1/auth/recovery/request', phone)
          navigate('/reset-password', { state: { mobile: phone, sentAt: Date.now() } satisfies SentCode })
        }
      }
    }}>
      {reset && sent ? <>
        <OtpVerification sent={sent}
          resend={async () => {
            await requestOtp('/api/v1/auth/recovery/request', sent.mobile)
            navigate('/reset-password', { replace: true, state: { ...sent, sentAt: Date.now() } satisfies SentCode })
          }}
          changeNumber={() => navigate('/forgot-password', { state: sent })}/>
        <Field label="رمز عبور جدید"><Password name="password"/></Field>
      </> : <Field label="شماره تلفن همراه"><input name="mobile" dir="ltr" inputMode="tel" autoComplete="tel" required defaultValue={sent?.mobile}/></Field>}
    </ActionForm><div className="auth-links"><Link to="/login">بازگشت به ورود</Link></div></div>
}
