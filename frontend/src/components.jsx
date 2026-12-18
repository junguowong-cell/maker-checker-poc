import React, { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useRole } from './RoleContext'
import { request } from './api'

export const statusLabels = {
  DRAFT: 'Draft',
  PENDING_CHECKER: 'Pending Checker',
  CLOSED: 'Closed',
}

export function StatusBadge({ status }) {
  return <span className={'badge ' + status.toLowerCase()}><span className="dot" />{statusLabels[status] || status}</span>
}
export function ErrorMessage({ message }) {
  return message ? <div className="error" role="alert">{message}</div> : null
}
export function Loading() {
  return <div className="loading" role="status"><span className="spinner" />Loading applications…</div>
}
export function Header() {
  const { role, changeRole } = useRole()
  const navigate = useNavigate()
  return <header className="topbar">
    <div className="topbar-inner">
      <Link className="brand" to="/">
        <span className="brand-icon" aria-hidden="true">MC</span>
        <span>Maker<span className="brand-accent"> / </span>Checker <small>Application Management</small></span>
      </Link>
      <div className="role-control">
        <label htmlFor="role">Current role</label>
        <select id="role" value={role} onChange={event => {
          changeRole(event.target.value)
          navigate('/')
        }}>
          <option value="MAKER">Maker</option><option value="CHECKER">Checker</option>
        </select>
      </div>
    </div>
  </header>
}
export function useApplicationData(path) {
  const { role } = useRole()
  const [state, setState] = useState({ data: null, loading: true, error: '' })
  const [version, setVersion] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    setState({ data: null, loading: true, error: '' })
    request(role, path, { signal: controller.signal })
      .then(data => { if (!controller.signal.aborted) setState({ data, loading: false, error: '' }) })
      .catch(error => { if (!controller.signal.aborted) setState({ data: null, loading: false, error: error.message }) })
    return () => controller.abort()
  }, [role, path, version])
  return { ...state, retry: () => setVersion(v => v + 1) }
}
export function formatDate(value) {
  return value ? new Intl.DateTimeFormat(undefined, {
    year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit',
  }).format(new Date(value)) : '—'
}
export function BackLink() {
  return <Link to="/" className="back-link">← Back to applications</Link>
}
