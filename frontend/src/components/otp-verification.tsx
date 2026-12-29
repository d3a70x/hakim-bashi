import { useEffect, useId, useRef, useState } from 'react'
import { MessageSquareText, RotateCw, Timer } from 'lucide-react'
import { ApiError } from '../lib/api'
import { ascii, number } from '../lib/format'
import { resendDelay, type SentCode } from '../lib/otp'
import { ErrorState } from './ui'
import './otp-verification.css'

export function OtpVerification({ sent, resend, changeNumber }: {
  sent: SentCode
  resend: () => Promise<unknown>
  changeNumber: () => void
}) {
  const [sentAt, setSentAt] = useState(sent.sentAt)
  const [now, setNow] = useState(Date.now)
  const [code, setCode] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<unknown>(null)
  const [notice, setNotice] = useState('')
  const input = useRef<HTMLInputElement>(null)
  const id = useId()
  const seconds = Math.max(0, Math.ceil((sentAt + resendDelay - now) / 1000))

  useEffect(() => { input.current?.focus() }, [])
  useEffect(() => {
    if (seconds === 0) return
    const timer = window.setTimeout(() => setNow(Date.now()), 1000)
    return () => window.clearTimeout(timer)
  }, [now, seconds])

  async function sendAgain() {
    if (busy || seconds > 0) return
    setBusy(true)
    setError(null)
    setNotice('')
    try {
      await resend()
      setSentAt(Date.now())
      setNow(Date.now())
      setCode('')
      setNotice('کد جدید ارسال شد.')
      input.current?.focus()
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 429) {
        setSentAt(Date.now())
        setNow(Date.now())
      }
      setError(failure)
    } finally {
      setBusy(false)
    }
  }

  return <div className="otp-verification">
    <div className="otp-header">
      <span className="otp-icon"><MessageSquareText size={23} aria-hidden="true"/></span>
      <div>
        <h2>تأیید شماره همراه</h2>
        <p id={`${id}-hint`}>کد ۶ رقمی پیامک‌شده به <bdi>{sent.mobile.replace(/[0-9]/g, (digit) => number(Number(digit)))}</bdi> را وارد کنید.</p>
      </div>
    </div>
    <label className="otp-label" htmlFor={id}>کد تأیید</label>
    <input ref={input} className="otp-input" id={id} name="code" dir="ltr" type="text"
      inputMode="numeric" autoComplete="one-time-code" aria-describedby={`${id}-hint`}
      required pattern="[0-9]{6}" placeholder="– – – – – –" value={code}
      onChange={(event) => {
        setNotice('')
        setCode(ascii(event.currentTarget.value).replace(/[^0-9]/g, '').slice(0, 6))
      }}/>
    <div className="otp-actions">
      {seconds > 0
        ? <span className="otp-timer"><Timer size={16} aria-hidden="true"/> ارسال دوباره تا {number(seconds)} ثانیه</span>
        : <button className="otp-link" type="button" disabled={busy} onClick={() => void sendAgain()}>
          <RotateCw size={16} aria-hidden="true"/>{busy ? 'در حال ارسال…' : 'ارسال دوباره کد'}
        </button>}
      <button className="otp-link" type="button" disabled={busy} onClick={changeNumber}>ویرایش شماره</button>
    </div>
    {notice && <p className="otp-notice" role="status">{notice}</p>}
    {error !== null && <ErrorState error={error}/>}
  </div>
}
