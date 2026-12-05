import { useCallback, useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from './api'

const kpis = {
  closed: 'Аяқталған тапсырмалар',
  open: 'Ашық тапсырмалар',
  commits: 'Кезеңдегі коммиттер',
  risks: 'Ашық тәуекелдер',
}
const dateFormat = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Qyzylorda' })
const stampFormat = new Intl.DateTimeFormat('kk-KZ', {
  timeZone: 'Asia/Qyzylorda', dateStyle: 'medium', timeStyle: 'short',
})

export function period(days) {
  const end = dateFormat.format(new Date())
  const start = new Date(end + 'T00:00:00Z')
  start.setUTCDate(start.getUTCDate() - (days - 1))
  return { start: start.toISOString().slice(0, 10), end }
}

function Planning({ plan }) {
  if (!plan) return null
  const total = plan.directions.reduce((sum, item) => sum + item.hours, 0)
  const packages = plan.directions.reduce((sum, item) => sum + item.packages.length, 0)
  return <section className="panel report-panel">
    <h2>WBS және релиз жоспары</h2>
    <p className="muted">{plan.directions.length} бағыт · {packages} жұмыс пакеті · {total} сағат толық жоспар</p>
    <p>Кейінге қалдыру ұсынысы: {plan.capacity.gap} сағ · {plan.capacity.accepted ? 'Бекітілген' : 'Бекіту күтілуде'}</p>
    <div className="report-plan">
      <div>
        <h3>WBS үлестері</h3>
        {plan.directions.map(item => <details key={item.name}>
          <summary>{item.name} <strong>{item.hours} сағ</strong></summary>
          <ul>{item.packages.map(name => <li key={name}>{name}</li>)}</ul>
        </details>)}
      </div>
      <div>
        <h3>Релиздер</h3>
        <ol className="release-list">{plan.releases.map(item => <li key={item.id}>
          <strong>{item.id} · {item.name}</strong><br />{item.weeks || item.window} апта · {item.milestone || item.name}
        </li>)}</ol>
      </div>
      <div>
        <h3>Жоспарлық Capacity</h3>
        <dl className="report-values">
          <dt>Тиімді Capacity</dt><dd>{plan.capacity.available} сағ</dd>
          <dt>Жоспарланған жұмыс</dt><dd>{plan.capacity.planned} сағ</dd>
          <dt>Тапшылық</dt><dd>{plan.capacity.gap} сағ</dd>
        </dl>
      </div>
    </div>
    <details><summary>Тарихи жоспар</summary><p>{plan.historical.directions.length} бағыт · {plan.historical.directions.reduce((sum, row) => sum + row.packages.length, 0)} пакет · {plan.historical.capacity.planned} сағ жұмыс · {plan.historical.capacity.available} сағ Capacity · {plan.historical.capacity.reserve} сағ резерв</p></details>
  </section>
}

function Charts({ report }) {
  const [grain, setGrain] = useState('daily')
  const issueData = [
    { label: 'Ашық', current: report.kpi.open, events: report.issue_activity.opened },
    { label: 'Жабық', current: report.kpi.closed, events: report.issue_activity.closed },
  ]
  return <div className="report-chart-grid">
    <section className="panel report-panel">
      <h2>Тапсырмалар</h2>
      <p className="muted">Ағымдағы күй · таңдалған кезеңдегі оқиғалар</p>
      <div className="report-chart">
        <ResponsiveContainer width="100%" height={250}>
          <BarChart data={issueData} margin={{ right: 4, left: 0, top: 18 }}>
            <CartesianGrid vertical={false} stroke="#e1eae3" />
            <XAxis dataKey="label" tickLine={false} />
            <YAxis allowDecimals={false} width={38} />
            <Tooltip />
            <Bar dataKey="current" name="Ағымдағы күй" fill="#20583e" radius={[4, 4, 0, 0]} />
            <Bar dataKey="events" name="Кезең оқиғалары" fill="#80a94c" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <p>Кезеңде ашылған: <strong>{report.issue_activity.opened}</strong> · Жабылған: <strong>{report.issue_activity.closed}</strong></p>
    </section>
    <section className="panel report-panel">
      <div className="report-heading">
        <h2>Коммиттер динамикасы</h2>
        <label>Топтау<select value={grain} onChange={event => setGrain(event.target.value)}>
          <option value="daily">Күн</option><option value="weekly">Апта</option>
        </select></label>
      </div>
      <p className="muted">{report.start} — {report.end}</p>
      <div className="report-chart">
        <ResponsiveContainer width="100%" height={250}>
          <LineChart data={report[`commit_${grain}`]} margin={{ right: 16, left: 0, top: 18 }}>
            <CartesianGrid vertical={false} stroke="#e1eae3" />
            <XAxis dataKey="date" tickFormatter={value => value.slice(5)} tickLine={false} minTickGap={28} />
            <YAxis allowDecimals={false} width={38} />
            <Tooltip />
            <Line dataKey="count" name="Коммиттер" stroke="#20583e" strokeWidth={3}
              dot={report[`commit_${grain}`].length === 1} activeDot={{ r: 5 }} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  </div>
}

function Sprint({ sprint }) {
  return <section className="panel report-panel">
    <h2>Спринт прогресі</h2>
    {sprint ? <>
      <p className="muted">Конфигурацияланған итерацияның ағымдағы күйі</p>
      <p><strong>{sprint.title}</strong> · {sprint.goal || 'Мақсат дерегі берілмеген'}</p>
      <progress value={sprint.completed} max={sprint.planned} aria-label="Спринт прогресі" />
      <p>Жоспар: {sprint.planned} · Орындалды: {sprint.completed} · Қалды: {sprint.remaining} · {sprint.percent}%</p>
      <a href={sprint.source}>GitHub Projects</a>
    </> : <p className="muted">GitHub Projects спринт деректері алынбады.</p>}
  </section>
}

function Risks({ risks, counts }) {
  return <section className="panel report-panel">
    <h2>Ашық тәуекелдер</h2>
    {counts && <p>Risk: {counts.risk} · Blocked: {counts.blocked}</p>}
    {risks.length === 0 ? <p className="muted">Ашық Risk/Blocked мәселелері жоқ.</p> :
      <div className="table-wrap" tabIndex={0} role="region" aria-label="Тәуекелдер кестесі">
        <table><thead><tr>{['№', 'Атауы', 'Белгі', 'Күйі', 'Соңғы өзгеріс', 'Сілтеме'].map(label => <th key={label}>{label}</th>)}</tr></thead>
          <tbody>{risks.map(item => <tr key={item.number}>
            <td>{item.number}</td><td>{item.title}</td><td>{item.labels.join(', ')}</td><td>Ашық</td>
            <td>{stampFormat.format(new Date(item.updated_at))}</td><td><a href={item.url}>GitHub</a></td>
          </tr>)}</tbody>
        </table>
      </div>}
  </section>
}

export default function ProjectReports({ token }) {
  const [range, setRange] = useState(() => period(7))
  const [preset, setPreset] = useState('7')
  const [ai, setAi] = useState(false)
  const [plan, setPlan] = useState(null)
  const [report, setReport] = useState(null)
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState('')
  const [exportError, setExportError] = useState('')
  const [exporting, setExporting] = useState(false)
  const load = useCallback(async (selection, useAi, signal) => {
    setBusy(true)
    setError('')
    setExportError('')
    setReport(null)
    try {
      const params = new URLSearchParams({ ...selection, ai: String(useAi) })
      const data = await api(`admin/project-reports?${params}`, { token, signal })
      if (!signal?.aborted) setReport(data)
    } catch (exception) {
      if (!signal?.aborted) setError(exception.status ? exception.message : 'Деректер алынбады. Байланысты тексеріңіз.')
    } finally {
      if (!signal?.aborted) setBusy(false)
    }
  }, [token])

  useEffect(() => {
    const controller = new AbortController()
    api('admin/project-reports/plan', { token, signal: controller.signal }).then(setPlan).catch(() => {})
    load(period(7), false, controller.signal)
    return () => controller.abort()
  }, [token, load])

  async function download(kind) {
    setExporting(true)
    setExportError('')
    try {
      const file = await api(`admin/project-reports/${report.id}/${kind}`, { token, binary: true })
      const url = URL.createObjectURL(file)
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = `sport-report-${report.start}-${report.end}.${kind}`
      anchor.click()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (exception) {
      setExportError(exception.message)
    } finally {
      setExporting(false)
    }
  }

  return <div className="reports">
    <form className="panel report-filters" onSubmit={event => { event.preventDefault(); load(range, ai) }}>
      <label>Кезең<select value={preset} onChange={event => {
        const value = event.target.value
        setPreset(value)
        if (value !== 'custom') setRange(period(Number(value)))
      }}>
        <option value="7">Соңғы 7 күн</option><option value="14">Соңғы 14 күн</option>
        <option value="30">Соңғы 30 күн</option><option value="custom">Күндерді таңдау</option>
      </select></label>
      <label>Басталу күні<input required type="date" value={range.start} max={range.end}
        onChange={event => { setPreset('custom'); setRange({ ...range, start: event.target.value }) }} /></label>
      <label>Аяқталу күні<input required type="date" value={range.end} min={range.start} max={period(1).end}
        onChange={event => { setPreset('custom'); setRange({ ...range, end: event.target.value }) }} /></label>
      <label className="report-ai"><input type="checkbox" checked={ai} onChange={event => setAi(event.target.checked)} /> AI қорытындысы</label>
      <button disabled={busy}>{busy ? 'Жүктелуде…' : 'Есепті жаңарту'}</button>
    </form>
    <div className="report-kpis" aria-busy={busy}>
      {Object.entries(kpis).map(([key, label]) => <div className="panel report-kpi" key={key}>
        <span>{label}</span><strong>{report?.kpi[key] ?? '—'}</strong>
      </div>)}
    </div>
    {busy && <p role="status">GitHub деректері жүктелуде…</p>}
    {error && <p role="alert" className="error">{error}</p>}
    {report && <>
      <div className="report-heading">
        <p className="muted">{report.repository} · {report.branch} · {stampFormat.format(new Date(report.generated_at))}</p>
        <div className="report-actions">
          {[['pdf', 'PDF жүктеу'], ['xlsx', 'Excel жүктеу'], ['json', 'JSON жүктеу']].map(([kind, label]) =>
            <button key={kind} className="quiet" disabled={exporting} onClick={() => download(kind)}>{label}</button>)}
        </div>
      </div>
      {exportError && <p role="alert" className="error">{exportError}</p>}
      <Charts report={report} />
      <Sprint sprint={report.sprint} />
      <Risks risks={report.risks} counts={report.risk_counts} />
      <section className="panel report-panel">
        <h2>Қорытынды</h2>
        <p className="muted">{report.summary.source === 'ollama' ? 'Ollama · Python тексерген' : 'Python стандартты есебі'}</p>
        {report.summary.error && <p role="status" className="error">{report.summary.error}</p>}
        <ul>{report.summary.lines.map(line => <li key={line}>{line}</li>)}</ul>
      </section>
      <div className="report-actions">{Object.entries(report.sources).map(([key, href]) => <a key={key} href={href}>
        {{ issues: 'GitHub Issues', commits: 'GitHub Commits', plan: '5-ЗЖ жоспары' }[key]}
      </a>)}</div>
    </>}
    <Planning plan={report?.plan ?? plan} />
  </div>
}
