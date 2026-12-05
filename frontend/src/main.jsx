import { lazy, Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { api } from './api'
import '@fontsource-variable/manrope'
import { ArrowUpRight, Grid2X2, CalendarDays, ClipboardList, Activity, Bell, UserRound, Users, ChartNoAxesCombined, LogOut, Zap, ArrowRight, ShieldCheck } from 'lucide-react'
import './style.css'

const ProjectReports = lazy(() => import('./ProjectReports'))

const days = ['Дүйсенбі', 'Сейсенбі', 'Сәрсенбі', 'Бейсенбі', 'Жұма', 'Сенбі', 'Жексенбі']
const statuses = { pending: 'Қаралуда', accepted: 'Қабылданды', rejected: 'Бас тартылды' }
const roles = { student: 'Студент', admin: 'Әкімші', coach: 'Жаттықтырушы' }
const tabs = {
  student: { catalog: 'Секциялар', requests: 'Өтініштерім', schedule: 'Кесте', attendance: 'Қатысуым',
    notifications: 'Хабарламалар' },
  coach: { catalog: 'Топтарым', requests: 'Студенттер', schedule: 'Кесте', attendance: 'Қатысу' },
  admin: { catalog: 'Секциялар мен топтар', requests: 'Өтініштер', schedule: 'Кесте', attendance: 'Қатысу', coaches: 'Жаттықтырушылар', reports: 'Жобалық есептер' },
}
const processes = {
  sports: { name: 'Атауы', description: 'Сипаттама' },
  groups: { name: 'Топ атауы', sport_id: 'Секция', coach_id: 'Жаттықтырушы', capacity: 'Орын саны' },
  schedules: { group_id: 'Топ', weekday: 'Апта күні', starts: 'Басталуы', ends: 'Аяқталуы', venue: 'Зал' },
}

function Brand() {
  return <div className="brand"><span aria-hidden="true"><Zap size={23} fill="currentColor" /></span> СПОРТ</div>
}

export function Login({ onLogin }) {
  const [register, setRegister] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const pending = useRef(false)
  async function submit(event) {
    event.preventDefault()
    if (pending.current) return
    pending.current = true
    setBusy(true)
    setError('')
    const data = Object.fromEntries(new FormData(event.currentTarget))
    const credentials = { identifier: register ? data.username : data.identifier, password: data.password }
    try {
      if (register) await api('auth/register', { method: 'POST', data })
      onLogin(await api('auth/login', { method: 'POST', data: credentials }))
    } catch (exception) {
      setError(exception.message)
    } finally {
      pending.current = false
      setBusy(false)
    }
  }
  return <main className="login">
    <section className="intro"><Brand /><div className="intro-copy"><span className="eyebrow">УНИВЕРСИТЕТТІК СПОРТ</span><h1>Өз ырғағыңды<br />тап. <em>Алға бас.</em></h1><p>Сенің командаң. Сенің алаңың. Секцияны таңдап, алғашқы жаттығуыңа қадам жаса.</p></div><div className="intro-bottom"><span>ҚОЗҒАЛЫС ОСЫ ЖЕРДЕН БАСТАЛАДЫ</span><ArrowUpRight size={32} /></div></section>
    <section className="panel auth"><span className="eyebrow">СПОРТҚА ҚОШ КЕЛДІҢ</span><h2>{register ? 'Студентті тіркеу' : 'Жүйеге кіру'}</h2><p className="auth-subtitle">{register ? 'Жеке кабинетіңді ашып, командаңа қосыл.' : 'Жаттығулар мен командаң бір қадам жақын.'}</p>
      <form onSubmit={submit}>
        {register && <label>Аты-жөні<input name="name" required maxLength={100} autoComplete="name" /></label>}
        {register ? <>
          <label>Логин<input name="username" required maxLength={64} autoComplete="username" /></label>
          <label>Email<input name="email" type="email" required autoComplete="email" /></label>
        </> : <label>Логин немесе email<input name="identifier" required autoComplete="username" /></label>}
        <label>Құпиясөз<input name="password" type="password" required minLength={register ? 12 : undefined} maxLength={register ? 1024 : undefined}
          autoComplete={register ? 'new-password' : 'current-password'} /></label>
        {error && <p role="alert" className="error">{error}</p>}
        <button disabled={busy}>{busy ? 'Жүктелуде…' : register ? 'Тіркелу' : 'Кіру'}<ArrowRight size={18} aria-hidden="true" /></button>
      </form>
      <button className="quiet" disabled={busy} onClick={() => { setRegister(!register); setError('') }}>
        {register ? 'Кіру бетіне оралу' : 'Студент ретінде тіркелу'}
      </button>
    </section>
  </main>
}

function Empty() {
  return <div className="empty-state"><ClipboardList size={30} /><p>Деректер әзірге жоқ.</p></div>
}

function Table({ columns, rows }) {
  if (!rows.length) return <Empty />
  return <div className="table-wrap" tabIndex={0} role="region" aria-label="Деректер кестесі"><table><thead><tr>{columns.map(column => <th key={column}>{column}</th>)}</tr></thead>
    <tbody>{rows.map(({ id, values }) => <tr key={id}>{values.map((value, index) => <td key={index}>{value}</td>)}</tr>)}</tbody>
  </table></div>
}

function Editor({ kind, row, data, run }) {
  const [open, setOpen] = useState(false)
  const options = {
    sport_id: data.sports, coach_id: data.coaches, group_id: data.groups,
    weekday: days.map((name, index) => ({ id: index + 1, name })),
  }
  if (!open) return <button className="quiet" onClick={() => setOpen(true)}>{row ? 'Өңдеу' : {
    sports: 'Секция қосу', groups: 'Топ қосу', schedules: 'Жаттығу қосу',
  }[kind]}</button>
  async function submit(event) {
    event.preventDefault()
    const values = Object.fromEntries(new FormData(event.currentTarget))
    for (const key of ['sport_id', 'coach_id', 'group_id', 'weekday', 'capacity']) {
      if (key in values) values[key] = Number(values[key])
    }
    if (kind === 'groups') values.active = values.active === 'on'
    if (await run(row ? `${kind}/${row.id}` : kind, row ? 'PUT' : 'POST', values)) setOpen(false)
  }
  return <form className="editor" onSubmit={submit}>
    {Object.entries(processes[kind]).map(([field, label]) => <label key={field}>{label}
      {options[field] ? <select name={field} required defaultValue={row?.[field] || ''}>
        <option value="">Таңдаңыз</option>
        {options[field].map(option => <option key={option.id} value={option.id}>{option.name}</option>)}
      </select> : <input name={field} required defaultValue={row?.[field] || ''}
        type={field === 'capacity' ? 'number' : ['starts', 'ends'].includes(field) ? 'time' : 'text'}
        min={field === 'capacity' ? 1 : undefined} max={field === 'capacity' ? 1000 : undefined} />}
    </label>)}
    {kind === 'groups' && <label><input type="checkbox" name="active" defaultChecked={row?.active ?? true} /> Белсенді</label>}
    <div className="actions"><button>Сақтау</button><button type="button" className="quiet" onClick={() => setOpen(false)}>Болдырмау</button></div>
  </form>
}

function Decision({ id, run }) {
  return <form className="decision" onSubmit={event => {
    event.preventDefault()
    const values = new FormData(event.currentTarget, event.nativeEvent.submitter)
    run(`enrollments/${id}`, 'PATCH', Object.fromEntries(values))
  }}>
    <label>Себебі<input name="reason" maxLength={500} required /></label>
    <div className="actions"><button name="status" value="accepted">Қабылдау</button>
      <button className="quiet" name="status" value="rejected">Бас тарту</button></div>
  </form>
}

function Attendance({ data, student, run }) {
  const [entry, setEntry] = useState('')
  const entries = data.enrollments.filter(row => row.status === 'accepted')
  const group = entries.find(row => row.id === Number(entry))?.group_id
  return <>
    {student && data.stats && <p>Қатысқан {data.stats.present} · Қатыспаған {data.stats.absent} ·
      {data.stats.percentage === null ? ' пайыз есептелмеді' : ` ${data.stats.percentage}%`}</p>}
    {!student && <form className="editor" onSubmit={event => {
      event.preventDefault()
      const values = Object.fromEntries(new FormData(event.currentTarget))
      run('attendance', 'PUT', { ...values, enrollment_id: Number(values.enrollment_id),
        schedule_id: Number(values.schedule_id), present: values.present === 'yes' })
    }}>
      <label>Студент<select required name="enrollment_id" value={entry} onChange={event => setEntry(event.target.value)}>
        <option value="">Таңдаңыз</option>
        {entries.map(row => <option value={row.id} key={row.id}>{row.student} · {row.group}</option>)}
      </select></label>
      <label>Жаттығу<select required name="schedule_id" key={group}>
        <option value="">Таңдаңыз</option>
        {data.schedules.filter(row => row.group_id === group).map(row => <option value={row.id} key={row.id}>
          {days[row.weekday - 1]} · {row.starts.slice(0, 5)}
        </option>)}
      </select></label>
      <label>Күні<input required type="date" name="day" /></label>
      <label>Қатысу<select name="present"><option value="yes">Қатысты</option><option value="no">Қатыспады</option></select></label>
      <button>Белгілеу</button>
    </form>}
    <Table columns={['Күні', 'Топ', 'Қатысу']} rows={data.attendance.map(row => ({
      id: row.id, values: [row.day, data.enrollments.find(item => item.id === row.enrollment_id)?.group || '—',
        row.present ? 'Қатысты' : 'Қатыспады'],
    }))} />
  </>
}

function AccountFields({ user }) {
  return <>
    <label>Аты-жөні<input name="name" required maxLength={100} autoComplete="name" defaultValue={user?.name} /></label>
    <label>Логин<input name="username" required maxLength={64} autoComplete="username"
      defaultValue={user?.username || ''} /></label>
    <label>Email<input name="email" type="email" required maxLength={254} autoComplete="email"
      defaultValue={user?.email} /></label>
  </>
}

function Profile({ user, run }) {
  function submit(path) {
    return async event => {
      event.preventDefault()
      const form = event.currentTarget
      const data = Object.fromEntries(new FormData(form))
      if (await run(path, 'PUT', data)) {
        for (const field of form.querySelectorAll('input[type="password"]')) field.value = ''
      }
    }
  }
  return <div className="cards">
    <form className="panel" onSubmit={submit('auth/me')}>
      <h2>Жеке деректер</h2>
      <AccountFields user={user} />
      <label>Қазіргі құпиясөз<input name="current_password" type="password" required
        autoComplete="current-password" /></label>
      <button>Деректерді сақтау</button>
    </form>
    <form className="panel" onSubmit={submit('auth/me/password')}>
      <h2>Құпиясөзді ауыстыру</h2>
      <label>Қазіргі құпиясөз<input name="current_password" type="password" required
        autoComplete="current-password" /></label>
      <label>Жаңа құпиясөз<input name="new_password" type="password" required minLength={12} maxLength={1024}
        autoComplete="new-password" /></label>
      <button>Құпиясөзді сақтау</button>
    </form>
  </div>
}

function Coaches({ coaches, run }) {
  return <>
    <form className="editor" onSubmit={async event => {
      event.preventDefault()
      const form = event.currentTarget
      const payload = Object.fromEntries(new FormData(form))
      if (await run('coaches', 'POST', payload)) form.reset()
    }}>
      <h2>Жаттықтырушы қосу</h2>
      <AccountFields />
      <label>Құпиясөз<input name="password" type="password" required minLength={12} maxLength={1024} autoComplete="new-password" /></label>
      <button>Аккаунт ашу</button>
    </form>
    <Table columns={['Аты-жөні', 'Логин', 'Email']} rows={coaches.map(coach => ({
      id: coach.id, values: [coach.name, coach.username || '—', coach.email],
    }))} />
  </>
}

function Workspace({ auth, onLogout, onProfile }) {
  const { token, user } = auth
  const admin = user.role === 'admin'
  const student = user.role === 'student'
  const [tab, setTab] = useState('catalog')
  const [own, setOwn] = useState(false)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [feedback, setFeedback] = useState('')
  const [busy, setBusy] = useState(false)
  const load = useCallback(async () => {
    const endpoints = { sports: 'sports', groups: 'groups', enrollments: 'enrollments', schedules: 'schedules',
      attendance: 'attendance', notifications: 'notifications' }
    if (admin) Object.assign(endpoints, { coaches: 'coaches', overview: 'admin/dashboard' })
    if (student) Object.assign(endpoints, { ownSchedule: 'schedules?mine=true', stats: 'attendance/stats' })
    const entries = await Promise.all(Object.entries(endpoints).map(async ([key, path]) => [key, await api(path, { token })]))
    setData(Object.fromEntries(entries))
  }, [token, admin, student])
  useEffect(() => {
    load().catch(exception => {
      if (exception.status === 401) onLogout()
      else setError(exception.message)
    })
  }, [load, onLogout])
  const pending = useRef(false)
  async function run(path, method, body) {
    if (pending.current) return false
    pending.current = true
    setBusy(true)
    setError('')
    setFeedback('')
    try {
      const result = await api(path, { token, method, data: body })
      if (path === 'auth/me') onProfile(result)
      setFeedback('Өзгеріс сақталды.')
      if (!path.startsWith('auth/')) {
        try {
          await load()
        } catch (exception) {
          if (exception.status === 401) onLogout()
          else setError('Өзгеріс сақталды. Жаңа деректерді көру үшін бетті жаңартыңыз.')
        }
      }
      return true
    } catch (exception) {
      if (exception.status === 401) onLogout()
      setError(exception.message)
      return false
    } finally {
      pending.current = false
      setBusy(false)
    }
  }
  const navigationIcons = { catalog: Grid2X2, requests: ClipboardList, schedule: CalendarDays, attendance: Activity, notifications: Bell, coaches: Users, reports: ChartNoAxesCombined, profile: UserRound }
  return <div className="workspace">
    <header><div className="shell header"><Brand /><div className="header-user">
      <div className="user-avatar">{user.name.slice(0, 1)}</div><span>{user.name}<small>{roles[user.role]}</small></span>
      <button className="quiet" onClick={() => api('auth/logout', { token, method: 'POST' }).then(onLogout).catch(exception => {
        if (exception.status === 401) onLogout()
        else setError('Шығу сәтсіз аяқталды. Қайта көріңіз.')
      })}><LogOut size={16} aria-hidden="true" />Шығу</button>
    </div></div></header>
    <main className="shell">
      <nav aria-label="Бөлімдер">{Object.entries({ ...tabs[user.role], profile: 'Профиль' }).map(([key, label]) =>
        <button key={key} aria-current={key === tab ? 'page' : undefined} onClick={() => {
          setTab(key); setError(''); setFeedback('')
        }}>{(() => { const Icon = navigationIcons[key]; return <Icon size={19} aria-hidden="true" /> })()}{label}</button>)}</nav>
      <div className="page-heading"><div><span className="eyebrow">{roles[user.role]} КАБИНЕТІ</span><h1>{tab === 'profile' ? 'Профиль' : tabs[user.role][tab]}</h1></div><span className="workspace-date">{new Intl.DateTimeFormat('kk-KZ', { day: 'numeric', month: 'long', year: 'numeric' }).format(new Date())}</span></div>
      {error && <p role="alert" className="error">{error}</p>}
      {feedback && <p role="status" className="success">{feedback}</p>}
      {tab === 'reports' && admin && <Suspense fallback={<p role="status">Есептер жүктелуде…</p>}>
        <ProjectReports token={token} />
      </Suspense>}
      {!data && !error && tab !== 'reports' && <p role="status">Жүктелуде…</p>}
      {busy && <p role="status">Сақталуда…</p>}
      {data && tab !== 'reports' && <fieldset disabled={busy} aria-busy={busy}>
        {tab === 'catalog' && <>
          <section className="catalog-hero"><div><span className="eyebrow">БІРГЕ. КҮШТІРЕК.</span><h2>{student ? 'Келесі қадамың — спорт.' : admin ? 'Командаға бағыт бер.' : 'Жеңіске бірге жетеміз.'}</h2><p>{student ? 'Өзіңе ұнайтын секцияны тауып, командаңа қосыл.' : 'Секциялар, жаттығулар және қатысу — бәрі бір жерде.'}</p><span className="hero-caption"><ShieldCheck size={16} /> Университеттің спорт қауымдастығы</span></div></section>
          <div className="catalog-heading"><h2>{student ? 'Секцияңды таңда' : 'Спорт топтары'}</h2><span>{data.groups.length} топ</span></div>
          {admin && <div className="panel summary"><span>Топтар <strong>{data.overview.groups}</strong></span>
            <span>Орындар <strong>{data.overview.occupied}/{data.overview.capacity}</strong></span>
            <span>Қаралуда <strong>{data.overview.pending}</strong></span>
            <Editor kind="sports" data={data} run={run} /><Editor kind="groups" data={data} run={run} />
          </div>}
          {admin && <Table columns={['Секция', 'Сипаттама', 'Әрекет']} rows={data.sports.map(row => ({
            id: row.id, values: [row.name, row.description, <Editor kind="sports" row={row} data={data} run={run} />],
          }))} />}
          {!data.groups.length && <Empty />}
          <div className="cards">{data.groups.map(row => {
            const application = data.enrollments.find(item => item.sport === row.sport)
            return <article className="panel card" key={row.id}>
              <div className={`sport-photo sport-${row.sport.includes('Баскет') ? 'basketball' : row.sport.includes('теннис') ? 'tennis' : 'volleyball'}`}><span className="photo-tag">{row.active ? 'Тіркелу ашық' : 'Тіркелу жабық'}</span></div><div className="card-content">
              <span className="tag">{row.sport}</span><h2>{row.name}</h2>
              <p>{data.sports.find(sport => sport.id === row.sport_id)?.description}</p>
              <p><strong>{row.coach}</strong></p>
              {data.schedules.filter(slot => slot.group_id === row.id).map(slot => <p className="muted" key={slot.id}>
                {days[slot.weekday - 1]} · {slot.starts.slice(0, 5)}–{slot.ends.slice(0, 5)} · {slot.venue}
              </p>)}
              <progress aria-label="Толықтық" max={row.capacity} value={row.occupied} />
              <p>{row.occupied}/{row.capacity} · {row.available} бос орын{!row.active && ' · Жабық'}</p>
              {student && <button disabled={!row.available || Boolean(application)}
                onClick={() => run('enrollments', 'POST', { group_id: row.id })}>
                {application ? statuses[application.status] : 'Өтініш беру'}
              </button>}
              {admin && <Editor kind="groups" row={row} data={data} run={run} />}
              </div></article>
          })}</div>
        </>}
        {tab === 'requests' && <Table columns={['Студент', 'Топ', 'Күйі', 'Себебі', ...(admin ? ['Әрекет'] : [])]}
          rows={data.enrollments.map(row => ({ id: row.id, values: [row.student, row.group,
            <span className={`tag status-${row.status}`}>{statuses[row.status]}</span>, row.reason || '—',
            ...(admin ? [row.status === 'pending' ? <Decision id={row.id} run={run} /> : '—'] : [])],
          }))} />}
        {tab === 'schedule' && <>
          {admin && <Editor kind="schedules" data={data} run={run} />}
          {student && <label className="toggle"><input type="checkbox" checked={own}
            onChange={event => setOwn(event.target.checked)} /> Тек өз топтарым</label>}
          <Table columns={['Күн', 'Топ', 'Уақыт', 'Зал', 'Жаттықтырушы', ...(admin ? ['Әрекет'] : [])]}
            rows={(own ? data.ownSchedule : data.schedules).map(row => ({
              id: row.id, values: [days[row.weekday - 1], row.group,
                `${row.starts.slice(0, 5)}–${row.ends.slice(0, 5)}`, row.venue, row.coach,
                ...(admin ? [<Editor kind="schedules" row={row} data={data} run={run} />] : [])],
            }))} />
        </>}
        {tab === 'profile' && <Profile user={user} run={run} />}
        {tab === 'coaches' && admin && <Coaches coaches={data.coaches} run={run} />}
        {tab === 'attendance' && <Attendance data={data} student={student} run={run} />}
        {tab === 'notifications' && (data.notifications.length
          ? <ul className="messages">{data.notifications.map(row => <li className="panel" key={row.id}>{row.message}</li>)}</ul>
          : <Empty />)}
      </fieldset>}
      <footer className="workspace-footer"><Brand /><span>Сенің энергияң. Сенің командаң.</span></footer>
    </main>
  </div>
}

function App() {
  const [auth, setAuth] = useState(null)
  const logout = useCallback(() => setAuth(null), [])
  const updateProfile = useCallback(user => setAuth(previous => previous && { ...previous, user }), [])
  return auth ? <Workspace auth={auth} onLogout={logout} onProfile={updateProfile} /> : <Login onLogin={setAuth} />
}

const root = document.getElementById('root')
if (root) createRoot(root).render(<App />)
