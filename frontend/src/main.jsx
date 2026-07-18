import React, { useEffect, useMemo, useState } from 'react'
import { createRoot } from 'react-dom/client'
import './style.css'

const API = import.meta.env.VITE_API_BASE_URL || ''

async function api(path, options = {}) {
  const res = await fetch(`${API}${path}`, options)
  const text = await res.text()
  const data = text ? JSON.parse(text) : null
  if (!res.ok) throw new Error(data?.detail || 'Error inesperado')
  return data
}

function badge(v) {
  const labels = { supports: 'Soporta', unclear: 'Dudosa', contradicts: 'Contradice', pending: 'Pendiente', sin_pruebas: 'Sin pruebas' }
  return <span className={`badge ${v}`}>{labels[v] || v}</span>
}

function AgentApp() {
  const [cases, setCases] = useState([])
  const [status, setStatus] = useState('')
  const [sort, setSort] = useState('desc')
  const [created, setCreated] = useState(null)
  const [form, setForm] = useState({ client_name: '', phone: '', policy_number: '' })
  const [selected, setSelected] = useState(null)
  const [error, setError] = useState('')

  async function load() {
    const q = new URLSearchParams({ sort })
    if (status) q.set('status', status)
    const data = await api(`/api/agent/cases?${q}`)
    setCases(data.cases)
  }
  useEffect(() => { load().catch(e => setError(e.message)) }, [status, sort])

  async function createCase(e) {
    e.preventDefault(); setError('')
    try {
      const data = await api('/api/agent/cases', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(form) })
      setCreated(data); setForm({ client_name: '', phone: '', policy_number: '' }); await load()
    } catch (e) { setError(e.message) }
  }

  async function openCase(id) { setSelected(await api(`/api/agent/cases/${id}`)) }
  async function updateStatus(next) { const data = await api(`/api/agent/cases/${selected.id}/status`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status: next }) }); setSelected(data); await load() }
  async function regenerate() { setSelected(await api(`/api/agent/cases/${selected.id}/summary/regenerate`, { method: 'POST' })) }

  const nextStatus = { submitted: 'in_review', in_review: 'sent', sent: 'closed' }[selected?.status]

  return <main>
    <h1>Panel de agente</h1>
    {error && <p className="error">{error}</p>}
    <section className="card primary">
      <h2>Crear nuevo caso</h2>
      <form onSubmit={createCase} className="grid">
        <input required placeholder="Nombre del cliente" value={form.client_name} onChange={e => setForm({ ...form, client_name: e.target.value })} />
        <input required placeholder="Teléfono" value={form.phone} onChange={e => setForm({ ...form, phone: e.target.value })} />
        <input required placeholder="Número de póliza" value={form.policy_number} onChange={e => setForm({ ...form, policy_number: e.target.value })} />
        <button>Crear enlace</button>
      </form>
      {created && <div className="linkbox"><b>Enlace para WhatsApp:</b> <input readOnly value={created.client_link} /><button onClick={() => navigator.clipboard.writeText(created.client_link)}>Copiar</button></div>}
    </section>

    <section className="card">
      <h2>Casos</h2>
      <div className="toolbar"><select value={status} onChange={e => setStatus(e.target.value)}><option value="">Todos</option><option value="draft">Borrador</option><option value="submitted">Enviado</option><option value="in_review">En revisión</option><option value="sent">Enviado a aseguradora</option><option value="closed">Cerrado</option></select><select value={sort} onChange={e => setSort(e.target.value)}><option value="desc">Más recientes</option><option value="asc">Más antiguos</option></select></div>
      <table><thead><tr><th>Referencia</th><th>Cliente</th><th>Siniestro</th><th>Fecha</th><th>Verificación</th><th>Estado</th></tr></thead><tbody>{cases.map(c => <tr key={c.id} onClick={() => openCase(c.id)}><td>{c.reference}</td><td>{c.client_name}</td><td>{c.incident_type || '-'}</td><td>{c.submitted_at?.slice(0,10) || '-'}</td><td>{badge(c.verification_status)}</td><td>{c.status}</td></tr>)}</tbody></table>
    </section>

    {selected && <section className="card folder">
      <button className="right" onClick={() => setSelected(null)}>Cerrar</button>
      <h2>Carpeta {selected.reference}</h2>
      <p><b>Cliente:</b> {selected.client.name} · <b>Tel:</b> {selected.client.phone} · <b>Póliza:</b> {selected.client.policy_number}</p>
      <p><b>Estado:</b> {selected.status} {nextStatus && <button onClick={() => updateStatus(nextStatus)}>Avanzar a {nextStatus}</button>} <a className="button" href={`${API}/api/agent/cases/${selected.id}/export`}>Exportar ZIP</a></p>
      <h3>Resumen</h3><button onClick={regenerate}>Regenerar resumen</button>
      {selected.summary ? <div className="summary"><p><b>Tipo:</b> {selected.summary.incident_type}</p><p><b>Fecha:</b> {selected.summary.date}</p><p><b>Lugar:</b> {selected.summary.location}</p><p><b>Daños:</b> {selected.summary.damage_description}</p><p><b>Evaluación:</b> {selected.summary.evidence_assessment}</p><ul>{(selected.summary.follow_up_points || []).map((p,i) => <li key={i}>{p}</li>)}</ul></div> : <p>Resumen pendiente.</p>}
      <h3>Entrevista</h3><dl>{selected.answers.map(a => <React.Fragment key={a.question_id}><dt>{a.label}</dt><dd>{a.answer}</dd></React.Fragment>)}</dl>
      <h3>Pruebas</h3><div className="proofs">{selected.proofs.map(p => <div className="proof" key={p.id}>{p.content_type.startsWith('image/') ? <img src={`${API}${p.file_url}`} /> : <div className="pdf">PDF</div>}<b>{p.original_filename}</b>{badge(p.verdict)}<p>{p.verdict_rationale}</p><a href={`${API}${p.file_url}`} target="_blank">Abrir / descargar</a></div>)}</div>
    </section>}
  </main>
}

function ClaimApp({ token }) {
  const [data, setData] = useState(null)
  const [idx, setIdx] = useState(0)
  const [value, setValue] = useState('')
  const [recap, setRecap] = useState(false)
  const [error, setError] = useState('')
  const [uploading, setUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(null)

  async function load() {
    const d = await api(`/api/cases/token/${token}`)
    setData(d)
    const answered = new Set(d.answers.map(a => a.question_id))
    const next = d.question_flow.findIndex(q => !answered.has(q.id))
    setIdx(next === -1 ? d.question_flow.length : next)
  }
  useEffect(() => { load().catch(e => setError(e.message)); const t = setInterval(() => load().catch(()=>{}), 5000); return () => clearInterval(t) }, [token])

  const answers = useMemo(() => Object.fromEntries((data?.answers || []).map(a => [a.question_id, a.answer])), [data])
  const q = data?.question_flow?.[idx]

  async function saveAnswer(e) {
    e.preventDefault(); if (!q) return setRecap(true)
    await api(`/api/cases/token/${token}/answers/${q.id}`, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ answer: value }) })
    setValue(''); await load()
  }
  function uploadOne(file) {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest()
      const fd = new FormData()
      fd.append('file', file)
      xhr.open('POST', `${API}/api/cases/token/${token}/proofs`)
      xhr.upload.onprogress = evt => {
        if (evt.lengthComputable) setUploadProgress({ name: file.name, percent: Math.round((evt.loaded / evt.total) * 100) })
      }
      xhr.onload = () => {
        const body = xhr.responseText ? JSON.parse(xhr.responseText) : null
        if (xhr.status >= 200 && xhr.status < 300) resolve(body)
        else reject(new Error(body?.detail || 'Error al subir archivo'))
      }
      xhr.onerror = () => reject(new Error('Error de red al subir archivo'))
      xhr.send(fd)
    })
  }
  async function upload(e) {
    setUploading(true); setUploadProgress({ name: '', percent: 0 })
    try { for (const file of e.target.files) await uploadOne(file); await load() }
    catch (e) { setError(e.message) } finally { setUploading(false); setUploadProgress(null); e.target.value = '' }
  }
  async function removeProof(id) { await api(`/api/cases/token/${token}/proofs/${id}`, { method: 'DELETE' }); await load() }
  async function submit() { const d = await api(`/api/cases/token/${token}/submit`, { method: 'POST' }); setData(d) }

  if (error) return <main><h1>Caso no encontrado</h1><p className="error">{error}</p></main>
  if (!data) return <main>Cargando...</main>
  if (data.status !== 'draft') return <main><h1>Gracias</h1><p>Tu caso fue enviado correctamente.</p><h2>Referencia: {data.reference}</h2></main>

  return <main className="claim">
    <h1>Declaración de siniestro</h1>
    <p>Hola {data.client.name}. Te guiaremos paso a paso en español.</p>
    {!recap && q && <section className="chat"><div className="bot">{q.prompt}</div><form onSubmit={saveAnswer}>{q.input_type === 'textarea' ? <textarea required value={value || answers[q.id] || ''} onChange={e => setValue(e.target.value)} /> : <input required type={q.input_type} value={value || answers[q.id] || ''} onChange={e => setValue(e.target.value)} />}<button>Guardar y continuar</button></form></section>}
    {!recap && !q && <button onClick={() => setRecap(true)}>Revisar respuestas y pruebas</button>}
    {recap && <section className="card"><h2>Resumen antes de enviar</h2>{data.question_flow.map((q, i) => <p key={q.id}><b>{q.label}:</b> {answers[q.id] || '-'} <button onClick={() => { setIdx(i); setRecap(false); setValue(answers[q.id] || '') }}>Editar</button></p>)}<button onClick={submit}>Enviar caso</button></section>}
    <section className="card"><h2>Pruebas</h2><input multiple type="file" accept="image/jpeg,image/png,application/pdf" onChange={upload} />{uploading && <p>Subiendo {uploadProgress?.name || 'archivos'}... {uploadProgress?.percent || 0}%</p>}<div className="proofs">{data.proofs.map(p => <div className="proof" key={p.id}>{p.content_type.startsWith('image/') ? <img src={`${API}${p.file_url}`} /> : <div className="pdf">PDF</div>}<b>{p.original_filename}</b>{badge(p.verdict)}{['contradicts','unclear'].includes(p.verdict) && <p className="warn">Esta prueba podría no coincidir con tu relato. Revísala o reemplázala.</p>}<p>{p.verdict_rationale}</p><button onClick={() => removeProof(p.id)}>Eliminar</button></div>)}</div></section>
  </main>
}

function App() {
  const path = location.pathname
  if (path.startsWith('/claim/')) return <ClaimApp token={decodeURIComponent(path.split('/').pop())} />
  return <AgentApp />
}

createRoot(document.getElementById('root')).render(<App />)
