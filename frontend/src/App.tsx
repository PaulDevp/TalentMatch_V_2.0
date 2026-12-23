import { useEffect, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { Link, Navigate, Route, Routes, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import axios from 'axios'
import {
  StudentDashboard, CompanyDashboard, AdminDashboard,
  StudentLayout, CompanyLayout, AdminLayout,
} from './roleLayouts'
import {
  ArrowRight, BriefcaseBusiness, Building2, ChevronRight, Moon, Search,
  Sun, Users, X, CheckCircle2, MapPin, Clock3, BarChart3,
  UserRound, FileText, MessageSquare, CalendarDays, TrendingUp,
} from 'lucide-react'

type Role = 'STUDENT' | 'COMPANY' | 'ADMIN'
type Auth = { accessToken: string; role: Role; name: string } | null

function showSystemToast(message: string, type: 'success' | 'error' = 'success') {
  window.dispatchEvent(new CustomEvent('talentmatch-toast', { detail: { message, type } }))
}

function SystemToast() {
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' } | null>(null)
  useEffect(() => {
    function handleToast(event: Event) {
      const detail = (event as CustomEvent<{ message: string; type: 'success' | 'error' }>).detail
      setToast(detail)
      window.setTimeout(() => setToast(current => current === detail ? null : current), 4200)
    }
    window.addEventListener('talentmatch-toast', handleToast)
    return () => window.removeEventListener('talentmatch-toast', handleToast)
  }, [])
  if (!toast) return null
  return (
    <div className={`system-toast ${toast.type}`} role="status" aria-live="polite">
      <div className="system-toast-icon">{toast.type === 'success' ? <CheckCircle2 /> : <X />}</div>
      <div><strong>{toast.type === 'success' ? 'Acción completada' : 'No fue posible continuar'}</strong><span>{toast.message}</span></div>
      <button onClick={() => setToast(null)} aria-label="Cerrar">×</button>
    </div>
  )
}
type Opportunity = {
  id: number; title: string; description: string; opportunity_type: string;
  modality: string; location: string | null; vacancies: number; required_skills: string | null
}

const configuredApiUrl = import.meta.env.VITE_API_URL?.replace(/\/$/, '')
const apiBaseUrl = configuredApiUrl?.includes('talentmatch-api.onrender.com')
  ? `${window.location.origin}/api`
  : configuredApiUrl
    ? `${configuredApiUrl}/api`
    : '/api'

const api = axios.create({ baseURL: apiBaseUrl })

api.interceptors.request.use((config) => {
  const raw = localStorage.getItem('talentmatch_auth')
  if (raw) {
    try {
      const auth = JSON.parse(raw) as { accessToken?: string }
      if (auth?.accessToken) config.headers.Authorization = `Bearer ${auth.accessToken}`
    } catch {
      localStorage.removeItem('talentmatch_auth')
    }
  }
  return config
})

function readAuth(): Auth {
  const value = localStorage.getItem('talentmatch_auth')
  return value ? JSON.parse(value) : null
}

function ThemeButton() {
  const [dark, setDark] = useState(() => {
    const saved = localStorage.getItem('talentmatch_theme')
    return saved ? saved === 'dark' : window.matchMedia('(prefers-color-scheme: dark)').matches
  })
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light'
    localStorage.setItem('talentmatch_theme', dark ? 'dark' : 'light')
  }, [dark])
  return <button className="icon-button" onClick={() => setDark(v => !v)} aria-label="Cambiar tema">{dark ? <Sun /> : <Moon />}</button>
}

function Header({ auth, onLogout }: { auth: Auth; onLogout: () => void }) {
  return (
    <header className="topbar">
      <Link className="brand" to="/" aria-label="TalentMatch inicio">
        <span className="brand-mark">TM</span><span>TalentMatch</span>
      </Link>
      <nav className="public-nav">
        <a href="/#como-funciona">Cómo funciona</a>
        <a href="/#beneficios">Beneficios</a>
        <Link to="/opportunities">Oportunidades</Link>
      </nav>
      <div className="header-actions">
        <ThemeButton />
        {auth ? (
          <>
            <Link className="button secondary" to="/dashboard">Mi espacio</Link>
            <button className="avatar" onClick={onLogout} title="Cerrar sesión">{auth.name.slice(0, 1).toUpperCase()}</button>
          </>
        ) : (
          <>
            <Link className="button ghost" to="/auth?mode=login">Iniciar sesión</Link>
            <Link className="button primary" to="/auth?mode=register">Crear cuenta</Link>
          </>
        )}
      </div>
    </header>
  )
}

function Landing() {
  return (
    <main>
      <section className="hero-section">
        <div className="hero-copy">
          <div className="eyebrow"><span></span> Conexiones profesionales inteligentes</div>
          <h1>El talento encuentra su oportunidad.<br /><em>Las empresas encuentran su futuro.</em></h1>
          <p>Conecta competencias reales con oportunidades que impulsan carreras y organizaciones.</p>
          <div className="hero-actions">
            <Link className="button primary large" to="/auth?mode=register&role=STUDENT">Soy estudiante <ArrowRight /></Link>
            <Link className="button secondary large" to="/auth?mode=register&role=COMPANY">Soy empresa <Building2 /></Link>
          </div>
          <div className="proof">
            <div><strong>100%</strong><span>criterios explicables</span></div>
            <div><strong>24/7</strong><span>acceso a oportunidades</span></div>
          </div>
        </div>
        <div className="hero-visual" aria-label="Vista previa de oportunidades">
          <div className="orbit orbit-one"></div><div className="orbit orbit-two"></div>
          <div className="match-card main-card">
            <div className="match-card-head"><div className="company-logo">NT</div><span>Alta compatibilidad</span></div>
            <h3>Práctica en Analítica de Datos</h3>
            <p>NovaTech · Híbrido</p>
            <div className="skill-row"><span>Python</span><span>SQL</span><span>Power BI</span></div>
            <div className="score"><strong>92%</strong><span>Compatibilidad</span></div>
          </div>
          <div className="floating-card candidate-card"><Users /><div><strong>Perfiles</strong><span>profesionales</span></div></div>
          <div className="floating-card verified-card"><CheckCircle2 /><div><strong>Empresas</strong><span>verificadas</span></div></div>
        </div>
      </section>
      <section className="steps-section" id="como-funciona">
        <div className="section-heading"><span>01 · CONECTA</span><h2>Una oportunidad, muchas posibilidades</h2></div>
        <div className="steps-grid">
          {[['01','Construye tu perfil','Convierte formación, experiencia y evidencias en una identidad profesional verificable.'],
            ['02','Descubre compatibilidad','Compara tu perfil con oportunidades mediante criterios transparentes.'],
            ['03','Conecta directamente','Postula, recibe invitaciones y conversa con empresas sin intermediarios.']].map(([n,t,d]) =>
            <article key={n}><b>{n}</b><h3>{t}</h3><p>{d}</p></article>)}
        </div>
      </section>
      <section className="audience-section" id="beneficios">
        <article><div className="audience-icon"><UserRound /></div><h2>Para estudiantes</h2><p>Haz visible tu potencial y controla cada etapa de tus procesos profesionales.</p><ul><li><CheckCircle2 /> Perfil profesional completo</li><li><CheckCircle2 /> Matching explicable</li><li><CheckCircle2 /> Invitaciones directas</li></ul></article>
        <article><div className="audience-icon"><Building2 /></div><h2>Para empresas</h2><p>Encuentra talento universitario y gestiona tus procesos con criterios objetivos.</p><ul><li><CheckCircle2 /> Descubrimiento de talento</li><li><CheckCircle2 /> Evaluación colaborativa</li><li><CheckCircle2 /> Reportes de selección</li></ul></article>
      </section>
    </main>
  )
}

function AuthPage({ auth }: { auth: Auth }) {
  const navigate = useNavigate()
  const params = new URLSearchParams(window.location.search)
  const [mode, setMode] = useState<'login' | 'register' | 'reset'>(
    params.get('mode') === 'register' ? 'register' : params.get('mode') === 'reset' ? 'reset' : 'login',
  )
  const [role, setRole] = useState<Role>((params.get('role') as Role) || 'STUDENT')
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  if (auth) return <Navigate to="/dashboard" replace />

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    const data = new FormData(event.currentTarget)
    try {
      if (mode === 'reset') {
        await api.post('/auth/password-reset/request', { email: data.get('email') })
        setError('')
        setMessage('Si el correo existe, recibirás instrucciones de recuperación.')
        return
      }
      const payload = mode === 'register'
        ? { email: data.get('email'), password: data.get('password'), full_name: data.get('name'), role }
        : { email: data.get('email'), password: data.get('password') }
      const response = await api.post(`/auth/${mode}`, payload)
      localStorage.setItem('talentmatch_auth', JSON.stringify({
        accessToken: response.data.access_token, role: response.data.role,
        name: mode === 'register' ? String(data.get('name')) : String(data.get('email')).split('@')[0],
      }))
      window.location.href = '/dashboard'
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'No fue posible completar la solicitud')
    }
  }

  return (
    <main className="auth-shell">
      <div className="auth-aside">
        <Link className="brand" to="/"><span className="brand-mark">TM</span><span>TalentMatch</span></Link>
        <div className="auth-aside-content">
          <span className="auth-aside-kicker">CONEXIONES CON PROPÓSITO</span>
          <blockquote>Conectar el potencial con las oportunidades correctas transforma carreras y organizaciones.</blockquote>
          <div className="auth-benefits">
            <span>Perfiles profesionales</span>
            <span>Matching inteligente</span>
            <span>Conexión directa</span>
          </div>
        </div>
      </div>
      <section className="auth-panel">
        <button className="close-auth" onClick={() => navigate('/')} aria-label="Cerrar"><X /></button>
        <div className="auth-content">
          <span className="eyebrow">{mode === 'login' ? 'BIENVENIDO DE NUEVO' : mode === 'reset' ? 'RECUPERA TU ACCESO' : 'ÚNETE A TALENTMATCH'}</span>
          <h1>{mode === 'login' ? 'Inicia sesión' : mode === 'reset' ? 'Recuperar contraseña' : 'Crea tu cuenta'}</h1>
          {mode === 'register' && <div className="role-switch">
            <button className={role === 'STUDENT' ? 'active' : ''} onClick={() => setRole('STUDENT')}><UserRound />Estudiante</button>
            <button className={role === 'COMPANY' ? 'active' : ''} onClick={() => setRole('COMPANY')}><Building2 />Empresa</button>
          </div>}
          <form onSubmit={submit}>
            {mode === 'register' && <label>Nombre completo o razón social<input name="name" required minLength={3} /></label>}
            <label>Correo electrónico<input name="email" type="email" required /></label>
            {mode !== 'reset' && <label>Contraseña<input name="password" type="password" required minLength={10} /></label>}
            {error && <div className="form-error">{error}</div>}
            {message && <div className="form-message">{message}</div>}
            <button className="button primary auth-submit" type="submit">{mode === 'login' ? 'Iniciar sesión' : mode === 'reset' ? 'Enviar solicitud' : 'Crear cuenta'}<ChevronRight /></button>
          </form>
          {mode === 'login' && <p className="auth-switch"><button onClick={() => setMode('reset')}>¿Olvidaste tu contraseña?</button></p>}
          <p className="auth-switch">{mode === 'login' ? '¿No tienes cuenta?' : '¿Ya tienes cuenta?'}{' '}
            <button onClick={() => { setMessage(''); setMode(mode === 'login' ? 'register' : 'login') }}>{mode === 'login' ? 'Crear cuenta' : 'Iniciar sesión'}</button>
          </p>
        </div>
      </section>
    </main>
  )
}

function Opportunities({ auth }: { auth: Auth }) {
  const [search, setSearch] = useState('')
  const [modality, setModality] = useState('')
  const [message, setMessage] = useState('')
  const { data, isLoading, isError } = useQuery({
    queryKey: ['opportunities', search, modality],
    queryFn: async () => (await api.get('/opportunities', { params: { search, modality } })).data as Opportunity[],
  })
  async function apply(id: number) {
    if (!auth) { window.location.href = '/auth?mode=login'; return }
    try {
      await api.post(`/opportunities/${id}/applications`, { motivation: '' }, { headers: { Authorization: `Bearer ${auth.accessToken}` } })
      showSystemToast('Postulación enviada correctamente', 'success')
    } catch (e: any) { showSystemToast(e?.response?.data?.detail || 'No fue posible enviar la postulación', 'error') }
  }
  async function createOpportunity(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    try {
      await api.post('/opportunities', {
        title: data.get('title'),
        description: data.get('description'),
        opportunity_type: data.get('opportunity_type'),
        modality: data.get('modality'),
        location: data.get('location'),
        vacancies: Number(data.get('vacancies')) || 1,
        required_skills: data.get('required_skills'),
      }, { headers: { Authorization: `Bearer ${auth?.accessToken}` } })
      setMessage('Convocatoria creada')
      window.location.reload()
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || 'No fue posible crear la convocatoria')
    }
  }
  return (
    <main className="page-shell">
      <div className="page-heading"><div><span>EXPLORA TU SIGUIENTE PASO</span><h1>Oportunidades</h1></div></div>
      <div className="search-bar"><Search /><input value={search} onChange={e => setSearch(e.target.value)} placeholder="Busca por título, empresa o competencia" /><select value={modality} onChange={e => setModality(e.target.value)}><option value="">Todas las modalidades</option><option>Presencial</option><option>Virtual</option><option>Híbrido</option></select></div>
      {auth?.role === 'COMPANY' && <form className="module-form opportunity-create" onSubmit={createOpportunity}>
        <label>Título<input name="title" required /></label>
        <label>Tipo<select name="opportunity_type"><option>Prácticas preprofesionales</option><option>Prácticas profesionales</option><option>Proyecto universitario</option><option>Investigación</option><option>Formación</option><option>Laboral</option></select></label>
        <label>Modalidad<select name="modality"><option>Presencial</option><option>Virtual</option><option>Híbrido</option></select></label>
        <label>Ubicación<input name="location" /></label>
        <label>Vacantes<input name="vacancies" type="number" min="1" defaultValue="1" /></label>
        <label>Competencias<input name="required_skills" placeholder="Python, SQL, Comunicación" /></label>
        <label>Descripción<textarea name="description" required /></label>
        {message && <div className="form-message">{message}</div>}
        <button className="button primary" type="submit">Publicar convocatoria</button>
      </form>}
      {isLoading && <div className="loading-grid">{[1,2,3].map(i => <div className="skeleton" key={i}></div>)}</div>}
      {isError && <div className="form-error">No fue posible cargar las oportunidades.</div>}
      {!isLoading && data?.length === 0 && <div className="empty-state"><BriefcaseBusiness /><h2>Aún no hay oportunidades publicadas</h2><p>Vuelve pronto o crea una alerta personalizada.</p></div>}
      <div className="opportunity-grid">{data?.map(item => (
        <article className="opportunity-card" key={item.id}>
          <div className="opportunity-card-top"><div className="company-logo">{item.title.slice(0,2).toUpperCase()}</div><span>{item.opportunity_type}</span></div>
          <h2>{item.title}</h2><p>{item.description}</p>
          <div className="opportunity-meta"><span><MapPin />{item.location || 'Ubicación por definir'}</span><span><Clock3 />{item.modality}</span></div>
          <div className="card-footer"><span>{item.vacancies} vacante{item.vacancies === 1 ? '' : 's'}</span>{auth?.role === 'STUDENT' ? <button className="button primary" onClick={() => apply(item.id)}>Postularme</button> : auth?.role === 'COMPANY' ? <span>Gestión empresarial</span> : <button className="button primary" onClick={() => apply(item.id)}>Postularme</button>}</div>
        </article>
      ))}</div>
    </main>
  )
}

function Dashboard({ auth, onLogout }: { auth: Auth; onLogout: () => void }) {
  if (!auth) return <Navigate to="/auth?mode=login" replace />
  if (auth.role === 'STUDENT') return <StudentDashboard auth={auth} onLogout={onLogout} />
  if (auth.role === 'COMPANY') return <CompanyDashboard auth={auth} onLogout={onLogout} />
  return <AdminDashboard auth={auth} onLogout={onLogout} />
}

function ModulePage({ auth }: { auth: Auth }) {
  const path = window.location.pathname
  const headers = { Authorization: `Bearer ${auth?.accessToken}` }
  const [message, setMessage] = useState('')
  const [adminUserSearch, setAdminUserSearch] = useState('')
  const [adminUserRole, setAdminUserRole] = useState('ALL')
  const [adminUserStatus, setAdminUserStatus] = useState('ALL')
  const profileQuery = useQuery({
    queryKey: ['profile', path],
    enabled: path === '/profile',
    queryFn: async () => (await api.get('/me/student-profile', { headers })).data,
  })
  const competenciesQuery = useQuery({
    queryKey: ['competencies', path],
    enabled: path === '/competencies',
    queryFn: async () => (await api.get('/me/competencies', { headers })).data,
  })
  const applicationsQuery = useQuery({
    queryKey: ['applications', path],
    enabled: path === '/applications' && auth?.role === 'STUDENT',
    queryFn: async () => (await api.get('/me/applications', { headers })).data,
  })
  const invitationsQuery = useQuery({
    queryKey: ['invitations', path],
    enabled: path === '/invitations',
    queryFn: async () => (await api.get('/me/invitations', { headers })).data,
  })
  const notificationsQuery = useQuery({
    queryKey: ['notifications', path],
    enabled: path === '/messages',
    queryFn: async () => (await api.get('/me/notifications', { headers })).data,
  })
  const eventsQuery = useQuery({
    queryKey: ['events', path],
    enabled: path === '/agenda',
    queryFn: async () => (await api.get('/me/events', { headers })).data,
  })
  const companyQuery = useQuery({
    queryKey: ['company', path],
    enabled: path === '/company',
    queryFn: async () => (await api.get('/me/company', { headers })).data,
  })
  const talentQuery = useQuery({
    queryKey: ['talent', path],
    enabled: path === '/talent',
    queryFn: async () => {
      try {
        return (await api.get('/talent-discovery', { headers })).data
      } catch {
        return []
      }
    },
  })
  const adminCompaniesQuery = useQuery({
    queryKey: ['admin-companies', path],
    enabled: path === '/admin/companies',
    queryFn: async () => (await api.get('/admin/companies', { headers })).data,
  })
  const adminReportsQuery = useQuery({
    queryKey: ['admin-reports', path],
    enabled: path === '/admin/reports',
    queryFn: async () => (await api.get('/admin/reports', { headers })).data,
  })
  const adminAuditQuery = useQuery({
    queryKey: ['admin-audit', path],
    enabled: path === '/admin/audit',
    queryFn: async () => (await api.get('/admin/audit', { headers })).data,
  })
  const adminUsersQuery = useQuery({
    queryKey: ['admin-users', path],
    enabled: path === '/admin/users' || path === '/admin/students',
    queryFn: async () => (await api.get('/admin/users', { headers })).data,
  })
  const adminSettingsQuery = useQuery({
    queryKey: ['admin-settings', path],
    enabled: path === '/admin/configuration',
    queryFn: async () => (await api.get('/admin/settings', { headers })).data,
  })
  const filteredAdminUsers = (adminUsersQuery.data || []).filter((item: any) => {
    const search = adminUserSearch.trim().toLowerCase()
    return (!search || item.full_name.toLowerCase().includes(search) || item.email.toLowerCase().includes(search))
      && (adminUserRole === 'ALL' || item.role === adminUserRole)
      && (adminUserStatus === 'ALL' || (adminUserStatus === 'ACTIVE') === item.is_active)
  })
  const proposalsQuery = useQuery({
    queryKey: ['proposals', path],
    enabled: path === '/invitations' || path === '/proposals',
    queryFn: async () => (await api.get('/me/proposals', { headers })).data,
  })
  const companyApplicationsQuery = useQuery({
    queryKey: ['company-applications', path],
    enabled: path === '/applications' && auth?.role === 'COMPANY',
    queryFn: async () => (await api.get('/me/company/applications', { headers })).data,
  })
  const conversationsQuery = useQuery({
    queryKey: ['conversations', path],
    enabled: path === '/messages',
    queryFn: async () => (await api.get('/me/conversations', { headers })).data,
  })
  const documentsQuery = useQuery({
    queryKey: ['documents', path],
    enabled: path === '/documents',
    queryFn: async () => (await api.get('/documents', { headers })).data,
  })
  const academicQuery = useQuery({
    queryKey: ['academic-data', path],
    enabled: ['/education','/experience','/projects','/certifications','/languages'].includes(path),
    queryFn: async () => ({
      education: (await api.get('/me/education', { headers })).data,
      experience: (await api.get('/me/experience', { headers })).data,
      projects: (await api.get('/me/projects', { headers })).data,
      certifications: (await api.get('/me/certifications', { headers })).data,
      languages: (await api.get('/me/languages', { headers })).data,
    }),
  })

  async function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    try {
      await api.patch('/me/student-profile', {
        university: data.get('university'),
        career: data.get('career'),
        semester: Number(data.get('semester')) || null,
        gpa: Number(data.get('gpa')) || null,
        location: data.get('location'),
        presentation: data.get('presentation'),
      }, { headers })
      setMessage('Perfil actualizado')
      profileQuery.refetch()
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || 'No fue posible actualizar el perfil')
    }
  }

  async function saveCompany(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    try {
      await api.patch('/me/company', {
        legal_name: data.get('legal_name'),
        commercial_name: data.get('commercial_name'),
        ruc: data.get('ruc'),
        sector: data.get('sector'),
        description: data.get('description'),
        website: data.get('website'),
      }, { headers })
      setMessage('Datos empresariales guardados')
      companyQuery.refetch()
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || 'No fue posible guardar los datos')
    }
  }

  async function saveCompetency(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    try {
      await api.post('/me/competencies', {
        name: data.get('name'),
        category: data.get('category'),
        level: Number(data.get('level')),
        description: data.get('description'),
        evidence_url: data.get('evidence_url'),
      }, { headers })
      setMessage('Competencia registrada. Pendiente de validación.')
      competenciesQuery.refetch()
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || 'No fue posible registrar la competencia')
    }
  }

  async function verifyCompany(companyId: number, status: 'VERIFIED' | 'REJECTED' | 'SUSPENDED') {
    try {
      await api.patch(`/admin/companies/${companyId}/verification`, {
        status,
        observations: status === 'VERIFIED' ? 'Verificación aprobada por la administración.' : 'Revisión administrativa registrada.',
      }, { headers })
      adminCompaniesQuery.refetch()
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || 'No fue posible actualizar la empresa')
    }
  }

  async function updateAdminUser(userId: number, event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    try {
      await api.patch(`/admin/users/${userId}/account`, {
        email: data.get('email'),
        full_name: data.get('full_name'),
        role: data.get('role'),
        is_active: data.get('is_active') === 'true',
        reason: data.get('reason'),
      }, { headers })
      adminUsersQuery.refetch()
      setMessage('Usuario actualizado')
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || 'No fue posible actualizar el usuario')
    }
  }

  async function saveSystemSettings(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    try {
      await api.patch('/admin/settings', {
        platform_name: data.get('platform_name'),
        support_email: data.get('support_email'),
        maintenance_mode: data.get('maintenance_mode') ? 'true' : 'false',
        opportunity_notifications: data.get('opportunity_notifications') ? 'true' : 'false',
      }, { headers })
      setMessage('Configuración guardada')
      adminSettingsQuery.refetch()
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || 'No fue posible guardar la configuración')
    }
  }

  async function downloadExport(path: string, filename: string) {
    try {
      const response = await api.get(path, { headers, responseType: 'blob' })
      const url = URL.createObjectURL(response.data)
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = filename
      anchor.click()
      URL.revokeObjectURL(url)
    } catch {
      setMessage('No fue posible generar la exportación')
    }
  }

  async function downloadCandidateDocument(documentId: number, filename: string) {
    try {
      const response = await api.get(`/documents/${documentId}`, {
        headers,
        responseType: 'blob',
      })
      const url = URL.createObjectURL(response.data)
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = filename
      anchor.click()
      URL.revokeObjectURL(url)
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || 'No fue posible abrir el documento')
    }
  }

  async function saveAcademic(pathName: string, event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const endpoints: Record<string, string> = {
      '/education': '/me/education',
      '/experience': '/me/experience',
      '/projects': '/me/projects',
      '/certifications': '/me/certifications',
      '/languages': '/me/languages',
    }
    const payload = Object.fromEntries(Array.from(data.entries()))
    try {
      await api.post(endpoints[pathName], payload, { headers })
      setMessage('Información registrada correctamente')
      academicQuery.refetch()
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || 'No fue posible registrar la información')
    }
  }

  async function respondInvitation(invitationId: number, status: 'ACCEPTED' | 'REJECTED') {
    try {
      await api.patch(`/invitations/${invitationId}`, null, { params: { status }, headers })
      setMessage(status === 'ACCEPTED' ? 'Invitación aceptada' : 'Invitación rechazada')
      window.location.reload()
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || 'No fue posible responder')
    }
  }

  async function respondProposal(proposalId: number, status: 'ACCEPTED' | 'REJECTED' | 'REQUEST_INFO') {
    try {
      await api.patch(`/proposals/${proposalId}`, null, { params: { status }, headers })
      setMessage('Respuesta registrada')
      proposalsQuery.refetch()
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || 'No fue posible responder')
    }
  }

  async function markConversationRead(conversationId: number) {
    try {
      await api.patch(`/conversations/${conversationId}/read`, null, { headers })
      conversationsQuery.refetch()
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || 'No fue posible actualizar la lectura')
    }
  }

  async function sendConversationMessage(opportunityId: number | null, otherUserId: number, event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const body = String(data.get('body') || '').trim()
    if (!body) return
    try {
      await api.post('/conversations/messages', {
        other_user_id: otherUserId,
        opportunity_id: opportunityId,
        body,
      }, { headers })
      conversationsQuery.refetch()
      event.currentTarget.reset()
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || 'No fue posible enviar el mensaje')
    }
  }

  async function respondEvent(eventId: number, response: 'ACCEPTED' | 'DECLINED') {
    try {
      await api.patch(`/events/${eventId}/response`, { response }, { headers })
      eventsQuery.refetch()
      setMessage('Respuesta registrada')
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || 'No fue posible responder')
    }
  }

  async function updateApplicationStatus(applicationId: number, status: string) {
    try {
      await api.patch(`/applications/${applicationId}/status`, { status }, { headers })
      companyApplicationsQuery.refetch()
      setMessage('Estado del candidato actualizado')
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || 'No fue posible actualizar el candidato')
    }
  }

  async function createEvent(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    try {
      await api.post('/events', {
        title: data.get('title'),
        description: data.get('description'),
        start_at: data.get('start_at'),
        end_at: data.get('end_at'),
      }, { headers })
      setMessage('Evento creado')
      eventsQuery.refetch()
      event.currentTarget.reset()
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || 'No fue posible crear el evento')
    }
  }

  async function uploadDocument(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const file = data.get('file') as File
    if (!file || file.size === 0) {
      setMessage('Selecciona un archivo')
      return
    }
    const form = new FormData()
    form.append('file', file)
    try {
      await api.post(`/documents?category=${encodeURIComponent(String(data.get('category')))}`, form, { headers })
      setMessage('Documento cargado')
      documentsQuery.refetch()
      event.currentTarget.reset()
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || 'No fue posible cargar el documento')
    }
  }

  const titles: Record<string, string> = {
    '/profile': 'Mi perfil profesional',
    '/documents': 'Mis documentos',
    '/competencies': 'Mis competencias',
    '/education': 'Formación académica',
    '/experience': 'Experiencia profesional',
    '/projects': 'Proyectos',
    '/certifications': 'Certificaciones',
    '/languages': 'Idiomas',
    '/applications': auth?.role === 'COMPANY' ? 'Postulantes' : 'Mis postulaciones',
    '/invitations': 'Invitaciones',
    '/proposals': 'Propuestas empresariales',
    '/messages': 'Mensajes y notificaciones',
    '/agenda': 'Mi agenda',
    '/company': 'Mi empresa',
    '/talent': 'Descubrir talento',
    '/admin/companies': 'Verificación de empresas',
    '/admin/users': 'Gestión de usuarios',
    '/admin/students': 'Gestión de usuarios',
    '/admin/moderation': 'Moderación',
    '/admin/reports': 'Reportes administrativos',
    '/admin/audit': 'Auditoría del sistema',
    '/admin/system': 'Estado del sistema',
    '/admin/configuration': 'Configuración general',
  }
  return (
    <div className="role-content module-role-content">
          <div className="welcome"><div><span>GESTIÓN DE TALENTMATCH</span><h1>{titles[path] || 'Módulo'}</h1></div></div>
          {path === '/profile' && <form className="module-form" onSubmit={saveProfile}>
            <label>Universidad o institución<input name="university" defaultValue={profileQuery.data?.university || ''} /></label>
            <label>Carrera profesional<input name="career" defaultValue={profileQuery.data?.career || ''} /></label>
            <label>Semestre<input name="semester" type="number" min="1" max="12" defaultValue={profileQuery.data?.semester || ''} /></label>
            <label>Promedio académico<input name="gpa" type="number" min="0" max="20" step="0.01" defaultValue={profileQuery.data?.gpa || ''} /></label>
            <label>Ubicación<input name="location" defaultValue={profileQuery.data?.location || ''} /></label>
            <label>Presentación profesional<textarea name="presentation" defaultValue={profileQuery.data?.presentation || ''} /></label>
            {message && <div className="form-message">{message}</div>}
            <button className="button primary" type="submit">Guardar perfil</button>
          </form>}
          {path === '/documents' && <>
            <form className="module-form" onSubmit={uploadDocument}>
              <label>Categoría<select name="category"><option>CV</option><option>CERTIFICATE</option><option>EVIDENCE</option><option>PORTFOLIO</option><option>COMPANY_DOCUMENT</option></select></label>
              <label>Archivo<input name="file" type="file" accept=".pdf,.jpg,.jpeg,.png" required /></label>
              {message && <div className="form-message">{message}</div>}
              <button className="button primary" type="submit">Cargar documento</button>
            </form>
            <div className="module-list" style={{marginTop:'16px'}}>{documentsQuery.data?.length ? documentsQuery.data.map((item:any) => (
              <article key={item.id}><strong>{item.original_name}</strong><p>{item.category} · {(item.size_bytes / 1024).toFixed(1)} KB</p><span>{item.sha256.slice(0,16)}</span></article>
            )) : <div className="empty-state compact"><FileText /><h3>No tienes documentos cargados</h3></div>}</div>
          </>}
          {path === '/competencies' && <>
            <form className="module-form" onSubmit={saveCompetency}>
              <label>Nombre de la competencia<input name="name" required /></label>
              <label>Categoría<select name="category"><option>Técnicas</option><option>Digitales</option><option>Profesionales</option><option>Comunicativas</option><option>Liderazgo</option><option>Gestión</option><option>Idiomas</option></select></label>
              <label>Nivel (1-5)<input name="level" type="number" min="1" max="5" defaultValue="1" /></label>
              <label>Evidencia o certificación<input name="evidence_url" placeholder="URL opcional" /></label>
              <label>Descripción<textarea name="description" /></label>
              {message && <div className="form-message">{message}</div>}
              <button className="button primary" type="submit">Registrar competencia</button>
            </form>
            <div className="module-list" style={{marginTop:'16px'}}>{competenciesQuery.data?.length ? competenciesQuery.data.map((item:any) => (
              <article key={item.id}><strong>{item.name}</strong><p>{item.category} · Nivel {item.level}</p><span>{item.validation_status}</span></article>
            )) : <div className="empty-state compact"><TrendingUp /><h3>No tienes competencias registradas</h3></div>}</div>
          </>}
          {path === '/education' && <>
            <form className="module-form" onSubmit={(event) => saveAcademic(path, event)}><label>Institución<input name="institution" required /></label><label>Carrera o grado<input name="degree" required /></label><label>Inicio<input name="start_date" type="date" /></label><label>Finalización<input name="end_date" type="date" /></label><label>Estado<select name="status"><option>IN_PROGRESS</option><option>COMPLETED</option></select></label>{message && <div className="form-message">{message}</div>}<button className="button primary" type="submit">Agregar formación</button></form>
            <div className="module-list" style={{marginTop:'16px'}}>{academicQuery.data?.education.map((item:any) => <article key={item.id}><strong>{item.degree}</strong><p>{item.institution}</p><span>{item.status}</span></article>)}</div>
          </>}
          {path === '/experience' && <>
            <form className="module-form" onSubmit={(event) => saveAcademic(path, event)}><label>Organización<input name="organization" required /></label><label>Cargo<input name="role" required /></label><label>Inicio<input name="start_date" type="date" /></label><label>Finalización<input name="end_date" type="date" /></label><label>Descripción<textarea name="description" /></label>{message && <div className="form-message">{message}</div>}<button className="button primary" type="submit">Agregar experiencia</button></form>
            <div className="module-list" style={{marginTop:'16px'}}>{academicQuery.data?.experience.map((item:any) => <article key={item.id}><strong>{item.role}</strong><p>{item.organization}</p><span>{item.start_date || ''} · {item.end_date || 'Actual'}</span></article>)}</div>
          </>}
          {path === '/projects' && <>
            <form className="module-form" onSubmit={(event) => saveAcademic(path, event)}><label>Nombre del proyecto<input name="name" required /></label><label>Rol<input name="role" /></label><label>Enlace<input name="url" type="url" /></label><label>Descripción<textarea name="description" /></label>{message && <div className="form-message">{message}</div>}<button className="button primary" type="submit">Agregar proyecto</button></form>
            <div className="module-list" style={{marginTop:'16px'}}>{academicQuery.data?.projects.map((item:any) => <article key={item.id}><strong>{item.name}</strong><p>{item.description}</p><span>{item.role || 'Proyecto'}</span></article>)}</div>
          </>}
          {path === '/certifications' && <>
            <form className="module-form" onSubmit={(event) => saveAcademic(path, event)}><label>Certificación<input name="name" required /></label><label>Entidad emisora<input name="issuer" required /></label><label>Fecha<input name="issue_date" type="date" /></label><label>Credencial<input name="credential_url" type="url" /></label>{message && <div className="form-message">{message}</div>}<button className="button primary" type="submit">Agregar certificación</button></form>
            <div className="module-list" style={{marginTop:'16px'}}>{academicQuery.data?.certifications.map((item:any) => <article key={item.id}><strong>{item.name}</strong><p>{item.issuer}</p><span>{item.issue_date || 'Fecha no indicada'}</span></article>)}</div>
          </>}
          {path === '/languages' && <>
            <form className="module-form" onSubmit={(event) => saveAcademic(path, event)}><label>Idioma<input name="language" required /></label><label>Nivel<select name="level"><option>Básico</option><option>Intermedio</option><option>Avanzado</option><option>Nativo</option></select></label>{message && <div className="form-message">{message}</div>}<button className="button primary" type="submit">Agregar idioma</button></form>
            <div className="module-list" style={{marginTop:'16px'}}>{academicQuery.data?.languages.map((item:any) => <article key={item.id}><strong>{item.language}</strong><span>{item.level}</span></article>)}</div>
          </>}
          {path === '/applications' && auth?.role === 'STUDENT' && <div className="module-list">{applicationsQuery.data?.length ? applicationsQuery.data.map((item: any) => (
            <article key={item.id}><strong>Postulación #{item.id}</strong><span>{item.status}</span><small>Compatibilidad: {item.compatibility_score}%</small></article>
          )) : <div className="empty-state compact"><FileText /><h3>No tienes postulaciones</h3></div>}</div>}
          {path === '/applications' && auth?.role === 'COMPANY' && <div className="candidate-list">{companyApplicationsQuery.data?.length ? companyApplicationsQuery.data.map((item: any) => (
            <article className="candidate-detail-card" key={item.id}>
              <div className="candidate-detail-head">
                <div className="candidate-avatar">{item.student_name?.slice(0,1).toUpperCase() || 'E'}</div>
                <div><strong>{item.student_name}</strong><p>{item.career || 'Carrera no registrada'} · {item.university || 'Universidad no registrada'}</p><small>{item.location || 'Ubicación no registrada'} · Semestre {item.semester || '—'} · Promedio {item.gpa ?? '—'} · Perfil {item.profile_completion}%</small></div>
                <div className="candidate-score">{item.compatibility_score}%<span>compatibilidad</span></div>
              </div>
              {item.presentation && <p className="candidate-presentation">{item.presentation}</p>}
              {item.student_email && <p className="candidate-email">{item.student_email}</p>}
              <div className="candidate-detail-grid">
                <section><h3>Competencias</h3>{item.competencies?.length ? item.competencies.map((skill: any, index: number) => <span className="candidate-chip" key={index}>{skill.name} · Nivel {skill.level}</span>) : <p>No registra competencias.</p>}</section>
                <section><h3>Experiencia</h3>{item.experience?.length ? item.experience.map((row: any, index: number) => <p key={index}><strong>{row.role}</strong> · {row.organization}</p>) : <p>No registra experiencia.</p>}</section>
                <section><h3>Proyectos</h3>{item.projects?.length ? item.projects.map((row: any, index: number) => <p key={index}><strong>{row.name}</strong>{row.url ? ` · ${row.url}` : ''}</p>) : <p>No registra proyectos.</p>}</section>
                <section><h3>Documentos</h3>{item.documents?.length ? item.documents.map((doc: any) => <button key={doc.id} type="button" className="candidate-document" onClick={() => downloadCandidateDocument(doc.id, doc.original_name)}>{doc.original_name} · {doc.category}</button>) : <p>No adjuntó documentos.</p>}</section>
              </div>
              <div className="candidate-process"><span>{item.status}</span><small>Postulación #{item.id} · Convocatoria #{item.opportunity_id}</small></div>
              <div className="row-actions"><button className="button secondary" onClick={() => updateApplicationStatus(item.id, 'IN_REVIEW')}>En revisión</button><button className="button secondary" onClick={() => updateApplicationStatus(item.id, 'PRESELECTED')}>Preseleccionar</button><button className="button primary" onClick={() => updateApplicationStatus(item.id, 'INTERVIEW')}>Entrevista</button><button className="button primary" onClick={() => updateApplicationStatus(item.id, 'SELECTED')}>Seleccionar</button><button className="button secondary" onClick={() => updateApplicationStatus(item.id, 'NOT_SELECTED')}>No seleccionar</button></div>
            </article>
          )) : <div className="empty-state compact"><Users /><h3>No hay postulantes</h3></div>}</div>}
          {path === '/applications' && auth?.role === 'STUDENT' && <div className="export-actions"><button className="button secondary" onClick={() => downloadExport('/me/applications/export/csv', 'mis-postulaciones.csv')}>Exportar CSV</button><button className="button primary" onClick={() => downloadExport('/me/applications/export/pdf', 'mis-postulaciones.pdf')}>Exportar PDF</button></div>}
          {path === '/invitations' && <>
            <div className="section-title"><h2>Invitaciones</h2></div>
            <div className="module-list">{invitationsQuery.data?.length ? invitationsQuery.data.map((item: any) => (
              <article key={item.id}><strong>Invitación #{item.id}</strong><p>{item.message}</p><span>{item.status}</span>{item.status === 'SENT' && <div className="row-actions"><button className="button primary" onClick={() => respondInvitation(item.id, 'ACCEPTED')}>Aceptar</button><button className="button secondary" onClick={() => respondInvitation(item.id, 'REJECTED')}>Rechazar</button></div>}</article>
            )) : <div className="empty-state compact"><BriefcaseBusiness /><h3>No tienes invitaciones</h3></div>}</div>
            <div className="section-title" style={{marginTop:'20px'}}><h2>Propuestas empresariales</h2></div>
            <div className="module-list">{proposalsQuery.data?.length ? proposalsQuery.data.map((item: any) => (
              <article key={item.id}><strong>{item.title}</strong><p>{item.message}</p><span>{item.status}</span>{item.status === 'SENT' && <div className="row-actions"><button className="button primary" onClick={() => respondProposal(item.id, 'ACCEPTED')}>Aceptar</button><button className="button secondary" onClick={() => respondProposal(item.id, 'REQUEST_INFO')}>Solicitar información</button><button className="button secondary" onClick={() => respondProposal(item.id, 'REJECTED')}>Rechazar</button></div>}</article>
            )) : <div className="empty-state compact"><BriefcaseBusiness /><h3>No tienes propuestas</h3></div>}</div>
          </>}
          {path === '/proposals' && <div className="module-list">{proposalsQuery.data?.length ? proposalsQuery.data.map((item: any) => (
            <article key={item.id}><strong>{item.title}</strong><p>{item.message}</p><span>{item.status}</span>{item.status === 'SENT' && <div className="row-actions"><button className="button primary" onClick={() => respondProposal(item.id, 'ACCEPTED')}>Aceptar</button><button className="button secondary" onClick={() => respondProposal(item.id, 'REQUEST_INFO')}>Solicitar información</button><button className="button secondary" onClick={() => respondProposal(item.id, 'REJECTED')}>Rechazar</button></div>}</article>
          )) : <div className="empty-state compact"><BriefcaseBusiness /><h3>No tienes propuestas</h3></div>}</div>}
          {path === '/messages' && <div className="module-list">{notificationsQuery.data?.length ? notificationsQuery.data.map((item: any) => (
            <article key={item.id}><strong>{item.title}</strong><p>{item.body}</p><span>{item.is_read ? 'Leída' : 'No leída'}</span></article>
          )) : <div className="empty-state compact"><MessageSquare /><h3>No tienes mensajes nuevos</h3></div>}</div>}
          {path === '/messages' && <div className="module-list">{conversationsQuery.data?.length ? conversationsQuery.data.map((conversation: any) => (
            <article key={conversation.id}><strong>Conversación #{conversation.id}</strong><p>{conversation.messages.at(-1)?.body || 'Sin mensajes'}</p><span>{conversation.unread} mensajes no leídos</span><button className="button secondary" onClick={() => markConversationRead(conversation.id)}>Marcar como leída</button>{conversation.participant_ids.map((participantId: number) => <form key={participantId} className="conversation-form" onSubmit={(event) => sendConversationMessage(conversation.opportunity_id, participantId, event)}><input name="body" placeholder="Escribe un mensaje" /><button className="button primary" type="submit">Enviar</button></form>)}</article>
          )) : null}</div>}
          {path === '/agenda' && <div className="module-list">{eventsQuery.data?.length ? eventsQuery.data.map((item: any) => (
            <article key={item.id}><strong>{item.title}</strong><p>{item.description || 'Sin descripción'}</p><span>{new Date(item.start_at).toLocaleString()}</span>{auth?.role === 'STUDENT' && <div className="row-actions"><button className="button primary" onClick={() => respondEvent(item.id, 'ACCEPTED')}>Confirmar</button><button className="button secondary" onClick={() => respondEvent(item.id, 'DECLINED')}>No asistir</button></div>}</article>
          )) : <div className="empty-state compact"><CalendarDays /><h3>No tienes eventos programados</h3></div>}</div>}
          {path === '/agenda' && auth?.role === 'COMPANY' && <form className="module-form" onSubmit={createEvent}><label>Título<input name="title" required /></label><label>Inicio<input name="start_at" type="datetime-local" required /></label><label>Fin<input name="end_at" type="datetime-local" /></label><label>Descripción<textarea name="description" /></label>{message && <div className="form-message">{message}</div>}<button className="button primary" type="submit">Crear evento</button></form>}
          {path === '/company' && <form className="module-form" onSubmit={saveCompany}>
            <label>Razón social<input name="legal_name" defaultValue={companyQuery.data?.legal_name || ''} /></label>
            <label>Nombre comercial<input name="commercial_name" defaultValue={companyQuery.data?.commercial_name || ''} /></label>
            <label>RUC<input name="ruc" defaultValue={companyQuery.data?.ruc || ''} /></label>
            <label>Sector económico<input name="sector" defaultValue={companyQuery.data?.sector || ''} /></label>
            <label>Descripción<textarea name="description" defaultValue={companyQuery.data?.description || ''} /></label>
            <label>Sitio web<input name="website" defaultValue={companyQuery.data?.website || ''} /></label>
            <div className="form-message">Estado de verificación: {companyQuery.data?.verification_status || 'PENDING'}</div>
            {message && <div className="form-message">{message}</div>}
            <button className="button primary" type="submit">Guardar empresa</button>
          </form>}
          {path === '/company' && <div className="export-actions"><button className="button secondary" onClick={() => downloadExport('/me/company/reports/export/csv', 'reporte-empresarial.csv')}>Exportar reporte CSV</button></div>}
          {path === '/talent' && (companyQuery.data?.verification_status !== 'VERIFIED'
            ? <div className="empty-state compact"><Users /><h3>Talent Discovery está restringido</h3><p>Tu empresa debe superar la verificación antes de consultar estudiantes.</p></div>
            : <div className="module-list">{talentQuery.data?.length ? talentQuery.data.map((item: any) => (
              <article key={item.id}><strong>{item.career || 'Estudiante sin carrera registrada'}</strong><p>{item.university || 'Universidad no registrada'} · {item.location || 'Ubicación no registrada'}</p><span>{item.profile_completion}% de perfil completado</span></article>
            )) : <div className="empty-state compact"><Users /><h3>No hay perfiles que coincidan</h3></div>}</div>)}
          {path === '/admin/companies' && <div className="module-list">{adminCompaniesQuery.data?.length ? adminCompaniesQuery.data.map((item: any) => (
            <article key={item.id}><strong>{item.commercial_name}</strong><p>{item.legal_name} · RUC {item.ruc} · {item.sector}</p><span>{item.verification_status}</span>{item.verification_status !== 'VERIFIED' && <div className="row-actions"><button className="button primary" onClick={() => verifyCompany(item.id, 'VERIFIED')}>Verificar</button><button className="button secondary" onClick={() => verifyCompany(item.id, 'REJECTED')}>Rechazar</button><button className="button secondary" onClick={() => verifyCompany(item.id, 'SUSPENDED')}>Suspender</button></div>}</article>
          )) : <div className="empty-state compact"><Building2 /><h3>No hay empresas registradas</h3></div>}</div>}
          {path === '/admin/reports' && <><div className="export-actions"><button className="button primary" onClick={() => downloadExport('/admin/reports/export/xlsx', 'reporte-administrativo.xlsx')}>Exportar Excel</button></div><div className="module-list">{adminReportsQuery.data?.length ? adminReportsQuery.data.map((item: any) => (
            <article key={item.id}><strong>{item.category} · {item.status}</strong><p>{item.description}</p><span>{item.target_type} #{item.target_id}</span></article>
          )) : <div className="empty-state compact"><BarChart3 /><h3>No hay reportes pendientes</h3></div>}</div></>}
          {(path === '/admin/users' || path === '/admin/students') && <>
            <p className="form-message">Puedes editar nombre, correo, rol y estado. Desactivar conserva los datos; no es un borrado permanente. Los cambios de rol o estado requieren un motivo.</p>
            <div className="user-filters">
              <label>Buscar por nombre o correo<input value={adminUserSearch} onChange={event => setAdminUserSearch(event.target.value)} /></label>
              <label>Rol<select value={adminUserRole} onChange={event => setAdminUserRole(event.target.value)}><option value="ALL">Todos</option><option value="STUDENT">Estudiante</option><option value="COMPANY">Empresa</option><option value="ADMIN">Administrador</option></select></label>
              <label>Estado<select value={adminUserStatus} onChange={event => setAdminUserStatus(event.target.value)}><option value="ALL">Todos</option><option value="ACTIVE">Activo</option><option value="SUSPENDED">Suspendido</option></select></label>
            </div>
            {message && <div className="form-message" role="status">{message}</div>}
            {adminUsersQuery.isLoading ? <div className="empty-state compact"><h3>Cargando usuarios...</h3></div>
              : adminUsersQuery.isError ? <div className="empty-state compact" role="alert"><h3>No se pudieron cargar los usuarios</h3><button className="button secondary" onClick={() => adminUsersQuery.refetch()}>Reintentar</button></div>
                : filteredAdminUsers.length ? <div className="module-list admin-user-list">{filteredAdminUsers.map((item: any) => (
                  <details className="admin-user" key={`${item.id}-${item.full_name}-${item.email}-${item.role}-${item.is_active}`}>
                    <summary>
                      <div className="admin-user-summary">
                        <strong>{item.full_name}</strong>
                        <span>{item.email}</span>
                      </div>
                      <div className="admin-user-meta">
                        <span>{item.role} · {item.is_active ? 'ACTIVO' : 'SUSPENDIDO'}</span>
                        <span className="admin-user-edit-label">Editar</span>
                      </div>
                    </summary>
                    <form className="module-form user-edit-form" onSubmit={event => updateAdminUser(item.id, event)}>
                      <label>Nombre completo<input name="full_name" defaultValue={item.full_name} required maxLength={255} /></label>
                      <label>Correo electrónico<input name="email" type="email" defaultValue={item.email} required maxLength={255} /></label>
                      <label>Rol<select name="role" defaultValue={item.role}><option value="STUDENT">Estudiante</option><option value="COMPANY">Empresa</option><option value="ADMIN">Administrador</option></select></label>
                      <label>Estado<select name="is_active" defaultValue={String(item.is_active)}><option value="true">Activo</option><option value="false">Suspendido</option></select></label>
                      <label>Motivo del cambio<textarea name="reason" required maxLength={500} /></label>
                      <button className="button primary" type="submit">Guardar cambios</button>
                    </form>
                  </details>
                ))}</div> : <div className="empty-state compact"><Users /><h3>No hay usuarios que coincidan</h3></div>}
          </>}
          {path === '/admin/moderation' && <div className="empty-state compact"><FileText /><h3>Moderación de contenido</h3><p>Las convocatorias reportadas se gestionan mediante reportes y acciones auditadas.</p></div>}
          {path === '/admin/audit' && <div className="module-list">{adminAuditQuery.data?.length ? adminAuditQuery.data.map((item: any) => (
            <article key={item.id}><strong>{item.action} · {item.resource}</strong><p>{item.details || 'Sin detalles adicionales'}</p><span>{item.resource_id || '—'} · {new Date(item.created_at).toLocaleString()}</span></article>
          )) : <div className="empty-state compact"><FileText /><h3>No hay acciones registradas</h3></div>}</div>}
          {path === '/admin/system' && <div className="module-list"><article><strong>API principal</strong><p>Servicio FastAPI disponible</p><span>Operativo</span></article><article><strong>Base de datos</strong><p>Motor SQLAlchemy activo</p><span>Operativo</span></article><article><strong>Mensajería WebSocket</strong><p>Conexiones autenticadas disponibles</p><span>Operativo</span></article></div>}
          {path === '/admin/configuration' && <form className="module-form" onSubmit={saveSystemSettings}><label>Nombre de la plataforma<input name="platform_name" defaultValue={adminSettingsQuery.data?.platform_name || 'TalentMatch'} /></label><label>Correo de soporte<input name="support_email" type="email" defaultValue={adminSettingsQuery.data?.support_email || ''} /></label><label><input name="maintenance_mode" type="checkbox" defaultChecked={adminSettingsQuery.data?.maintenance_mode === 'true'} /> Modo mantenimiento</label><label><input name="opportunity_notifications" type="checkbox" defaultChecked={adminSettingsQuery.data?.opportunity_notifications !== 'false'} /> Notificaciones de oportunidades</label>{message && <div className="form-message">{message}</div>}<button className="button primary" type="submit">Guardar configuración</button></form>}
    </div>
  )
}

function RoleRoute({ auth, allowed, children, onLogout }: { auth: Auth; allowed: Role[]; children: ReactNode; onLogout: () => void }) {
  if (!auth) return <Navigate to="/auth?mode=login" replace />
  if (!allowed.includes(auth.role)) return <Navigate to="/dashboard" replace />
  if (auth.role === 'STUDENT') return <StudentLayout auth={auth} onLogout={onLogout}>{children}</StudentLayout>
  if (auth.role === 'COMPANY') return <CompanyLayout auth={auth} onLogout={onLogout}>{children}</CompanyLayout>
  return <AdminLayout auth={auth} onLogout={onLogout}>{children}</AdminLayout>
}

function RoleOpportunities({ auth, onLogout }: { auth: Auth; onLogout: () => void }) {
  if (!auth) return <><Header auth={auth} onLogout={onLogout} /><Opportunities auth={auth} /></>
  if (auth.role === 'STUDENT') {
    return <StudentLayout auth={auth} onLogout={onLogout}><Opportunities auth={auth} /></StudentLayout>
  }
  if (auth.role === 'COMPANY') {
    return <CompanyLayout auth={auth} onLogout={onLogout}><Opportunities auth={auth} /></CompanyLayout>
  }
  return <Navigate to="/dashboard" replace />
}

export default function App() {
  const [auth, setAuth] = useState<Auth>(readAuth)
  useEffect(() => {
    const saved = localStorage.getItem('talentmatch_theme')
    const dark = saved ? saved === 'dark' : window.matchMedia('(prefers-color-scheme: dark)').matches
    document.documentElement.dataset.theme = dark ? 'dark' : 'light'
  }, [])
  function logout() { localStorage.removeItem('talentmatch_auth'); setAuth(null); window.location.href = '/' }
  return (
    <>
      <SystemToast />
      <Routes>
        <Route path="/auth" element={<AuthPage auth={auth} />} />
        <Route path="/dashboard" element={auth ? <Dashboard auth={auth} onLogout={logout} /> : <Navigate to="/auth?mode=login" replace />} />
        <Route path="/opportunities" element={<RoleOpportunities auth={auth} onLogout={logout} />} />
        {[
          ['/profile', ['STUDENT']], ['/documents', ['STUDENT','COMPANY','ADMIN']], ['/competencies', ['STUDENT']],
          ['/education', ['STUDENT']], ['/experience', ['STUDENT']], ['/projects', ['STUDENT']],
          ['/certifications', ['STUDENT']], ['/languages', ['STUDENT']], ['/applications', ['STUDENT', 'COMPANY']],
          ['/invitations', ['STUDENT']], ['/proposals', ['STUDENT']], ['/messages', ['STUDENT', 'COMPANY']],
          ['/agenda', ['STUDENT', 'COMPANY']], ['/company', ['COMPANY']], ['/talent', ['COMPANY']],
          ['/admin/companies', ['ADMIN']], ['/admin/users', ['ADMIN']], ['/admin/students', ['ADMIN']],
          ['/admin/moderation', ['ADMIN']], ['/admin/reports', ['ADMIN']],
          ['/admin/audit', ['ADMIN']], ['/admin/system', ['ADMIN']], ['/admin/configuration', ['ADMIN']],
        ].map(([path, roles]) => (
          <Route key={String(path)} path={String(path)} element={
            <RoleRoute auth={auth} allowed={roles as Role[]} onLogout={logout}><ModulePage auth={auth} /></RoleRoute>
          } />
        ))}
        <Route path="/" element={<><Header auth={auth} onLogout={logout} /><Landing /></>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  )
}
