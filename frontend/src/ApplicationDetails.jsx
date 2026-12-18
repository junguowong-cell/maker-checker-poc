import React, { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useRole } from './RoleContext'
import { request } from './api'
import { BackLink, ErrorMessage, Loading, StatusBadge, formatDate, useApplicationData } from './components'

function Details({ item }) {
  const { role } = useRole()
  const navigate = useNavigate()
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const canReview = role === 'CHECKER' && item.status === 'PENDING_CHECKER'

  async function review(action) {
    if (busy) return
    setBusy(true); setMessage(''); setError('')
    try {
      const result = await request(role, '/' + item.id + '/' + action, { method: 'POST' })
      if (action === 'approve') navigate('/', { replace: true, state: { message: 'Application approved and closed.' } })
      else setMessage(result.message)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }
  const details = [
    ['Application ID', '#' + item.id], ['Application number', item.application_number],
    ['Application name', item.application_name], ['Applicant name', item.applicant_name],
    ['Created by', item.created_by], ['Created date', formatDate(item.created_date)],
    ['Updated by', item.updated_by], ['Updated date', formatDate(item.updated_date)],
    ['Submitted date', formatDate(item.submitted_date)], ['Approved by', item.approved_by],
    ['Approved date', formatDate(item.approved_date)],
  ]
  return <>
    <BackLink/>
    <div className="page-header"><div><h1>{canReview ? 'Check application' : 'Application details'}</h1><p>{item.application_number}</p></div><StatusBadge status={item.status}/></div>
    <section className="panel form-panel">
      <div className="panel-header"><h2>Application information</h2></div>
      <div className="form-content">
        <ErrorMessage message={error}/>
        {message && <div className="notice" role="status">{message}</div>}
        <dl className="detail-grid">{details.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value || '—'}</dd></div>)}
          <div className="wide"><dt>Description</dt><dd className="description">{item.description || '—'}</dd></div>
        </dl>
      </div>
      <div className="form-actions">
        <Link className={'button secondary ' + (busy ? 'disabled-link' : '')} to="/" onClick={e => busy && e.preventDefault()}>Back</Link>
        {canReview && <div className="action-group">
          <button className="button danger" disabled={busy} onClick={() => review('reject')}>Reject</button>
          <button className="button primary" disabled={busy} onClick={() => review('approve')}>{busy ? 'Processing…' : 'Approve'}</button>
        </div>}
      </div>
    </section>
  </>
}
export default function ApplicationDetails() {
  const { id } = useParams()
  const { data, error, loading, retry } = useApplicationData('/' + id)
  if (loading) return <Loading/>
  if (error) return <><BackLink/><ErrorMessage message={error}/><button className="button secondary" onClick={retry}>Retry</button></>
  return <Details key={id} item={data}/>
}
