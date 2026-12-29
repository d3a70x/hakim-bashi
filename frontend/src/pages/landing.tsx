import { ArrowDown, ArrowLeft, ArrowUpLeft, CalendarDays, ChevronDown, FileText, ShoppingBag, Sprout, UserRound } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Brand } from '../components/layout'
import { useIdentity } from '../components/session'
import hero from '../assets/clinic-hero.webp'
import './landing.css'

const steps = [
  { title: 'وارد حساب شوید', detail: 'اگر حساب ندارید، درخواست عضویت ثبت کنید. پس از تأیید درخواست می‌توانید وارد شوید.' },
  { title: 'روز و ساعت مراجعه را انتخاب کنید', detail: 'تقویم شمسی ساعت‌های آزاد را نشان می‌دهد. زمان مناسب خود را انتخاب و مشاوره را تأیید کنید.' },
  { title: 'مشاوره و سوابق خود را پیگیری کنید', detail: 'جزئیات مشاوره، سوابق مشاوره و نسخه‌های نهایی از پنل شما در دسترس‌اند.' },
]

const questions = [
  { question: 'برای رزرو مشاوره باید حساب داشته باشم؟', answer: 'بله. برای رزرو اینترنتی ابتدا ثبت‌نام کنید و پس از تأیید درخواست، با شمارهٔ همراهتان وارد حساب شوید.' },
  { question: 'می‌توانم زمان مشاوره‌ام را تغییر دهم؟', answer: 'از بخش «مشاوره‌های من» می‌توانید در مهلت تعیین‌شده، مشاوره خود را جابه‌جا یا لغو کنید.' },
  { question: 'نسخهٔ مشاوره را از کجا ببینم؟', answer: 'بعد از نهایی شدن نسخه، آن را در بخش «نسخه‌های من» ببینید یا فایل PDF آن را دانلود کنید.' },
]

export function Landing() {
  const identity = useIdentity()
  const patient = identity?.role === 'PATIENT'
  const portal = patient ? '/patient/dashboard' : '/login'
  const booking = '/patient/appointments/book'

  return <div className="clinic-landing" id="landing-top">
    <a className="clinic-skip" href="#landing-content">پرش به محتوای اصلی</a>
    <header className="clinic-header">
      <div className="clinic-wrap clinic-header-inner">
        <a href="#landing-top" aria-label="حکیم‌باشی، بالای صفحه"><Brand/></a>
        <nav className="clinic-nav" aria-label="راهنمای صفحه">
          <a href="#clinic-services">خدمات آنلاین</a>
          <Link to="/shop">فروشگاه</Link>
          <a href="#clinic-guide">راهنمای مشاوره</a>
          <a href="#clinic-faq">پرسش‌های متداول</a>
        </nav>
        <Link className="clinic-entry" to={portal}><UserRound size={17} aria-hidden="true"/>{patient ? 'پنل من' : 'ورود'}</Link>
      </div>
    </header>

    <main id="landing-content" tabIndex={-1}>
      <section className="clinic-wrap clinic-hero">
        <div className="clinic-hero-copy">
          <Sprout className="clinic-hero-mark" size={40} strokeWidth={1.2} aria-hidden="true"/>
          <h1><span>حکیم‌باشی</span></h1>
          <p>مشاوره حضوری یا تلفنی رزرو کنید و پس از مشاوره به سوابق و نسخه‌هایتان دسترسی داشته باشید.</p>
          <div className="clinic-hero-actions">
            <Link className="clinic-cta clinic-cta-light" to={booking}><CalendarDays size={19} aria-hidden="true"/> رزرو مشاوره <ArrowUpLeft size={17} aria-hidden="true"/></Link>
            <a className="clinic-guide-link" href="#clinic-guide">راهنمای رزرو <ArrowDown size={16} aria-hidden="true"/></a>
          </div>
        </div>
        <img className="clinic-hero-image" src={hero} alt="" width={1440} height={1080} fetchPriority="high"/>
      </section>

      <section className="clinic-wrap clinic-services" id="clinic-services" aria-labelledby="clinic-services-title">
        <h2 id="clinic-services-title">خدمات آنلاین</h2>
        <div className="clinic-services-list">
          {[
            { to: booking, icon: CalendarDays, title: 'رزرو مشاوره', detail: 'انتخاب زمان مراجعه از تقویم' },
            { to: '/patient/visits', icon: UserRound, title: 'سوابق مشاوره', detail: 'مرور مراجعات و توصیه‌ها' },
            { to: '/patient/prescriptions', icon: FileText, title: 'نسخه‌های من', detail: 'مشاهده و دانلود نسخه‌های نهایی' },
          ].map(({ to, icon: Icon, title, detail }) => <Link className="clinic-service" to={to} key={to}>
            <span className="clinic-service-icon"><Icon size={22} strokeWidth={1.65} aria-hidden="true"/></span>
            <span><strong>{title}</strong><small>{detail}</small></span>
            <ArrowUpLeft className="clinic-service-arrow" size={18} aria-hidden="true"/>
          </Link>)}
        </div>
      </section>

      <section className="clinic-wrap clinic-shop-intro" aria-labelledby="clinic-shop-title">
        <div className="clinic-shop-copy">
          <ShoppingBag size={25} aria-hidden="true"/>
          <div>
            <h2 id="clinic-shop-title">فروشگاه حکیم‌باشی</h2>
            <p>عسل، عرقیات گیاهی و دمنوش‌ها را مرور کنید. مشاهدهٔ محصولات و قیمت‌ها برای همه آزاد است.</p>
          </div>
        </div>
        <Link className="clinic-cta clinic-cta-dark" to="/shop">مشاهدهٔ فروشگاه <ArrowUpLeft size={17} aria-hidden="true"/></Link>
      </section>

      <section className="clinic-guide" id="clinic-guide" aria-labelledby="clinic-guide-title">
        <div className="clinic-wrap clinic-guide-inner">
          <div>
            <h2 id="clinic-guide-title">چطور مشاوره بگیرم؟</h2>
            <p>اگر برای اولین بار به حکیم‌باشی مراجعه می‌کنید، با ساخت حساب شروع کنید.</p>
            <Link className="clinic-cta clinic-cta-dark" to={patient ? booking : '/register'}>{patient ? 'انتخاب مشاوره' : 'ثبت‌نام'} <ArrowLeft size={17} aria-hidden="true"/></Link>
          </div>
          <ol className="clinic-steps">{steps.map(({ title, detail }, index) => <li key={title}>
            <span aria-hidden="true">{['۱', '۲', '۳'][index]}</span>
            <div><h3>{title}</h3><p>{detail}</p></div>
          </li>)}</ol>
        </div>
      </section>

      <section className="clinic-wrap clinic-faq" id="clinic-faq" aria-labelledby="clinic-faq-title">
        <h2 id="clinic-faq-title">پرسش‌های متداول</h2>
        <div>{questions.map(({ question, answer }) => <details key={question}>
          <summary>{question}<ChevronDown size={19} aria-hidden="true"/></summary>
          <p>{answer}</p>
        </details>)}</div>
      </section>
    </main>

    <footer className="clinic-footer">
      <div className="clinic-wrap clinic-footer-inner">
        <a href="#landing-top" aria-label="حکیم‌باشی، بالای صفحه"><Brand/></a>
      </div>
    </footer>
  </div>
}
