import React, { useState } from 'react'
import { Link, Navigate, useNavigate, useParams } from 'react-router-dom'
import { useRole } from './RoleContext'
import { request } from './api'
import { BackLink, ErrorMessage, Loading, StatusBadge, useApplicationData } from './components'

const fields = [
  { name: 'application_name', label: 'Application name', max: 150 },
  { name: 'applicant_name', label: 'Applicant name', max: 150 },
  { name: 'description', label: 'Description', max: 4000 },
]

function Form({ item }) {
  const { role } = useRole()
  const navigate = useNavigate()
  const [values, setValues] = useState(() => Object.fromEntries(fields.map(f => [f.name, item?.[f.name] || ''])))
  const [error, setError] = useState('')
  const [invalid, setInvalid] = useState({})
  const [busy, setBusy] = useState(false)

  async function save(submit) {
    if (busy) return
    setError('')
    const missing = Object.fromEntries(fields.filter(f => !values[f.name].trim()).map(f => [f.name, f.label + ' is required.']))
    setInvalid(submit ? missing : {})
    if (submit && Object.keys(missing).length) {
      setError('Complete the required fields before submitting.')
      return
    }
    setBusy(true)
    try {
      if (!item) await request(role, '', { method: 'POST', data: { ...values, status: submit ? 'PENDING_CHECKER' : 'DRAFT' } })
      else await request(role, '/' + item.id + (submit ? '/submit' : ''), {
        method: submit ? 'POST' : 'PUT', data: values,
      })
      navigate('/', { replace: true, state: { message: submit ? 'Application submitted for checking.' : 'Draft saved successfully.' } })
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return <>
    <BackLink />
    <div className="page-header"><div><h1>{item ? 'Edit application' : 'New application'}</h1><p>{item ? item.application_number : 'Create a draft or submit directly for checker review.'}</p></div>{item && <StatusBadge status={item.status}/>}</div>
    <form className="panel form-panel" onSubmit={e => { e.preventDefault(); save(true) }} noValidate>
      <div className="panel-header"><h2>Application details</h2></div>
      <div className="form-content">
        <p className="muted">All three fields are required for submission. Drafts may be incomplete.</p>
        <ErrorMessage message={error} />
        {fields.map(f => {
          const props = {
            id: f.name, name: f.name, maxLength: f.max, value: values[f.name],
            disabled: busy, 'aria-invalid': !!invalid[f.name],
            'aria-describedby': invalid[f.name] ? f.name + '-error' : undefined,
            onChange: e => { setValues(prev => ({ ...prev, [f.name]: e.target.value })); setInvalid(prev => ({ ...prev, [f.name]: '' })) },
          }
          return <div className="field" key={f.name}>
            <label htmlFor={f.name}>{f.label} <span className="required">*</span></label>
            {f.name === 'description' ? <textarea {...props} rows="6" /> : <input {...props} />}
            {invalid[f.name] && <small className="field-error" id={f.name + '-error'}>{invalid[f.name]}</small>}
          </div>
        })}
      </div>
      <div className="form-actions">
        <Link to="/" className={'button secondary ' + (busy ? 'disabled-link' : '')} onClick={e => busy && e.preventDefault()}>Cancel</Link>
        <div className="action-group">
          <button type="button" className="button secondary" disabled={busy} onClick={() => save(false)}>Save draft</button>
          <button className="button primary" type="submit" disabled={busy}>{busy ? 'Saving…' : 'Submit'}</button>
        </div>
      </div>
    </form>
  </>
}

function EditForm({ id }) {
  const { data, loading, error, retry } = useApplicationData('/' + id)
  if (loading) return <Loading />
  if (error) return <><BackLink/><ErrorMessage message={error}/><button className="button secondary" onClick={retry}>Retry</button></>
  if (data.status !== 'DRAFT') return <><BackLink/><ErrorMessage message="Only draft applications can be edited."/></>
  return <Form key={id} item={data} />
}

export default function ApplicationForm() {
  const { role } = useRole()
  const { id } = useParams()
  if (role !== 'MAKER') return <Navigate to="/" replace />
  return id ? <EditForm key={id} id={id}/> : <Form key="new" />
}
