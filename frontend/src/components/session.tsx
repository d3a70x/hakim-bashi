import { createContext, useContext, useEffect, useState, useSyncExternalStore, type ReactNode } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { Navigate, useLocation } from 'react-router-dom'
import { session } from '../lib/api'
import { Pending } from './ui'

const Restoring = createContext(true)
export function SessionProvider({ children }: { children: ReactNode }) {
  const cache = useQueryClient()
  const [restoring, setRestoring] = useState(true)
  useEffect(() => {
    const off = session.subscribe(() => { void cache.cancelQueries(); cache.clear() })
    void session.restore().finally(() => setRestoring(false))
    return off
  }, [cache])
  return <Restoring.Provider value={restoring}>{children}</Restoring.Provider>
}
export function useIdentity() { return useSyncExternalStore(session.subscribe, session.get) }
export function Guard({ patient, roles, children }: { patient?: boolean; roles?: string[]; children: ReactNode }) {
  const restoring = useContext(Restoring)
  const identity = useIdentity()
  const location = useLocation()
  if (restoring) return <Pending/>
  if (!identity) return <Navigate replace to={patient ? '/login' : '/admin/login'} state={{ next: location.pathname + location.search }}/>
  if ((identity.role === 'PATIENT') !== Boolean(patient)) return <Navigate replace to={identity.role === 'PATIENT' ? '/patient/dashboard' : '/admin/dashboard'}/>
  if (roles && !roles.includes(identity.role)) return <Navigate replace to="/admin/dashboard"/>
  return children
}
