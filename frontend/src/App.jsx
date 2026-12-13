import { useEffect, useState } from 'react'

const API_BASE = import.meta.env.VITE_API_URL || 'https://notification-system-main.onrender.com/'

const CHANNELS = [
  { key: 'whatsapp', label: 'WhatsApp' },
  { key: 'email', label: 'Email' },
  { key: 'web_push', label: 'Web Push' },
]

export default function App() {
  const [activeTab, setActiveTab] = useState('admin')
  const [triggers, setTriggers] = useState([])
  const [logs, setLogs] = useState([])
  const [health, setHealth] = useState(null)
  const [statusMsg, setStatusMsg] = useState('')

  // Admin auth
  const [isAdmin, setIsAdmin] = useState(false)
  const [loginForm, setLoginForm] = useState({ username: 'admin', password: '' })

  // User / test recipient profile
  const [recipient, setRecipient] = useState({
    name: 'Test User',
    email: 'test@example.com',
    phone: '+15551234567',
    subscription_id: '',
  })

  // Template editor modal
  const [editingTemplate, setEditingTemplate] = useState(null)

  // New trigger form
  const [newTrigger, setNewTrigger] = useState({ key: '', name: '', description: '' })

  const loadData = async () => {
    try {
      const [tRes, lRes, hRes] = await Promise.all([
        fetch(`${API_BASE}/triggers/`),
        fetch(`${API_BASE}/logs/`),
        fetch(`${API_BASE}/health/`),
      ])
      if (tRes.ok) setTriggers(await tRes.json())
      if (lRes.ok) setLogs(await lRes.json())
      if (hRes.ok) setHealth(await hRes.json())
    } catch (err) {
      setStatusMsg(`Backend connection error: ${err.message}`)
    }
  }

  useEffect(() => {
    loadData()
  }, [])

  const handleAdminLogin = async (e) => {
    e.preventDefault()
    const res = await fetch(`${API_BASE}/admin-login/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(loginForm),
    })
    if (res.ok) {
      setIsAdmin(true)
      setStatusMsg('Logged in as Admin.')
    } else {
      setStatusMsg('Invalid admin credentials.')
    }
  }

  const handleToggle = async (templateId) => {
    const res = await fetch(`${API_BASE}/templates/${templateId}/toggle/`, {
      method: 'POST',
    })
    if (res.ok) {
      await loadData()
    }
  }

  const handleTestSend = async (templateId) => {
    setStatusMsg('Sending test notification...')
    const res = await fetch(`${API_BASE}/templates/${templateId}/test-send/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        phone: recipient.phone,
        email: recipient.email,
        subscription_id: recipient.subscription_id,
        context: { name: recipient.name, email: recipient.email },
      }),
    })
    if (res.ok) {
      const log = await res.json()
      setStatusMsg(`Test send [${log.status}]: ${log.response_detail}`)
      await loadData()
    }
  }

  const handleSaveTemplate = async (e) => {
    e.preventDefault()
    const res = await fetch(`${API_BASE}/templates/${editingTemplate.id}/`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        subject: editingTemplate.subject,
        body: editingTemplate.body,
        whatsapp_template_name: editingTemplate.whatsapp_template_name,
        is_enabled: editingTemplate.is_enabled,
      }),
    })
    if (res.ok) {
      setEditingTemplate(null)
      setStatusMsg('Template saved.')
      await loadData()
    }
  }

  const handleCreateTrigger = async (e) => {
    e.preventDefault()
    const res = await fetch(`${API_BASE}/triggers/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(newTrigger),
    })
    if (res.ok) {
      setNewTrigger({ key: '', name: '', description: '' })
      setStatusMsg('Trigger created with all 3 channel templates.')
      await loadData()
    } else {
      const err = await res.json()
      setStatusMsg(`Error creating trigger: ${JSON.stringify(err)}`)
    }
  }

  const handleFireTrigger = async (triggerKey) => {
    setStatusMsg(`Firing trigger "${triggerKey}"...`)
    const res = await fetch(`${API_BASE}/fire/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        trigger_key: triggerKey,
        phone: recipient.phone,
        email: recipient.email,
        subscription_id: recipient.subscription_id,
        context: { name: recipient.name, email: recipient.email },
      }),
    })
    if (res.ok) {
      const data = await res.json()
      setStatusMsg(`Fired "${triggerKey}" -> dispatched ${data.dispatched} notification(s).`)
      await loadData()
    }
  }

  const handleSubscribeWebPush = async () => {
    const appId = health?.onesignal_app_id
    if (!appId) {
      setStatusMsg('ONESIGNAL_APP_ID is not configured on the backend; using simulated Web Push.')
      return
    }
    window.OneSignalDeferred = window.OneSignalDeferred || []
    window.OneSignalDeferred.push(async function (OneSignal) {
      await OneSignal.init({ appId })
      await OneSignal.Slidedown.promptPush()
      const id = OneSignal.User?.PushSubscription?.id
      if (id) {
        setRecipient((prev) => ({ ...prev, subscription_id: id }))
        setStatusMsg(`Subscribed to Web Push! ID: ${id}`)
      }
    })
  }

  return (
    <div className="app-shell">
      <div className="topbar">
        <div>
          <h1>Notification System</h1>
          <small style={{ color: 'var(--muted)' }}>
            WhatsApp Cloud API • Email (Postmark/Brevo/Resend) • Web Push (OneSignal)
          </small>
        </div>
        <div className="tabs">
          <button
            className={`tab-btn ${activeTab === 'demo' ? 'active' : ''}`}
            onClick={() => setActiveTab('demo')}
          >
            Website Demo (User)
          </button>
          <button
            className={`tab-btn ${activeTab === 'admin' ? 'active' : ''}`}
            onClick={() => setActiveTab('admin')}
          >
            Admin Panel
          </button>
        </div>
      </div>

      {statusMsg && (
        <div className="card" style={{ background: '#eff6ff', borderColor: '#bfdbfe', padding: '12px 16px' }}>
          <strong>Status:</strong> {statusMsg}
        </div>
      )}

      {/* Recipient / Test Profile */}
      <div className="card">
        <h3 style={{ marginTop: 0 }}>Test Recipient / User Profile</h3>
        <div className="grid-2">
          <div className="form-group">
            <label>User Name (for {'{{name}}'})</label>
            <input
              value={recipient.name}
              onChange={(e) => setRecipient({ ...recipient, name: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label>Email</label>
            <input
              value={recipient.email}
              onChange={(e) => setRecipient({ ...recipient, email: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label>WhatsApp Phone (E.164)</label>
            <input
              value={recipient.phone}
              onChange={(e) => setRecipient({ ...recipient, phone: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label>OneSignal Subscription ID (Web Push)</label>
            <div style={{ display: 'flex', gap: '8px' }}>
              <input
                style={{ flex: 1 }}
                placeholder="Optional or click Subscribe"
                value={recipient.subscription_id}
                onChange={(e) => setRecipient({ ...recipient, subscription_id: e.target.value })}
              />
              <button type="button" className="btn" onClick={handleSubscribeWebPush}>
                Subscribe
              </button>
            </div>
          </div>
        </div>
      </div>

      {activeTab === 'demo' && (
        <div className="card">
          <h2 style={{ marginTop: 0 }}>Website User Actions (Fire Triggers)</h2>
          <p style={{ color: 'var(--muted)' }}>
            Click any action below to simulate a user event on the website and dispatch notifications on all enabled channels.
          </p>
          <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
            {triggers.map((t) => (
              <button
                key={t.id}
                className="btn btn-primary"
                onClick={() => handleFireTrigger(t.key)}
              >
                Trigger: {t.name}
              </button>
            ))}
          </div>
        </div>
      )}

      {activeTab === 'admin' && !isAdmin && (
        <div className="card" style={{ maxWidth: 420 }}>
          <h2 style={{ marginTop: 0 }}>Admin Login</h2>
          <form onSubmit={handleAdminLogin}>
            <div className="form-group">
              <label>Username</label>
              <input
                value={loginForm.username}
                onChange={(e) => setLoginForm({ ...loginForm, username: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label>Password (default: admin123)</label>
              <input
                type="password"
                value={loginForm.password}
                onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })}
              />
            </div>
            <button type="submit" className="btn btn-primary">
              Log In as Admin
            </button>
          </form>
        </div>
      )}

      {activeTab === 'admin' && isAdmin && (
        <>
          <div className="card">
            <h2 style={{ marginTop: 0 }}>Notification Settings (One Table)</h2>
            <table>
              <thead>
                <tr>
                  <th style={{ width: '20%' }}>Trigger</th>
                  {CHANNELS.map((c) => (
                    <th key={c.key}>{c.label}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {triggers.map((trigger) => (
                  <tr key={trigger.id}>
                    <td>
                      <strong>{trigger.name}</strong>
                      <div style={{ fontSize: '0.8rem', color: 'var(--muted)' }}>
                        <code>{trigger.key}</code>
                      </div>
                      <div style={{ fontSize: '0.8rem', color: 'var(--muted)', marginTop: 4 }}>
                        {trigger.description}
                      </div>
                      <button
                        className="btn btn-sm"
                        style={{ marginTop: 8 }}
                        onClick={() => handleFireTrigger(trigger.key)}
                      >
                        Fire Trigger
                      </button>
                    </td>
                    {CHANNELS.map((ch) => {
                      const tpl = trigger.templates?.find((t) => t.channel === ch.key)
                      if (!tpl) return <td key={ch.key}>—</td>
                      return (
                        <td key={ch.key}>
                          <div className="cell-box">
                            <div className="cell-header">
                              <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: '0.8rem', cursor: 'pointer' }}>
                                <input
                                  type="checkbox"
                                  checked={tpl.is_enabled}
                                  onChange={() => handleToggle(tpl.id)}
                                />
                                {tpl.is_enabled ? 'ON' : 'OFF'}
                              </label>
                            </div>
                            <div className="cell-preview">
                              {tpl.subject && (
                                <div style={{ fontWeight: 600, color: 'var(--text)' }}>{tpl.subject}</div>
                              )}
                              <div>{tpl.body || <em>No template body</em>}</div>
                            </div>
                            <div className="cell-actions">
                              <button
                                className="btn btn-sm"
                                onClick={() => setEditingTemplate({ ...tpl })}
                              >
                                Edit
                              </button>
                              <button
                                className="btn btn-sm btn-primary"
                                onClick={() => handleTestSend(tpl.id)}
                              >
                                Test Send
                              </button>
                            </div>
                          </div>
                        </td>
                      )
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="card">
            <h3 style={{ marginTop: 0 }}>Add New Trigger</h3>
            <form onSubmit={handleCreateTrigger} style={{ display: 'flex', gap: 12, flexWrap: 'wrap', alignItems: 'flex-end' }}>
              <div className="form-group" style={{ marginBottom: 0, flex: 1, minWidth: 160 }}>
                <label>Trigger Key (slug)</label>
                <input
                  required
                  placeholder="e.g. cart_abandoned"
                  value={newTrigger.key}
                  onChange={(e) => setNewTrigger({ ...newTrigger, key: e.target.value })}
                />
              </div>
              <div className="form-group" style={{ marginBottom: 0, flex: 1, minWidth: 160 }}>
                <label>Display Name</label>
                <input
                  required
                  placeholder="e.g. Cart Abandoned"
                  value={newTrigger.name}
                  onChange={(e) => setNewTrigger({ ...newTrigger, name: e.target.value })}
                />
              </div>
              <div className="form-group" style={{ marginBottom: 0, flex: 2, minWidth: 220 }}>
                <label>Description</label>
                <input
                  placeholder="When it fires..."
                  value={newTrigger.description}
                  onChange={(e) => setNewTrigger({ ...newTrigger, description: e.target.value })}
                />
              </div>
              <button type="submit" className="btn btn-primary">
                Add Trigger
              </button>
            </form>
          </div>
        </>
      )}

      {/* Recent Logs */}
      <div className="card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
          <h3 style={{ margin: 0 }}>Recent Notification Logs</h3>
          <button className="btn btn-sm" onClick={loadData}>Refresh</button>
        </div>
        <table>
          <thead>
            <tr>
              <th>Time</th>
              <th>Trigger</th>
              <th>Channel</th>
              <th>Recipient</th>
              <th>Status</th>
              <th>Detail</th>
            </tr>
          </thead>
          <tbody>
            {logs.length === 0 ? (
              <tr>
                <td colSpan="6" style={{ textAlign: 'center', color: 'var(--muted)' }}>
                  No notifications dispatched yet.
                </td>
              </tr>
            ) : (
              logs.map((log) => (
                <tr key={log.id}>
                  <td style={{ fontSize: '0.8rem' }}>{new Date(log.created_at).toLocaleString()}</td>
                  <td><code>{log.trigger_key}</code></td>
                  <td>{log.channel}</td>
                  <td>{log.recipient || '—'}</td>
                  <td>
                    <span className={`badge badge-${log.status}`}>{log.status}</span>
                  </td>
                  <td style={{ fontSize: '0.8rem', maxWidth: 320, wordBreak: 'break-word' }}>
                    {log.response_detail}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Edit Template Modal */}
      {editingTemplate && (
        <div className="modal-backdrop">
          <div className="modal">
            <h3 style={{ marginTop: 0 }}>Edit {editingTemplate.channel} Template</h3>
            <form onSubmit={handleSaveTemplate}>
              {editingTemplate.channel !== 'whatsapp' && (
                <div className="form-group">
                  <label>{editingTemplate.channel === 'email' ? 'Email Subject' : 'Push Title'}</label>
                  <input
                    value={editingTemplate.subject}
                    onChange={(e) => setEditingTemplate({ ...editingTemplate, subject: e.target.value })}
                  />
                </div>
              )}
              {editingTemplate.channel === 'whatsapp' && (
                <div className="form-group">
                  <label>WhatsApp Approved Template Name (optional)</label>
                  <input
                    placeholder="Leave blank for sandbox text message"
                    value={editingTemplate.whatsapp_template_name}
                    onChange={(e) =>
                      setEditingTemplate({ ...editingTemplate, whatsapp_template_name: e.target.value })
                    }
                  />
                </div>
              )}
              <div className="form-group">
                <label>Message Body (supports {'{{name}}'}, {'{{email}}'})</label>
                <textarea
                  rows={4}
                  value={editingTemplate.body}
                  onChange={(e) => setEditingTemplate({ ...editingTemplate, body: e.target.value })}
                />
              </div>
              <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
                <button type="button" className="btn" onClick={() => setEditingTemplate(null)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Save Template
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
