import { Link } from 'react-router-dom'
import {
  LayoutDashboard, UserRound, Compass, FileText, MessageSquare, CalendarDays,
  Building2, Users, BriefcaseBusiness, ShieldCheck, Activity,
  Search, Bell, Moon, Sun, ArrowRight, CheckCircle2, Clock3, TrendingUp,
  AlertTriangle, Database, Server,
} from 'lucide-react'
import { useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import type { CSSProperties, ReactNode } from 'react'
import { useQuery } from '@tanstack/react-query'
import axios from 'axios'

type Role = 'STUDENT' | 'COMPANY' | 'ADMIN'
type Auth = { accessToken: string; role: Role; name: string }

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
      const auth = JSON.parse(raw) as Auth
      if (auth.accessToken) config.headers.Authorization = `Bearer ${auth.accessToken}`
    } catch {
      localStorage.removeItem('talentmatch_auth')
    }
  }
  return config
})

function RoleTheme() {
  const [dark, setDark] = useState(() => document.documentElement.dataset.theme === 'dark')
  function toggle() {
    const next = !dark
    setDark(next)
    document.documentElement.dataset.theme = next ? 'dark' : 'light'
    localStorage.setItem('talentmatch_theme', next ? 'dark' : 'light')
  }
  return <button className="icon-button" onClick={toggle} aria-label="Cambiar tema">{dark ? <Sun /> : <Moon />}</button>
}

function Shell({ auth, onLogout, nav, children, className }: {
  auth: Auth
  onLogout: () => void
  nav: Array<[string, string, any]>
  children: ReactNode
  className: string
}) {
  const [notificationsOpen, setNotificationsOpen] = useState(false)
  const notifications = useQuery({
    queryKey: ['role-notifications', auth.accessToken],
    queryFn: async () => (await api.get('/me/notifications')).data,
  })
  async function markRead(notificationId: number) {
    await api.patch(`/notifications/${notificationId}/read`)
    notifications.refetch()
  }
  return (
    <div className={`role-app ${className}`}>
      <aside className="role-sidebar">
        <Link className="brand role-brand" to="/"><span className="brand-mark">TM</span><span>TalentMatch</span></Link>
        <nav>
          {nav.map(([label, to, Icon]) => (
            <Link key={label} to={to}><Icon /><span>{label}</span></Link>
          ))}
        </nav>
        <button className="logout" onClick={onLogout}>Cerrar sesión</button>
      </aside>
      <main className="role-main">
        <header className="role-header">
          <div className="role-header-context"><span>{auth.role === 'STUDENT' ? 'Espacio profesional' : auth.role === 'COMPANY' ? 'Centro de talento' : 'Centro de supervisión'}</span></div>
          <div className="role-header-actions">
            <div className="notification-anchor">
              <button className="icon-button" aria-label="Notificaciones" onClick={() => setNotificationsOpen(open => !open)}>
                <Bell />
                {(notifications.data?.filter((item: any) => !item.is_read).length ?? 0) > 0 && <span className="notification-badge">{notifications.data.filter((item: any) => !item.is_read).length}</span>}
              </button>
              {notificationsOpen && <div className="notification-popover">
                <div className="notification-popover-head"><strong>Notificaciones</strong><button onClick={() => setNotificationsOpen(false)}>×</button></div>
                {notifications.data?.length ? notifications.data.slice(0, 6).map((item: any) => (
                  <button className={`notification-row ${item.is_read ? '' : 'unread'}`} key={item.id} onClick={() => markRead(item.id)}>
                    <span></span><div><strong>{item.title}</strong><small>{item.body}</small></div>
                  </button>
                )) : <div className="notification-empty">No tienes notificaciones.</div>}
              </div>}
            </div>
            <RoleTheme />
            <button className="avatar">{auth.name.slice(0, 1).toUpperCase()}</button>
          </div>
        </header>
        {children}
      </main>
    </div>
  )
}

export function StudentLayout({ auth, onLogout, children }: { auth: Auth; onLogout: () => void; children: ReactNode }) {
  const nav: Array<[string, string, any]> = [
    ['Inicio', '/dashboard', LayoutDashboard],
    ['Mi perfil', '/profile', UserRound],
    ['Competencias', '/competencies', TrendingUp],
    ['Oportunidades', '/opportunities', Compass],
    ['Mis postulaciones', '/applications', FileText],
    ['Invitaciones y propuestas', '/invitations', Building2],
    ['Mensajes', '/messages', MessageSquare],
    ['Agenda', '/agenda', CalendarDays],
  ]
  return <Shell auth={auth} onLogout={onLogout} nav={nav} className="student-app">{children}</Shell>
}

export function CompanyLayout({ auth, onLogout, children }: { auth: Auth; onLogout: () => void; children: ReactNode }) {
  const nav: Array<[string, string, any]> = [
    ['Inicio', '/dashboard', LayoutDashboard], ['Mi empresa', '/company', Building2], ['Documentos', '/documents', FileText],
    ['Talent Discovery', '/talent', Users], ['Convocatorias', '/opportunities', BriefcaseBusiness],
    ['Postulantes', '/applications', FileText], ['Mensajes', '/messages', MessageSquare],
    ['Agenda', '/agenda', CalendarDays],
  ]
  return <Shell auth={auth} onLogout={onLogout} nav={nav} className="company-app">{children}</Shell>
}

export function AdminLayout({ auth, onLogout, children }: { auth: Auth; onLogout: () => void; children: ReactNode }) {
  const nav: Array<[string, string, any]> = [
    ['Supervisión', '/dashboard', ShieldCheck], ['Empresas', '/admin/companies', Building2], ['Documentos', '/documents', FileText],
    ['Estudiantes', '/admin/students', Users], ['Verificaciones', '/admin/companies', CheckCircle2],
    ['Reportes', '/admin/reports', AlertTriangle], ['Configuración', '/admin/configuration', Activity], ['Moderación', '/admin/moderation', Activity],
    ['Auditoría', '/admin/audit', FileText], ['Estado del sistema', '/admin/system', Server],
  ]
  return <Shell auth={auth} onLogout={onLogout} nav={nav} className="admin-app">{children}</Shell>
}

export function StudentDashboard({ auth, onLogout }: { auth: Auth; onLogout: () => void }) {
  const headers = { Authorization: `Bearer ${auth.accessToken}` }
  const summary = useQuery({
    queryKey: ['student-dashboard'],
    queryFn: async () => {
      const [profile, applications, invitations, events, opportunities] = await Promise.all([
        api.get('/me/student-profile', { headers }), api.get('/me/applications', { headers }),
        api.get('/me/invitations', { headers }), api.get('/me/events', { headers }),
        api.get('/opportunities'),
      ])
      return { profile: profile.data, applications: applications.data, invitations: invitations.data, events: events.data, opportunities: opportunities.data }
    },
  })
  const data = summary.data
  const activeApplications = data?.applications.filter((x: any) => !['WITHDRAWN','NOT_SELECTED','SELECTED'].includes(x.status)).length ?? 0
  return (
    <StudentLayout auth={auth} onLogout={onLogout}>
      <div className="role-content student-content">
        <section className="student-hero">
          <div><span>BUENOS DÍAS</span><h1>Hola, {auth.name}</h1><p>Tu siguiente oportunidad puede estar a un paso.</p></div>
          <div className="opportunity-search"><Search /><input placeholder="Buscar prácticas, proyectos o competencias" /></div>
        </section>
        <section className="student-kpis">
          <article><div className="kpi-icon"><UserRound /></div><span>Perfil completado</span><strong>{data?.profile.profile_completion ?? 0}%</strong><Link to="/profile">Mejorar perfil <ArrowRight /></Link></article>
          <article><div className="kpi-icon"><FileText /></div><span>Postulaciones activas</span><strong>{activeApplications}</strong><Link to="/applications">Ver procesos <ArrowRight /></Link></article>
          <article><div className="kpi-icon"><Building2 /></div><span>Invitaciones</span><strong>{data?.invitations.length ?? 0}</strong><Link to="/invitations">Revisar <ArrowRight /></Link></article>
          <article><div className="kpi-icon"><CalendarDays /></div><span>Entrevistas</span><strong>{data?.events.length ?? 0}</strong><Link to="/agenda">Abrir agenda <ArrowRight /></Link></article>
        </section>
        <div className="student-grid">
          <section className="student-opportunities">
            <div className="role-section-title"><div><span>RECOMENDADAS PARA TI</span><h2>Oportunidades compatibles</h2></div><Link to="/opportunities">Ver todas</Link></div>
            {data?.opportunities.length ? data.opportunities.slice(0, 3).map((item: any) => (
              <article className="student-opportunity" key={item.id}>
                <div className="company-logo">{item.title.slice(0,2).toUpperCase()}</div>
                <div><h3>{item.title}</h3><p>{item.modality} · {item.location || 'Ubicación por definir'}</p><div className="skill-row"><span>{item.required_skills || 'Competencias profesionales'}</span></div></div>
                <div className="compatibility">{item.compatibility_score ?? '—'}<span>compatibilidad</span></div>
              </article>
            )) : <div className="role-empty">No hay oportunidades disponibles.</div>}
          </section>
          <aside className="student-side">
            <section className="profile-development"><div className="role-section-title"><h2>Tu desarrollo</h2></div><div className="progress-ring" style={{'--progress': `${data?.profile.profile_completion ?? 0}%`} as CSSProperties}><strong>{data?.profile.profile_completion ?? 0}%</strong></div><p>Completa tu perfil para mejorar las coincidencias.</p><Link className="button primary" to="/profile">Editar perfil</Link></section>
            <section className="next-events"><div className="role-section-title"><h2>Próximos eventos</h2></div>{data?.events.length ? data.events.slice(0, 3).map((item: any) => <article key={item.id}><Clock3 /><div><strong>{item.title}</strong><span>{new Date(item.start_at).toLocaleDateString()}</span></div></article>) : <p className="muted">Sin eventos programados.</p>}</section>
          </aside>
        </div>
      </div>
    </StudentLayout>
  )
}

export function CompanyDashboard({ auth, onLogout }: { auth: Auth; onLogout: () => void }) {
  const headers = { Authorization: `Bearer ${auth.accessToken}` }
  const [actionMessage, setActionMessage] = useState('')
  const company = useQuery({
    queryKey: ['company-dashboard'],
    queryFn: async () => {
      const [profile, talentResult, applications, reports] = await Promise.all([
        api.get('/me/company', { headers }),
        api.get('/talent-discovery', { headers }).catch(() => ({ data: [] })),
        api.get('/me/company/applications', { headers }).catch(() => ({ data: [] })),
        api.get('/me/company/reports', { headers }).catch(() => ({
          data: { active_opportunities: 0, applications: 0, selected: 0, compatibility_average: 0 },
        })),
      ])
      const opportunities = await api.get('/opportunities').catch(() => ({ data: [] }))
      return { profile: profile.data, talent: talentResult.data, opportunities: opportunities.data,
               applications: applications.data, reports: reports.data }
    },
  })
  const data = company.data
  const stages = [
    ['Nuevos', data?.applications.filter((x: any) => x.status === 'SENT').length ?? 0],
    ['En revisión', data?.applications.filter((x: any) => x.status === 'IN_REVIEW').length ?? 0],
    ['Preseleccionados', data?.applications.filter((x: any) => x.status === 'PRESELECTED').length ?? 0],
    ['Entrevistas', data?.applications.filter((x: any) => x.status === 'INTERVIEW').length ?? 0],
    ['Seleccionados', data?.applications.filter((x: any) => x.status === 'SELECTED').length ?? 0],
    ['No seleccionados', data?.applications.filter((x: any) => x.status === 'NOT_SELECTED').length ?? 0],
  ]
  async function sendInvitation(studentId: number) {
    try {
      await api.post('/invitations', {
        student_id: studentId,
        opportunity_id: null,
        message: 'Te invitamos a conocer oportunidades profesionales con nuestra empresa.',
      }, { headers })
      setActionMessage('Invitación enviada')
    } catch (error: any) {
      setActionMessage(error?.response?.data?.detail || 'No fue posible enviar la invitación')
    }
  }
  return (
    <CompanyLayout auth={auth} onLogout={onLogout}>
      <div className="role-content company-content">
        <section className="company-hero">
          <div className="company-identity"><div className="company-logo large">{data?.profile.commercial_name?.slice(0,2).toUpperCase() || 'EM'}</div><div><span>EMPRESA</span><h1>{data?.profile.commercial_name || auth.name}</h1><p>{data?.profile.sector || 'Sector por definir'} · <b className={data?.profile.verification_status === 'VERIFIED' ? 'verified' : ''}>{data?.profile.verification_status || 'PENDING'}</b></p></div></div>
          {data?.profile.verification_status === 'VERIFIED'
            ? <Link className="button primary" to="/opportunities"><BriefcaseBusiness />Crear convocatoria</Link>
            : <button className="button secondary" disabled title="Disponible después de la verificación"><BriefcaseBusiness />Verificación pendiente</button>}
        </section>
        {data?.profile.verification_status !== 'VERIFIED' && (
          <section className="company-verification-banner">
            <ShieldCheck />
            <div><strong>Tu empresa aún está pendiente de verificación</strong><p>Una vez aprobada podrás publicar convocatorias, contactar estudiantes y usar Talent Discovery.</p></div>
          </section>
        )}
        <section className="company-kpis">
          <article><span>Convocatorias activas</span><strong>{data?.reports.active_opportunities ?? 0}</strong><small>Gestionadas por tu empresa</small></article>
          <article><span>Postulantes</span><strong>{data?.reports.applications ?? 0}</strong><small>Postulaciones registradas</small></article>
          <article><span>Candidatos compatibles</span><strong>{data?.talent.length ?? 0}</strong><small>Perfiles encontrados</small></article>
          <article><span>Entrevistas pendientes</span><strong>{data?.applications.filter((x:any) => x.status === 'INTERVIEW').length ?? 0}</strong><small>Programadas</small></article>
        </section>
        <section className="talent-discovery">
          <div className="role-section-title"><div><span>TALENT DISCOVERY</span><h2>Estudiantes recomendados</h2></div><Link to="/talent">Ver todos</Link></div>
          <div className="talent-grid">
            {data?.profile.verification_status !== 'VERIFIED'
              ? <div className="role-empty">Talent Discovery estará disponible después de verificar tu empresa.</div>
              : data?.talent.length ? data.talent.slice(0, 3).map((student: any) => (
              <article key={student.id}><div className="candidate-avatar">{String(student.career || 'E').charAt(0)}</div><span className="candidate-match">{student.profile_completion}% perfil</span><h3>{student.career || 'Estudiante'}</h3><p>{student.university || 'Universidad por definir'}</p><small>{student.location || 'Ubicación no registrada'} · Semestre {student.semester || '—'}</small><div className="candidate-actions"><Link to="/talent">Ver perfil</Link><button onClick={() => sendInvitation(student.id)}>Invitar</button></div></article>
            )) : <div className="role-empty">No hay perfiles disponibles todavía.</div>}
          </div>
          {actionMessage && <p className="form-message">{actionMessage}</p>}
        </section>
        <div className="company-bottom">
          <section className="candidate-kanban company-chart">
            <div className="role-section-title"><div><span>ANÁLISIS EMPRESARIAL</span><h2>Postulaciones y compatibilidad</h2></div></div>
            <div style={{width:'100%', height:220}}>
              <ResponsiveContainer>
                <BarChart data={[
                  {name:'Postulaciones', value:data?.reports.applications ?? 0},
                  {name:'Compatibilidad', value:data?.reports.compatibility_average ?? 0},
                  {name:'Seleccionados', value:data?.reports.selected ?? 0},
                ]}>
                  <XAxis dataKey="name" tick={{fontSize:10}} /><YAxis /><Tooltip />
                  <Bar dataKey="value" fill="#12648a" radius={[6,6,0,0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>
          <section className="candidate-kanban">
            <div className="role-section-title"><div><span>GESTIÓN DE CANDIDATOS</span><h2>Proceso de selección</h2></div></div>
            <div className="kanban">
              {stages.map(([name, count]) => <article key={String(name)}><header><span>{name}</span><b>{count}</b></header><div className="kanban-empty">Sin candidatos</div></article>)}
            </div>
          </section>
        </div>
      </div>
    </CompanyLayout>
  )
}

export function AdminDashboard({ auth, onLogout }: { auth: Auth; onLogout: () => void }) {
  const headers = { Authorization: `Bearer ${auth.accessToken}` }
  const summary = useQuery({
    queryKey: ['admin-dashboard'],
    queryFn: async () => (await api.get('/admin/summary', { headers })).data,
  })
  const companies = useQuery({
    queryKey: ['admin-dashboard-companies'],
    queryFn: async () => (await api.get('/admin/companies', { headers })).data,
  })
  const reports = useQuery({
    queryKey: ['admin-dashboard-reports'],
    queryFn: async () => (await api.get('/admin/reports', { headers })).data,
  })
  const data = summary.data
  return (
    <AdminLayout auth={auth} onLogout={onLogout}>
      <div className="role-content admin-content">
        <section className="admin-hero"><div><span>CONTROL INSTITUCIONAL</span><h1>Panel de supervisión</h1><p>Estado general de la plataforma y operaciones administrativas.</p></div><div className="system-state"><span></span>Servicios operativos</div></section>
        <section className="admin-kpis">
          <article><div><Users /></div><span>Estudiantes</span><strong>{data?.students ?? 0}</strong></article>
          <article><div><Building2 /></div><span>Empresas</span><strong>{data?.companies ?? 0}</strong></article>
          <article><div><CheckCircle2 /></div><span>Verificaciones pendientes</span><strong>{data?.pending_verifications ?? 0}</strong></article>
          <article><div><AlertTriangle /></div><span>Reportes pendientes</span><strong>{data?.pending_reports ?? 0}</strong></article>
          <article><div><BriefcaseBusiness /></div><span>Convocatorias</span><strong>{data?.opportunities ?? 0}</strong></article>
        </section>
        <div className="admin-grid">
          <section className="admin-verifications">
            <div className="role-section-title"><div><span>VERIFICACIONES</span><h2>Empresas por revisar</h2></div><Link to="/admin/companies">Ver todas</Link></div>
            {companies.data?.length ? companies.data.filter((x: any) => x.verification_status !== 'VERIFIED').slice(0, 4).map((company: any) => (
              <article key={company.id}><div className="company-logo">{company.commercial_name?.slice(0,2).toUpperCase() || 'EM'}</div><div><strong>{company.commercial_name}</strong><p>{company.sector} · RUC {company.ruc}</p></div><span className="verification-state">{company.verification_status}</span></article>
            )) : <div className="role-empty">No hay verificaciones pendientes.</div>}
          </section>
          <section className="admin-audit">
            <div className="role-section-title"><div><span>AUDITORÍA</span><h2>Actividad administrativa</h2></div></div>
            {reports.data?.length ? reports.data.slice(0, 4).map((report: any) => (
              <article key={report.id}><ShieldCheck /><div><strong>{report.category}</strong><p>{report.status}</p></div></article>
            )) : <div className="role-empty">Sin actividad reciente.</div>}
          </section>
          <section className="admin-system">
            <div className="role-section-title"><div><span>INFRAESTRUCTURA</span><h2>Estado técnico</h2></div></div>
            <article><Server /><div><strong>API principal</strong><span>Respuesta disponible</span></div><b>Operativo</b></article>
            <article><Database /><div><strong>Base de datos</strong><span>Conectada a la aplicación</span></div><b>Operativo</b></article>
            <article><Activity /><div><strong>Eventos de seguridad</strong><span>Sin incidentes críticos reportados</span></div><b>Normal</b></article>
          </section>
        </div>
      </div>
    </AdminLayout>
  )
}
