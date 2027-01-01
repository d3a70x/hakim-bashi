import { useState, type ReactNode } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { CalendarDays, ChevronLast, ClipboardPlus, FileText, HeartPulse, House, Leaf, LogOut, Menu, Package, PanelTop, Settings, ShoppingBag, Stethoscope, UserRound, Users, Wallet } from 'lucide-react'
import { session } from '../lib/api'
import { date, label, today } from '../lib/format'
import { useIdentity } from './session'
import { Dialog } from './ui'

const clinic = 'حکیم باشی'
export function Brand({ compact = false }: { compact?: boolean }) {
  return <div className="brand"><span className="brand-icon"><Leaf size={24}/></span>{!compact && <div><strong>{clinic}</strong></div>}</div>
}

const enamadCode = 'jDZcRWwy9H7d5oEvYgyOW9GwjVz90Zk9'
const enamadQuery = `id=9622899&Code=${enamadCode}`

export function EnamadSeal() {
  return <a className="clinic-trust-seal" href={`https://trustseal.enamad.ir/?${enamadQuery}`}
    referrerPolicy="origin" target="_blank" rel="noopener" aria-label="استعلام نماد اعتماد الکترونیکی (زبانهٔ جدید)">
    <img src={`https://trustseal.enamad.ir/logo.aspx?${enamadQuery}`} alt="" width={72} height={72}
      loading="lazy" referrerPolicy="origin" {...{ code: enamadCode }}
      onError={(event) => { event.currentTarget.hidden = true }}/>
    <span><strong>اینماد</strong><small>استعلام اعتبار</small></span>
  </a>
}

const adminNav = [
  { title: 'داشبورد', to: '/admin/dashboard', icon: PanelTop },
  { title: 'مدیریت کاربران', to: '/admin/users', icon: Users, roles: ['SUPER_ADMIN', 'RECEPTIONIST'] },
  { title: 'لیست بیماران', to: '/admin/patients', icon: UserRound },
  { title: 'تشکیل پرونده', to: '/admin/patients/new', icon: ClipboardPlus },
  { title: 'تقویم مشاوره‌ها', to: '/admin/calendar', icon: CalendarDays },
  { title: 'برنامه کاری', to: '/admin/schedule', icon: CalendarDays, roles: ['SUPER_ADMIN', 'DOCTOR'] },
  { title: 'معاینه و صدور نسخه', to: '/admin/examinations', icon: Stethoscope, roles: ['SUPER_ADMIN', 'DOCTOR'] },
  { title: 'مدیریت داروخانه', to: '/admin/pharmacy', icon: Package },
  { title: 'مدیریت فروشگاه', to: '/admin/shop', icon: ShoppingBag, roles: ['SUPER_ADMIN', 'DOCTOR'] },
  { title: 'صورتحساب‌ها', to: '/admin/invoices', icon: Wallet },
  { title: 'تنظیمات', to: '/admin/settings', icon: Settings, roles: ['SUPER_ADMIN', 'DOCTOR'] },
]
const patientNav = [
  { title: 'خانه', to: '/patient/dashboard', icon: House },
  { title: 'رزرو مشاوره', to: '/patient/appointments/book', icon: CalendarDays },
  { title: 'سوابق', to: '/patient/visits', icon: HeartPulse },
  { title: 'نسخه‌ها', to: '/patient/prescriptions', icon: FileText },
  { title: 'پروفایل', to: '/patient/profile', icon: UserRound },
]
function SignOut({ patient, compact = false }: { patient?: boolean; compact?: boolean }) {
  const navigate = useNavigate()
  const [leaving, setLeaving] = useState(false)
  return <button className="nav-logout" type="button" aria-label="خروج از حساب" title="خروج از حساب" disabled={leaving} onClick={async () => {
    setLeaving(true)
    try { await session.logout() } catch { /* Local credentials are always cleared. */ }
    finally { navigate(patient ? '/login' : '/admin/login', { replace: true }) }
  }}><LogOut size={18}/>{!compact && 'خروج از حساب'}</button>
}
export function AdminLayout() {
  const identity = useIdentity()
  const [collapsed, setCollapsed] = useState(false)
  const [drawer, setDrawer] = useState(false)
  const pathname = useLocation().pathname
  const allowed = adminNav.filter((item) => !item.roles || item.roles.includes(identity?.role ?? ''))
  function navigation(compact = false) {
    return <nav className="admin-nav" aria-label="منوی مدیریت">{allowed.map(({ title, to, icon: Icon }) =>
      <NavLink key={to} to={to} end={to === '/admin/patients'} title={title} aria-label={title} onClick={() => setDrawer(false)}>
        <Icon size={20}/>{!compact && <span>{title}</span>}
      </NavLink>)}</nav>
  }
  return <div className={`admin-shell ${collapsed ? 'collapsed' : ''}`}>
    <aside className="sidebar"><Brand compact={collapsed}/>{navigation(collapsed)}
      <div className="sidebar-footer"><SignOut compact={collapsed}/><button className="nav-logout" onClick={() => setCollapsed(!collapsed)} aria-label={collapsed ? 'باز کردن منو' : 'جمع کردن منو'}><ChevronLast size={18}/>{!collapsed && 'جمع کردن منو'}</button></div></aside>
    <div className="workspace"><header className="topbar"><div className="topbar-start">
      <button className="icon-btn mobile-only" aria-label="باز کردن منوی مدیریت" onClick={() => setDrawer(true)}><Menu size={23}/></button>
      <span>{allowed.find(({ to }) => pathname.startsWith(to))?.title ?? 'پنل مدیریت'}</span>
    </div><div className="topbar-end"><span className="topbar-date"><CalendarDays size={16}/> {date(today())}</span><span className="role-pill"><UserRound size={17}/> {label(identity?.role)}</span></div></header>
    <main id="main-content"><Outlet/></main></div>
    {drawer && <Dialog title="منوی مدیریت" close={() => setDrawer(false)}>{navigation()}<SignOut/></Dialog>}
  </div>
}
export function PatientLayout() {
  const pathname = useLocation().pathname
  return <div className="patient-shell">
    <header className="patient-header"><Link to="/patient/dashboard" aria-label={clinic}><Brand/></Link>
      <nav className="patient-nav desktop-nav" aria-label="منوی بیمار">{patientNav.map(({ title, to, icon: Icon }) => <NavLink key={to} to={to} className={({ isActive }) => isActive || (to.endsWith('/book') && pathname === '/patient/appointments') ? 'active' : ''}><Icon size={18}/>{title}</NavLink>)}</nav>
      <SignOut patient compact/>
    </header>
    <main id="main-content"><Outlet/></main>
    <nav className="patient-nav bottom-nav" aria-label="منوی بیمار">{patientNav.map(({ title, to, icon: Icon }) => <NavLink key={to} to={to} className={({ isActive }) => isActive || (to.endsWith('/book') && pathname === '/patient/appointments') ? 'active' : ''}><Icon size={21}/>{title}</NavLink>)}</nav>
  </div>
}
export function AuthLayout() {
  return <div className="auth-layout">
    <aside className="auth-aside"><div className="auth-decoration" aria-hidden="true"><Leaf strokeWidth={0.45}/></div>
      <Brand/><div className="auth-aside-copy"><h2>حکیم باشی</h2><p>رزرو مشاوره و دسترسی به سوابق</p></div>
    </aside>
    <section className="auth-main"><div className="auth-mobile-brand"><Brand/></div><Outlet/></section>
  </div>
}
export function PrintLayout({ title, children }: { title: string; children: ReactNode }) {
  return <section className="print-document" aria-label={title}><header className="print-title"><Brand/><h2>{title}</h2></header>{children}</section>
}
