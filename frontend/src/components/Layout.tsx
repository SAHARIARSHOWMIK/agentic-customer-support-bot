import {
  Activity,
  Bot,
  CheckCircle2,
  CircleHelp,
  Gauge,
  Headphones,
  LibraryBig,
  Menu,
  MessagesSquare,
  Network,
  Settings2,
  ShieldCheck,
  Sparkles,
  TicketCheck,
  Wrench,
  X,
} from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { NavLink } from 'react-router-dom'
import type { Health } from '../types'

const nav = [
  { to: '/', label: 'Operations Overview', icon: Gauge },
  { to: '/support', label: 'Live Support', icon: MessagesSquare },
  { to: '/conversations', label: 'Conversations', icon: Headphones },
  { to: '/tickets', label: 'Human Tickets', icon: TicketCheck },
  { to: '/knowledge', label: 'Knowledge Base', icon: LibraryBig },
  { to: '/tools', label: 'Agent Tooling', icon: Wrench },
  { to: '/audit', label: 'Audit & Analytics', icon: Activity },
  { to: '/integrations', label: 'Safety & Integrations', icon: Settings2 },
]

export function Layout({ children, health }: { children: ReactNode; health: Health | null }) {
  const [mobileOpen, setMobileOpen] = useState(false)
  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileOpen ? 'sidebar-open' : ''}`}>
        <div className="brand-row">
          <div className="brand-mark support-brand"><Bot size={24} /></div>
          <div>
            <div className="brand-title">ResolveFlow AI</div>
            <div className="brand-subtitle">Support Operations Console</div>
          </div>
          <button className="icon-button mobile-only" onClick={() => setMobileOpen(false)} aria-label="Close navigation"><X size={18} /></button>
        </div>

        <div className="workspace-card">
          <div className="workspace-icon"><Sparkles size={17} /></div>
          <div><span>Workspace</span><strong>Customer Experience Lab</strong></div>
          <CheckCircle2 size={16} className="workspace-check" />
        </div>

        <nav className="nav-list">
          <span className="nav-section-label">Support workspace</span>
          {nav.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => `nav-item ${isActive ? 'nav-item-active' : ''}`} onClick={() => setMobileOpen(false)}>
              <Icon size={18} /><span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="safety-card">
            <ShieldCheck size={20} />
            <div><strong>Escalation safety net active</strong><span>Risky, disputed, or uncertain cases move to a human.</span></div>
          </div>
          <div className="profile-row">
            <div className="avatar">SS</div>
            <div><strong>Shahariar Showmik</strong><span>AI Automation Engineer</span></div>
          </div>
        </div>
      </aside>

      {mobileOpen && <button className="sidebar-backdrop" onClick={() => setMobileOpen(false)} aria-label="Close navigation" />}

      <main className="main-area">
        <header className="topbar">
          <button className="icon-button mobile-menu" onClick={() => setMobileOpen(true)} aria-label="Open navigation"><Menu size={20} /></button>
          <div className="breadcrumb-copy"><span>Agentic customer operations</span><strong>RAG · tool calling · human escalation</strong></div>
          <div className="topbar-actions">
            <div className={`system-pill ${health?.status === 'ok' ? 'system-pill-ok' : ''}`}>
              <span className="status-dot" />{health ? `${health.status.toUpperCase()} · ${health.demo_mode ? 'DEMO' : 'LIVE'}` : 'CONNECTING'}
            </div>
          </div>
        </header>
        <div className="content-area">{children}</div>
      </main>
    </div>
  )
}
