import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import './App.css'

// Local development uses localhost.
// Vercel will use the Render URL through its environment variable.
const API_BASE = (
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:5001'
).replace(/\/$/, '')

const REFRESH_MS = 5000
const REQUEST_TIMEOUT_MS = 20000
const TABLE_LIMIT = 50

const CATEGORIES = [
  { name: 'Battery', bin: 'Mapping pending', icon: 'battery' },
  { name: 'Cable', bin: 'Mapping pending', icon: 'cable' },
  { name: 'Keyboard', bin: 'Mapping pending', icon: 'keyboard' },
  { name: 'Laptop', bin: 'Mapping pending', icon: 'laptop' },
  { name: 'Mobile', bin: 'Mapping pending', icon: 'mobile' },
  { name: 'Mouse', bin: 'Mapping pending', icon: 'mouse' },
  { name: 'PCB', bin: 'Mapping pending', icon: 'pcb' },
]

const CATEGORY_BY_KEY = Object.fromEntries(
  CATEGORIES.map((c) => [c.name.toLowerCase(), c])
)

const ICONS = {
  overview: 'M3 3h7v7H3z M14 3h7v7h-7z M14 14h7v7h-7z M3 14h7v7H3z',
  inventory: 'M21 8l-9-5-9 5v8l9 5 9-5z M3 8l9 5 9-5 M12 13v8',
  activity: 'M22 12h-4l-3 9L9 3l-3 9H2',
  ai: 'M6 6h12v12H6z M9 9h6v6H9z M9 2v4 M15 2v4 M9 18v4 M15 18v4 M2 9h4 M2 15h4 M18 9h4 M18 15h4',
  status: 'M3 4h18v6H3z M3 14h18v6H3z M7 7h.01 M7 17h.01',
  settings: 'M4 21v-7 M4 10V3 M12 21v-9 M12 8V3 M20 21v-5 M20 12V3 M1 14h6 M9 8h6 M17 16h6',
  refresh: 'M21 12a9 9 0 1 1-3-6.7 M21 3v6h-6',
  search: 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14z M21 21l-4.3-4.3',
  layers: 'M12 3l9 5-9 5-9-5z M3 13l9 5 9-5',
  target: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z',
  battery: 'M3 7h15v10H3z M21 10v4 M7 10v4',
  cable: 'M5 3v5 M9 3v5 M4 8h6v3a3 3 0 0 1-6 0z M7 14v7 M17 21v-6a3 3 0 0 0-3-3h-1',
  keyboard: 'M2 6h20v12H2z M6 10h.01 M10 10h.01 M14 10h.01 M18 10h.01 M7 14h10',
  laptop: 'M4 5h16v11H4z M2 20h20',
  mobile: 'M7 2h10v20H7z M11 18h2',
  mouse: 'M12 3a5 5 0 0 1 5 5v8a5 5 0 0 1-10 0V8a5 5 0 0 1 5-5z M12 7v4',
  pcb: 'M4 4h16v16H4z M8 8h3v3H8z M14 8h2 M14 14h2 M8 15v1',
  sun: 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z M12 2v2 M12 20v2 M4.9 4.9l1.4 1.4 M17.7 17.7l1.4 1.4 M2 12h2 M20 12h2 M4.9 19.1l1.4-1.4 M17.7 6.3l1.4-1.4',
  moon: 'M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z',
  recycle: 'M12 3l8 4.5v9L12 21l-8-4.5v-9z M12 12l8-4.5 M12 12v9 M12 12L4 7.5',
}

function Icon({ name, size = 18 }) {
  return (
    <svg
      className="icon"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={ICONS[name] || ICONS.layers} />
    </svg>
  )
}

const toNumber = (v) => {
  const n = Number(v)
  return Number.isFinite(n) ? n : 0
}

const parseDate = (v) => {
  if (!v) return null
  const d = new Date(v)
  return Number.isNaN(d.getTime()) ? null : d
}

const formatDate = (v) => {
  const d = parseDate(v)

  if (d) {
    return d.toLocaleString(undefined, {
      day: '2-digit',
      month: 'short',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    })
  }

  return v ? String(v) : '—'
}

async function fetchJson(path, signal) {
  const res = await fetch(`${API_BASE}${path}`, {
    signal,
    headers: {
      Accept: 'application/json',
    },
  })

  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`)
  }

  return res.json()
}

/* ---------- Navigation ---------- */

const NAV = [
  { id: 'overview', label: 'Overview', icon: 'overview' },
  { id: 'inventory', label: 'Inventory', icon: 'inventory' },
  { id: 'activity', label: 'Sorting Activity', icon: 'activity' },
  { id: 'detection', label: 'AI Detection', icon: 'ai' },
  { id: 'system', label: 'System Status', icon: 'status' },
]

function Sidebar({ active, onSelect }) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <span className="brand-mark">
          <Icon name="recycle" size={20} />
        </span>

        <div>
          <div className="brand-name">E-Waste Intelligence</div>
          <div className="brand-label">OPERATIONS PLATFORM</div>
        </div>
      </div>

      <nav className="nav" aria-label="Sections">
        {NAV.map((item) => (
          <a
            key={item.id}
            href={`#${item.id}`}
            className={`nav-item${active === item.id ? ' active' : ''}`}
            aria-current={active === item.id ? 'page' : undefined}
            onClick={() => onSelect(item.id)}
          >
            <Icon name={item.icon} />
            <span>{item.label}</span>
          </a>
        ))}

        <span className="nav-item disabled" aria-disabled="true">
          <Icon name="settings" />
          <span>Settings</span>
          <em className="nav-soon">Soon</em>
        </span>
      </nav>

      <div className="sidebar-foot">
        Hardware integration pending
      </div>
    </aside>
  )
}

/* ---------- Header ---------- */

function Header({
  connection,
  updated,
  refreshing,
  onRefresh,
  theme,
  onToggleTheme,
}) {
  const labels = {
    online: 'Backend online',
    offline: 'Backend offline',
    unknown: 'Backend unverified',
    checking: 'Connecting…',
  }

  return (
    <header className="page-header">
      <div>
        <h1 className="page-title">Overview</h1>
        <p className="page-sub">
          Monitor and manage e-waste processing operations.
        </p>
      </div>

      <div className="header-right">
        <span className={`conn conn--${connection}`} role="status">
          <span className="conn-dot" />
          {labels[connection]}
        </span>

        <span className="updated">
          Last updated{' '}
          <strong>
            {updated ? updated.toLocaleTimeString() : '—'}
          </strong>
        </span>

        <button
          type="button"
          className="btn theme-toggle"
          onClick={onToggleTheme}
          aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
        >
          <Icon name={theme === 'dark' ? 'sun' : 'moon'} size={15} />
          {theme === 'dark' ? 'Light' : 'Dark'}
        </button>

        <button
          type="button"
          className={`btn${refreshing ? ' spinning' : ''}`}
          onClick={onRefresh}
          disabled={refreshing}
        >
          <Icon name="refresh" size={15} />
          Refresh
        </button>
      </div>
    </header>
  )
}

/* ---------- KPI Cards ---------- */

function KpiCard({ icon, label, value, desc, loading }) {
  return (
    <article className="kpi">
      <div className="kpi-top">
        <span className="kpi-label">{label}</span>
        <span className="kpi-icon">
          <Icon name={icon} size={16} />
        </span>
      </div>

      <div className={`kpi-value${loading ? ' skeleton' : ''}`}>
        {loading ? '\u00a0' : value}
      </div>

      <p className="kpi-desc">{desc}</p>
    </article>
  )
}

/* ---------- Inventory ---------- */

function InventorySection({ rows, total, max, loading, failed }) {
  return (
    <section className="panel" id="inventory">
      <div className="panel-head">
        <div>
          <h2 className="panel-title">Inventory</h2>
          <p className="panel-sub">
            Current stock across all seven sorting categories.
          </p>
        </div>

        <span className="chip">{total} items total</span>
      </div>

      {failed && !rows.some((r) => r.quantity > 0) ? (
        <div className="empty">
          Inventory data is unavailable. Check the backend connection.
        </div>
      ) : (
        <div className="inv-layout">
          <div className="tile-grid">
            {rows.map((r) => (
              <div className="tile" key={r.name}>
                <div className="tile-top">
                  <span className="tile-icon">
                    <Icon name={r.icon} size={17} />
                  </span>

                  <span className="tile-bin">Category</span>
                </div>

                <div className="tile-name">{r.name}</div>

                <div
                  className={`tile-qty${loading ? ' skeleton' : ''}${r.quantity === 0 ? ' zero' : ''}`}
                >
                  {loading ? '\u00a0' : r.quantity}
                </div>

                <div className="meter" aria-hidden="true">
                  <div
                    className="meter-fill"
                    style={{
                      width: `${max ? (r.quantity / max) * 100 : 0}%`,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>

          <div className="dist">
            <h3 className="dist-title">Distribution</h3>

            {rows.map((r) => {
              const share = total
                ? (r.quantity / total) * 100
                : 0

              return (
                <div className="dist-row" key={r.name}>
                  <span className="dist-name">{r.name}</span>

                  <div className="dist-track">
                    <div
                      className="dist-fill"
                      style={{ width: `${share}%` }}
                    />
                  </div>

                  <span className="dist-val">
                    {r.quantity}
                    <small>{share.toFixed(0)}%</small>
                  </span>
                </div>
              )
            })}
          </div>
        </div>
      )}
    </section>
  )
}

/* ---------- Sorting Activity ---------- */

function ConfidenceBadge({ value }) {
  if (value === null) {
    return <span className="muted">—</span>
  }

  const tone =
    value >= 90 ? 'high' :
    value >= 75 ? 'mid' :
    'low'

  return (
    <span className={`conf conf--${tone}`}>
      {value.toFixed(1)}%
    </span>
  )
}

function ActivityTable({ events, loading, failed }) {
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState('all')

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()

    return events.filter((e) => {
      if (category !== 'all' && e.category !== category) {
        return false
      }

      if (!q) {
        return true
      }

      return [
        e.id,
        e.category,
        e.confidence ?? '',
        formatDate(e.sortedAt),
        'recorded',
      ]
        .join(' ')
        .toLowerCase()
        .includes(q)
    })
  }, [events, query, category])

  const visible = filtered.slice(0, TABLE_LIMIT)

  let emptyText = null

  if (!loading && visible.length === 0) {
    if (failed && events.length === 0) {
      emptyText = 'Sorting history is unavailable. Check the backend.'
    } else if (events.length === 0) {
      emptyText = 'No sorting events have been recorded yet.'
    } else {
      emptyText = 'No events match the current search or filter.'
    }
  }

  return (
    <section className="panel" id="activity">
      <div className="panel-head">
        <div>
          <h2 className="panel-title">Sorting Activity</h2>
          <p className="panel-sub">
            Recorded sorting events, latest first.
          </p>
        </div>

        <div className="toolbar">
          <label className="search">
            <Icon name="search" size={15} />

            <input
              type="search"
              placeholder="Search events"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              aria-label="Search sorting events"
            />
          </label>

          <select
            className="select"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            aria-label="Filter by category"
          >
            <option value="all">All categories</option>

            {CATEGORIES.map((c) => (
              <option key={c.name} value={c.name}>
                {c.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Event ID</th>
              <th>Category</th>
              <th>AI Confidence</th>
              <th>Destination</th>
              <th>Record Status</th>
              <th>Timestamp</th>
            </tr>
          </thead>

          <tbody>
            {loading
              ? Array.from({ length: 5 }, (_, i) => (
                  <tr key={`sk-${i}`}>
                    {Array.from({ length: 6 }, (_, j) => (
                      <td key={j}>
                        <span className="skeleton skeleton-line" />
                      </td>
                    ))}
                  </tr>
                ))
              : visible.map((e) => (
                  <tr key={e.key}>
                    <td className="mono">#{e.id}</td>

                    <td>
                      <span className="cat-badge">{e.category}</span>
                    </td>

                    <td>
                      <ConfidenceBadge value={e.confidence} />
                    </td>

                    <td className="mono">Not assigned</td>

                    <td>
                      <span className="status-badge">RECORDED</span>
                    </td>

                    <td className="muted nowrap">
                      {formatDate(e.sortedAt)}
                    </td>
                  </tr>
                ))}
          </tbody>
        </table>

        {emptyText && <div className="empty">{emptyText}</div>}
      </div>

      {!loading && filtered.length > 0 && (
        <div className="table-foot">
          Showing {visible.length} of {filtered.length} events
        </div>
      )}
    </section>
  )
}

/* ---------- AI Detection ---------- */

function DetectionPanel({ latest, total, loading }) {
  const conf =
    latest && latest.confidence !== null
      ? Math.max(0, Math.min(100, latest.confidence))
      : null

  const C = 2 * Math.PI * 36

  return (
    <section className="panel" id="detection">
      <div className="panel-head">
        <div>
          <h2 className="panel-title">AI Detection</h2>
          <p className="panel-sub">
            Latest classification from recorded sorting history.
          </p>
        </div>
      </div>

      {loading ? (
        <div className="skeleton skeleton-block" />
      ) : !latest ? (
        <div className="empty">No detections recorded yet.</div>
      ) : (
        <>
          <div className="detect">
            <div className="ring">
              <svg
                viewBox="0 0 84 84"
                width="96"
                height="96"
                aria-hidden="true"
              >
                <circle cx="42" cy="42" r="36" className="ring-bg" />

                <circle
                  cx="42"
                  cy="42"
                  r="36"
                  className="ring-fg"
                  strokeDasharray={`${((conf ?? 0) / 100) * C} ${C}`}
                  transform="rotate(-90 42 42)"
                />
              </svg>

              <span className="ring-text">
                {conf === null ? '—' : `${conf.toFixed(1)}%`}
              </span>
            </div>

            <dl className="detect-meta">
              <div>
                <dt>Latest category</dt>
                <dd>{latest.category}</dd>
              </div>

              <div>
                <dt>Detected at</dt>
                <dd>{formatDate(latest.sortedAt)}</dd>
              </div>

              <div>
                <dt>Recorded detections</dt>
                <dd>{total}</dd>
              </div>
            </dl>
          </div>

          <div className="stage-list">
            <div className="stage">
              <span className="stage-tag">Prediction</span>

              <span>
                Model scored <strong>{latest.category}</strong>
                {conf !== null && (
                  <> at {conf.toFixed(1)}% confidence</>
                )}.
              </span>
            </div>

            <div className="stage">
              <span className="stage-tag stage-tag--confirmed">
                Database record
              </span>

              <span>
                The event was stored in the backend database.
                Physical sorting confirmation is not yet connected.
              </span>
            </div>
          </div>
        </>
      )}

      <p className="note">
        Derived from stored sorting events. This dashboard does not provide
        live camera frames or real-time predictions.
      </p>
    </section>
  )
}

/* ---------- System Status ---------- */

function StatusPanel({ connection, inventoryOk, historyOk }) {
  const backend = {
    online: ['Online', 'ok'],
    offline: ['Offline', 'bad'],
    unknown: ['Unverified', 'warn'],
    checking: ['Checking…', 'idle'],
  }[connection]

  const dbOk = inventoryOk && historyOk

  const rows = [
    {
      name: 'Flask backend',
      detail: '/api/status',
      value: backend[0],
      tone: backend[1],
    },
    {
      name: 'PostgreSQL database',
      detail: 'Inferred from successful data reads',
      value: dbOk ? 'Available' : 'Unverified',
      tone: dbOk ? 'ok' : 'idle',
    },
    {
      name: 'AI model',
      detail: 'Runs on the local Windows hardware client',
      value: 'Local deployment',
      tone: 'warn',
    },
    {
      name: 'Sorting hardware',
      detail: 'Hardware telemetry not yet connected',
      value: 'Unverified',
      tone: 'idle',
    },
  ]

  return (
    <section className="panel" id="system">
      <div className="panel-head">
        <div>
          <h2 className="panel-title">System Status</h2>
          <p className="panel-sub">
            Only verifiable states are reported as confirmed.
          </p>
        </div>
      </div>

      <ul className="status-list">
        {rows.map((r) => (
          <li className="status-row" key={r.name}>
            <div>
              <div className="status-name">{r.name}</div>
              <div className="status-detail">{r.detail}</div>
            </div>

            <span className={`pill pill--${r.tone}`}>
              {r.value}
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}

/* ---------- Main Application ---------- */

export default function App() {
  const [inventory, setInventory] = useState([])
  const [history, setHistory] = useState([])

  const [connection, setConnection] = useState('checking')

  const [errors, setErrors] = useState({
    inventory: false,
    history: false,
    status: false,
  })

  const [loaded, setLoaded] = useState(false)
  const [refreshing, setRefreshing] = useState(false)
  const [updated, setUpdated] = useState(null)

  const [active, setActive] = useState('overview')

  const [theme, setTheme] = useState(() => {
    try {
      const saved = localStorage.getItem('ewi-theme')

      if (saved === 'light' || saved === 'dark') {
        return saved
      }
    } catch {
      // Storage unavailable.
    }

    return 'light'
  })

  const inFlight = useRef(false)
  const mounted = useRef(true)

  /* ---------- Load backend data ---------- */

  const load = useCallback(async (manual = false) => {
    if (inFlight.current) {
      return
    }

    inFlight.current = true

    if (manual) {
      setRefreshing(true)
    }

    const ctrl = new AbortController()

    const timer = setTimeout(
      () => ctrl.abort(),
      REQUEST_TIMEOUT_MS
    )

    try {
      const [st, inv, his] = await Promise.allSettled([
        fetchJson('/api/status', ctrl.signal),
        fetchJson('/api/inventory', ctrl.signal),
        fetchJson('/api/history', ctrl.signal),
      ])

      if (!mounted.current) {
        return
      }

      const invOk =
        inv.status === 'fulfilled' &&
        Array.isArray(inv.value)

      const hisOk =
        his.status === 'fulfilled' &&
        Array.isArray(his.value)

      if (st.status === 'fulfilled') {
        setConnection(
          st.value?.server === 'online'
            ? 'online'
            : 'unknown'
        )
      } else {
        setConnection('offline')
      }

      if (invOk) {
        setInventory(inv.value)
      }

      if (hisOk) {
        setHistory(his.value)
      }

      setErrors({
        status: st.status !== 'fulfilled',
        inventory: !invOk,
        history: !hisOk,
      })

      if (
        st.status === 'fulfilled' ||
        invOk ||
        hisOk
      ) {
        setUpdated(new Date())
      }

      setLoaded(true)
    } catch (error) {
      console.error('Dashboard refresh failed:', error)

      if (mounted.current) {
        setConnection('offline')
        setErrors({
          status: true,
          inventory: true,
          history: true,
        })
        setLoaded(true)
      }
    } finally {
      clearTimeout(timer)
      inFlight.current = false

      if (mounted.current) {
        setRefreshing(false)
      }
    }
  }, [])

  /* ---------- Theme ---------- */

  useEffect(() => {
    document.documentElement.setAttribute(
      'data-theme',
      theme
    )

    try {
      localStorage.setItem('ewi-theme', theme)
    } catch {
      // Storage unavailable.
    }
  }, [theme])

  /* ---------- Initial load and polling ---------- */

  useEffect(() => {
    mounted.current = true

    load()

    const id = setInterval(
      () => load(),
      REFRESH_MS
    )

    return () => {
      mounted.current = false
      clearInterval(id)
    }
  }, [load])

  /* ---------- Inventory calculations ---------- */

  const inventoryRows = useMemo(() => {
    const qty = {}

    inventory.forEach((item) => {
      const key = String(
        item?.category ?? ''
      ).toLowerCase()

      if (CATEGORY_BY_KEY[key]) {
        qty[key] =
          (qty[key] || 0) +
          Math.max(0, toNumber(item.quantity))
      }
    })

    return CATEGORIES.map((c) => ({
      ...c,
      quantity:
        qty[c.name.toLowerCase()] || 0,
    }))
  }, [inventory])

  const totalItems = useMemo(
    () =>
      inventoryRows.reduce(
        (sum, row) => sum + row.quantity,
        0
      ),
    [inventoryRows]
  )

  const maxQty = useMemo(
    () =>
      Math.max(
        0,
        ...inventoryRows.map((r) => r.quantity)
      ),
    [inventoryRows]
  )

  const activeCategories = inventoryRows.filter(
    (r) => r.quantity > 0
  ).length

  /* ---------- Sorting history calculations ---------- */

  const events = useMemo(() => {
    return history
      .filter(
        (h) => h && typeof h === 'object'
      )
      .map((h, i) => {
        const meta =
          CATEGORY_BY_KEY[
            String(h.category ?? '').toLowerCase()
          ]

        const conf =
          h.confidence === null ||
          h.confidence === undefined ||
          h.confidence === ''
            ? NaN
            : Number(h.confidence)

        return {
          key: `${h.id ?? 'x'}-${i}`,
          id: h.id ?? '—',
          sortKey: Number.isFinite(Number(h.id))
            ? Number(h.id)
            : -1,
          category: meta
            ? meta.name
            : String(h.category ?? 'Unknown'),
          confidence: Number.isFinite(conf)
            ? conf
            : null,
          bin: meta ? meta.bin : 'Not assigned',
          sortedAt: h.sorted_at,
        }
      })
      .sort(
        (a, b) =>
          b.sortKey - a.sortKey ||
          (
            parseDate(b.sortedAt)?.getTime() ?? 0
          ) -
          (
            parseDate(a.sortedAt)?.getTime() ?? 0
          )
      )
  }, [history])

  const avgConfidence = useMemo(() => {
    const vals = events
      .map((e) => e.confidence)
      .filter((c) => c !== null)

    return vals.length
      ? vals.reduce((sum, c) => sum + c, 0) /
          vals.length
      : null
  }, [events])

  const failedSources = Object.entries(errors)
    .filter(([, value]) => value)
    .map(([key]) => key)

  const loading = !loaded

  /* ---------- Render ---------- */

  return (
    <div className="app">
      <Sidebar
        active={active}
        onSelect={setActive}
      />

      <div className="main">
        <Header
          connection={connection}
          updated={updated}
          refreshing={refreshing}
          onRefresh={() => load(true)}
          theme={theme}
          onToggleTheme={() =>
            setTheme((t) =>
              t === 'dark' ? 'light' : 'dark'
            )
          }
        />

        <main className="content" id="overview">

          {loaded && failedSources.length > 0 && (
            <div className="banner" role="alert">
              <strong>
                Some data could not be loaded
              </strong>

              <span>
                Unavailable: {failedSources.join(', ')}.
                Showing the last successful data.
                Retrying every {REFRESH_MS / 1000}s.
              </span>
            </div>
          )}

          {/* KPI cards */}

          <section
            className="kpi-grid"
            aria-label="Key metrics"
          >
            <KpiCard
              icon="inventory"
              label="Total Items Processed"
              value={totalItems}
              desc="Sum of current inventory quantities"
              loading={loading}
            />

            <KpiCard
              icon="layers"
              label="Active Categories"
              value={`${activeCategories} / ${CATEGORIES.length}`}
              desc="Categories with stock above zero"
              loading={loading}
            />

            <KpiCard
              icon="activity"
              label="Sorting Events"
              value={events.length}
              desc="Entries in sorting history"
              loading={loading}
            />

            <KpiCard
              icon="target"
              label="Average AI Confidence"
              value={
                avgConfidence === null
                  ? '—'
                  : `${avgConfidence.toFixed(1)}%`
              }
              desc={
                avgConfidence === null
                  ? 'No events to average yet'
                  : 'Mean across recorded events'
              }
              loading={loading}
            />
          </section>

          {/* Inventory */}

          <InventorySection
            rows={inventoryRows}
            total={totalItems}
            max={maxQty}
            loading={loading}
            failed={errors.inventory}
          />

          {/* Activity */}

          <ActivityTable
            events={events}
            loading={loading}
            failed={errors.history}
          />

          {/* Detection and system status */}

          <div className="split">
            <DetectionPanel
              latest={events[0]}
              total={events.length}
              loading={loading}
            />

            <StatusPanel
              connection={connection}
              inventoryOk={
                loaded && !errors.inventory
              }
              historyOk={
                loaded && !errors.history
              }
            />
          </div>

        </main>
      </div>
    </div>
  )
}