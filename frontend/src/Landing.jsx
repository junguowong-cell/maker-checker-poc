import React, { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { useRole } from './RoleContext'
import { ErrorMessage, Loading, StatusBadge, formatDate, useApplicationData } from './components'

export default function Landing() {
  const { role } = useRole()
  const { data, error, loading, retry } = useApplicationData('')
  const { state } = useLocation()
  const [filter, setFilter] = useState('ALL')
  const items = data || []
  const rows = items.filter(a => filter === 'ALL' || a.status === filter)
  const filters = [['ALL', 'All applications'], ['DRAFT', 'Drafts'], ['PENDING_CHECKER', 'Pending checker'], ['CLOSED', 'Closed']]
  function action(item) {
    if (role === 'MAKER' && item.status === 'DRAFT')
      return <Link to={'/applications/' + item.id + '/edit'}>Edit draft →</Link>
    if (role === 'CHECKER' && item.status === 'DRAFT') return <span className="muted">—</span>
    return <Link to={'/applications/' + item.id}>
      {role === 'CHECKER' && item.status === 'PENDING_CHECKER' ? 'Check application' : 'View details'} →
    </Link>
  }
  return <>
    <div className="page-header">
      <div><h1>Applications</h1><p>Manage application drafts, submissions and reviews.</p></div>
      {role === 'MAKER' && <Link className="button primary" to="/applications/new">+ New application</Link>}
    </div>
    {state?.message && <div className="success" role="status">{state.message}</div>}
    <div className="summary-grid">
      {filters.map(([value, label]) => <button key={value} className={'summary ' + (filter === value ? 'active' : '')}
        aria-pressed={filter === value} onClick={() => setFilter(value)}>
        <span>{label}</span><strong>{loading || error ? '—' : value === 'ALL' ? items.length : items.filter(a => a.status === value).length}</strong>
      </button>)}
    </div>
    <section className="panel">
      <div className="panel-header"><h2>Application list</h2><span className="muted">{!loading && !error && rows.length + ' records'}</span></div>
      <ErrorMessage message={error} />
      {error && <div className="empty"><button className="button secondary" onClick={retry}>Retry</button></div>}
      {loading ? <Loading /> : !error && <div className="table-scroll"><table>
        <thead><tr><th>Application ID / No.</th><th>Application name</th><th>Status</th><th>Created date</th><th>Action</th></tr></thead>
        <tbody>
          {rows.map(item => <tr key={item.id}>
            <td><strong>#{item.id}</strong><small className="application-number" title={item.application_number}>{item.application_number}</small></td>
            <td>{item.application_name || <span className="muted">Untitled draft</span>}</td>
            <td><StatusBadge status={item.status} /></td><td>{formatDate(item.created_date)}</td><td className="action">{action(item)}</td>
          </tr>)}
          {!rows.length && <tr><td colSpan="5" className="empty">No applications in this view.</td></tr>}
        </tbody>
      </table></div>}
    </section>
  </>
}
