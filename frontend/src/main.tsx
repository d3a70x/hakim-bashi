import { Component, lazy, Suspense, type ComponentType, type ReactNode } from 'react'
import { createRoot } from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Link, Navigate, Route, Routes } from 'react-router-dom'
import '@fontsource-variable/vazirmatn'
import './styles.css'
import { AdminLayout, AuthLayout, PatientLayout } from './components/layout'
import { Guard, SessionProvider } from './components/session'
import { Page, Pending } from './components/ui'
import { ApiError } from './lib/api'

function page<Module, Props>(load: () => Promise<Module>, select: (module: Module) => ComponentType<Props>) {
  return lazy(async () => ({ default: select(await load()) }))
}
const Landing = page(() => import('./pages/landing'), (module) => module.Landing)
const shop = () => import('./pages/shop')
const shopOrder = () => import('./pages/shop-order')
const ShopLayout = page(shop, (module) => module.ShopLayout)
const Shop = page(shop, (module) => module.Shop)
const ShopCart = page(shopOrder, (module) => module.ShopCart)
const ShopCheckout = page(shopOrder, (module) => module.ShopCheckout)
const adminShop = () => import('./pages/admin-shop')
const ShopProducts = page(adminShop, (module) => module.ShopProducts)
const ShopCategories = page(adminShop, (module) => module.ShopCategories)
const ShopOrders = page(adminShop, (module) => module.ShopOrders)
const ShopOrderDetail = page(adminShop, (module) => module.ShopOrderDetail)
const auth = () => import('./pages/auth')
const admin = () => import('./pages/admin')
const records = () => import('./pages/patients')
const appointments = () => import('./pages/appointments')
const patient = () => import('./pages/patient')
const clinical = () => import('./pages/clinical')
const pharmacy = () => import('./pages/pharmacy')
const billing = () => import('./pages/billing')
const Login = page(auth, (module) => module.Login), Register = page(auth, (module) => module.Register), RegistrationStatus = page(auth, (module) => module.RegistrationStatus), Recovery = page(auth, (module) => module.Recovery)
const AdminDashboard = page(admin, (module) => module.AdminDashboard), Accounts = page(admin, (module) => module.Accounts), ClinicSettings = page(admin, (module) => module.ClinicSettings), Staff = page(admin, (module) => module.Staff)
const Records = page(records, (module) => module.Records), NewRecord = page(records, (module) => module.NewRecord), RecordProfile = page(records, (module) => module.RecordProfile)
const Booking = page(appointments, (module) => module.Booking), AppointmentList = page(appointments, (module) => module.AppointmentList), Schedule = page(appointments, (module) => module.Schedule)
const PatientDashboard = page(patient, (module) => module.PatientDashboard), Visits = page(patient, (module) => module.Visits), PatientPrescriptions = page(patient, (module) => module.PatientPrescriptions), PatientProfile = page(patient, (module) => module.PatientProfile), PatientBookingPage = page(patient, (module) => module.PatientBookingPage)
const Examinations = page(clinical, (module) => module.Examinations), Examination = page(clinical, (module) => module.Examination), Prescription = page(clinical, (module) => module.Prescription), ClinicalSettings = page(clinical, (module) => module.ClinicalSettings)
const ClinicalOptions = page(() => import('./pages/clinical-options'), (module) => module.ClinicalOptions)
const Pharmacy = page(pharmacy, (module) => module.Pharmacy), MedicationDetail = page(pharmacy, (module) => module.MedicationDetail)
const Invoices = page(billing, (module) => module.Invoices), InvoiceDetail = page(billing, (module) => module.InvoiceDetail)
const managers = ['SUPER_ADMIN', 'DOCTOR']
const intake = ['SUPER_ADMIN', 'RECEPTIONIST']
const only = (roles: string[], children: ReactNode) => <Guard roles={roles}>{children}</Guard>

class Boundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  render() {
    return this.state.failed ? <Page title="بارگذاری صفحه ممکن نشد"><button className="btn" onClick={() => location.reload()}>بارگذاری دوباره</button></Page> : this.props.children
  }
}
function App() {
  return <Boundary><Suspense fallback={<Pending/>}><Routes>
    <Route index element={<Landing/>}/>
    <Route path="shop" element={<ShopLayout/>}>
      <Route index element={<Shop/>}/>
      <Route path="cart" element={<ShopCart/>}/>
      <Route path="checkout" element={<ShopCheckout/>}/>
    </Route>
    <Route element={<AuthLayout/>}>
      <Route path="login" element={<Login/>}/><Route path="admin/login" element={<Login admin/>}/>
      <Route path="register" element={<Register/>}/><Route path="registration-status" element={<RegistrationStatus/>}/>
      <Route path="forgot-password" element={<Recovery/>}/><Route path="reset-password" element={<Recovery reset/>}/>
    </Route>
    <Route path="admin" element={<Guard><AdminLayout/></Guard>}>
      <Route index element={<Navigate to="dashboard" replace/>}/>
      <Route path="dashboard" element={<AdminDashboard/>}/>
      <Route path="users" element={only(intake, <Accounts key="all"/>)}/><Route path="users/pending" element={only(intake, <Accounts key="pending"/>)}/>
      <Route path="patients" element={<Records/>}/><Route path="patients/new" element={<NewRecord/>}/>
      <Route path="patients/:id" element={<RecordProfile/>}/><Route path="patients/:id/examinations/new" element={only(managers, <Examination key="new" create/>)}/>
      <Route path="examinations" element={only(managers, <Examinations/>)}/><Route path="examinations/:id" element={only(managers, <Examination key="existing"/>)}/>
      <Route path="prescriptions/:id" element={only(managers, <Prescription/>)}/>
      <Route path="calendar" element={<AppointmentList/>}/><Route path="schedule" element={only(managers, <Schedule/>)}/>
      <Route path="pharmacy" element={<Pharmacy/>}/><Route path="pharmacy/medications/new" element={only(managers, <MedicationDetail key="new" create/>)}/><Route path="pharmacy/medications/:id" element={<MedicationDetail key="existing"/>}/>
      <Route path="shop" element={only(managers, <ShopProducts/>)}/>
      <Route path="shop/categories" element={only(managers, <ShopCategories/>)}/>
      <Route path="shop/orders" element={only(managers, <ShopOrders/>)}/>
      <Route path="shop/orders/:id" element={only(managers, <ShopOrderDetail/>)}/>
      <Route path="invoices" element={<Invoices/>}/><Route path="invoices/:id" element={<InvoiceDetail/>}/>
      <Route path="settings" element={only(managers, <ClinicSettings/>)}/><Route path="settings/staff" element={only(['SUPER_ADMIN'], <Staff/>)}/>
      <Route path="settings/temperaments" element={only(managers, <ClinicalSettings key="temperaments"/>)}/>
      <Route path="settings/clinical-options/:kind" element={only(managers, <ClinicalOptions/>)}/>
      <Route path="settings/medical-problems" element={only(managers, <ClinicalSettings key="problems" problems/>)}/>
    </Route>
    <Route path="patient" element={<Guard patient><PatientLayout/></Guard>}>
      <Route index element={<Navigate to="dashboard" replace/>}/>
      <Route path="dashboard" element={<PatientDashboard/>}/><Route path="appointments" element={<AppointmentList patient/>}/>
      <Route path="appointments/book" element={<PatientBookingPage><Booking/></PatientBookingPage>}/>
      <Route path="visits" element={<Visits/>}/><Route path="visits/:id" element={<Visits mode="detail"/>}/>
      <Route path="prescriptions" element={<PatientPrescriptions/>}/><Route path="prescriptions/:id" element={<PatientPrescriptions detail/>}/>
      <Route path="recommendations" element={<Visits mode="recommendations"/>}/><Route path="profile" element={<PatientProfile/>}/>
      <Route path="invoices" element={<Invoices patient/>}/><Route path="invoices/:id" element={<InvoiceDetail patient/>}/>
    </Route>
    <Route path="*" element={<Page title="صفحه پیدا نشد"><Link className="btn" to="/">بازگشت به صفحهٔ اصلی</Link></Page>}/>
  </Routes></Suspense></Boundary>
}
const client = new QueryClient({ defaultOptions: { queries: {
  staleTime: 30_000, retry: (count, error) => count < 1 && (!(error instanceof ApiError) || error.status === 0 || error.status >= 500),
} } })
createRoot(document.getElementById('root')!).render(
  <QueryClientProvider client={client}><BrowserRouter><SessionProvider><App/></SessionProvider></BrowserRouter></QueryClientProvider>,
)
