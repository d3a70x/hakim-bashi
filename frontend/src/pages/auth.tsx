import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Eye, EyeOff, Hourglass, KeyRound, UserRound } from 'lucide-react'
import { z } from 'zod'
import { api, ApiError, result, session } from '../lib/api'
import { ascii, mobile } from '../lib/format'
import { ActionForm, Badge, DateField, dateValue, ErrorState, Field, Select, str } from '../components/ui'
import { useIdentity } from '../components/session'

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
    <h1>{admin ? 'ورود کارکنان' : 'ورود به پنل بیمار'}</h1>
    <p>{admin ? 'با نام کاربری مطب وارد شوید.' : 'برای مشاهدهٔ نوبت‌ها و نسخه‌های خود وارد شوید.'}</p>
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
    <div className="auth-links">{admin ? <Link to="/login">ورود بیمار</Link> : <Link to="/register">ساخت حساب بیمار</Link>}</div>
  </div>
}
export function Register() {
  const navigate = useNavigate()
  return <div className="auth-card"><h1>ثبت‌نام بیمار</h1><p>پس از تأیید مطب می‌توانید وارد حساب خود شوید.</p>
    <ActionForm button="ارسال درخواست عضویت" run={async (form) => {
      const birth = dateValue(form, 'birth_date')
      const phone = mobile(str(form, 'mobile'))
      if (!birth || !/^09\d{9}$/.test(phone) || form.get('password') !== form.get('password_confirmation')) {
        throw new ApiError(422, { errors: [{ location: [!birth ? 'birth_date' : !/^09\d{9}$/.test(phone) ? 'mobile' : 'password'] }] })
      }
      const response = await result(api.POST('/api/v1/auth/patients/register', { body: {
        first_name: str(form, 'first_name'), last_name: str(form, 'last_name'), mobile: phone, birth_date: birth,
        marital_status: str(form, 'marital_status'), referrer_name: str(form, 'referrer_name') || null,
        password: String(form.get('password')), password_confirmation: String(form.get('password_confirmation')),
      } }))
      navigate('/registration-status', { replace: true, state: { status: response.user.status } })
    }}>
      <div className="form-grid"><Field label="نام"><input name="first_name" required maxLength={100} autoComplete="given-name"/></Field><Field label="نام خانوادگی"><input name="last_name" required maxLength={100} autoComplete="family-name"/></Field></div>
      <Field label="شماره تلفن همراه"><input name="mobile" dir="ltr" inputMode="tel" autoComplete="tel" required/></Field>
      <DateField caption="تاریخ تولد شمسی" name="birth_date" required/>
      <Field label="وضعیت تأهل"><Select name="marital_status" options={['unspecified', 'single', 'married']}/></Field>
      <Field label="نام معرف"><input name="referrer_name" maxLength={200}/></Field>
      <Field label="رمز عبور"><Password name="password" minLength={1}/></Field><Field label="تکرار رمز عبور"><Password name="password_confirmation" minLength={1}/></Field>
    </ActionForm><div className="auth-links"><Link to="/login">بازگشت به ورود</Link></div></div>
}
export function RegistrationStatus() {
  const state = useLocation().state as { status?: string } | null
  const status = state?.status
  return <div className="auth-card"><span className="auth-icon"><Hourglass size={25}/></span><h1>وضعیت عضویت</h1>
    {status && <Badge value={status}/>}<p>{status === 'PENDING' ? 'درخواست شما ثبت شده است. پس از تأیید مطب دوباره وارد شوید.' : 'برای بررسی دسترسی خود وارد شوید یا وضعیت عضویت را از مطب پیگیری کنید.'}</p>
    <Link className="btn wide" to="/login">بازگشت به ورود</Link></div>
}
export function Recovery({ reset = false }: { reset?: boolean }) {
  const navigate = useNavigate()
  const { state } = useLocation()
  return <div className="auth-card"><h1>{reset ? 'تنظیم رمز عبور جدید' : 'بازیابی رمز عبور'}</h1><p>{reset ? 'کد پیامک‌شده و رمز جدید را وارد کنید.' : 'شماره تلفن حساب خود را وارد کنید.'}</p>
    <ActionForm button={reset ? 'ثبت رمز جدید' : 'درخواست کد'} run={async (form) => {
      const phone = mobile(str(form, 'mobile'))
      if (!/^09\d{9}$/.test(phone)) throw new ApiError(422, { errors: [{ location: ['mobile'] }] })
      if (reset) {
        await result(api.POST('/api/v1/auth/recovery/complete', { body: {
          mobile: phone, code: ascii(str(form, 'code')), new_password: String(form.get('password')),
        } }))
        navigate('/login', { replace: true })
      } else {
        await result(api.POST('/api/v1/auth/recovery/request', { body: { mobile: phone } }))
        navigate('/reset-password', { state: { mobile: phone } })
      }
    }}>
      <Field label="شماره تلفن همراه"><input name="mobile" dir="ltr" inputMode="tel" required defaultValue={(state as { mobile?: string } | null)?.mobile}/></Field>
      {reset && <><Field label="کد تأیید"><input name="code" dir="ltr" inputMode="numeric" minLength={6} maxLength={6} required autoComplete="one-time-code"/></Field><Field label="رمز عبور جدید"><Password name="password"/></Field></>}
    </ActionForm><div className="auth-links"><Link to="/login">بازگشت به ورود</Link>{reset && <Link to="/forgot-password">درخواست دوبارهٔ کد</Link>}</div></div>
}
