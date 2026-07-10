import { Activity, ArrowRight, Bot, CheckCircle2, CircleAlert, Headphones, Loader2, MessageSquareText, Network, RefreshCw, ShieldAlert, Sparkles, TicketCheck, Wrench } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { Badge } from '../components/Badge'
import type { DashboardOverview } from '../types'

const tones = ['#7c5cff', '#16c7a2', '#47a5ff', '#ffb547', '#ff6b7a', '#9b83ff']
const humanize = (value?: string | null) => value ? value.replaceAll('_', ' ') : 'Not available'
const time = (value: string) => new Date(value).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })

export default function DashboardPage() {
  const [data, setData] = useState<DashboardOverview | null>(null)
  const [loading, setLoading] = useState(true)
  const [booting, setBooting] = useState(false)
  const [error, setError] = useState('')

  const load = () => {
    setLoading(true)
    api.overview().then(setData).catch((e) => setError(e.message)).finally(() => setLoading(false))
  }
  useEffect(load, [])
  const seed = async () => {
    setBooting(true); setError('')
    try { const result = await api.bootstrapDemo(); setData(result.overview) }
    catch (e) { setError(e instanceof Error ? e.message : 'Could not load demo data') }
    finally { setBooting(false) }
  }

  const intentData = useMemo(() => Object.entries(data?.intent_distribution || {}).map(([name, value]) => ({ name: humanize(name), value })), [data])
  const riskData = useMemo(() => Object.entries(data?.risk_distribution || {}).map(([name, value]) => ({ name: humanize(name), value })), [data])

  if (loading) return <div className="page-loader"><Loader2 className="spin" /> Loading support operations…</div>

  return <div className="page-stack">
    <section className="hero-panel support-hero">
      <div className="hero-copy">
        <Badge tone="purple"><Sparkles size={13} /> Agentic support orchestration</Badge>
        <h1>Resolve routine requests. Escalate what truly needs a human.</h1>
        <p>One console for intent classification, grounded policy retrieval, business-tool execution, deterministic safety checks, ticketing, and an auditable customer-support trail.</p>
        <div className="hero-actions">
          <button className="button button-primary" onClick={seed} disabled={booting}>{booting ? <Loader2 className="spin" size={16}/> : <RefreshCw size={16}/>} Load complete demo workflow</button>
          <Link className="button button-secondary" to="/support"><MessageSquareText size={16}/> Open live support</Link>
        </div>
        {error && <div className="inline-error">{error}</div>}
      </div>
      <div className="hero-visual support-orbit-wrap">
        <div className="ai-orbit support-orbit">
          <div className="orbit-ring"/><div className="orbit-ring orbit-ring-two"/>
          <div className="ai-core"><Bot size={34}/></div>
          <div className="orbit-node node-mail"><MessageSquareText size={19}/></div>
          <div className="orbit-node node-approve"><ShieldAlert size={19}/></div>
          <div className="orbit-node node-task"><Wrench size={19}/></div>
        </div>
        <div className="hero-stat-card hero-stat-one"><span>Tool success</span><strong>{data?.tool_success_rate ?? 0}%</strong></div>
        <div className="hero-stat-card hero-stat-two"><span>AI resolved</span><strong>{data?.resolution_rate ?? 0}%</strong></div>
      </div>
    </section>

    <section className="metric-grid">
      <div className="metric-card"><div className="metric-icon metric-violet"><Headphones/></div><div><span>Total conversations</span><strong>{data?.metrics.total_conversations ?? 0}</strong><small>Across all channels</small></div></div>
      <div className="metric-card"><div className="metric-icon metric-green"><CheckCircle2/></div><div><span>Resolved by AI</span><strong>{data?.metrics.resolved_by_ai ?? 0}</strong><small>{data?.resolution_rate ?? 0}% automation rate</small></div></div>
      <div className="metric-card"><div className="metric-icon metric-amber"><ShieldAlert/></div><div><span>Escalated cases</span><strong>{data?.metrics.escalated_cases ?? 0}</strong><small>{data?.urgent_tickets ?? 0} urgent tickets</small></div></div>
      <div className="metric-card"><div className="metric-icon metric-blue"><TicketCheck/></div><div><span>Open tickets</span><strong>{data?.open_tickets ?? 0}</strong><small>{data?.metrics.tickets_created ?? 0} total created</small></div></div>
      <div className="metric-card"><div className="metric-icon metric-purple"><Wrench/></div><div><span>Agent tool calls</span><strong>{data?.metrics.tool_calls ?? 0}</strong><small>{data?.tool_success_rate ?? 0}% successful</small></div></div>
      <div className="metric-card"><div className="metric-icon metric-red"><Activity/></div><div><span>Average confidence</span><strong>{Math.round((data?.metrics.average_confidence ?? 0) * 100)}%</strong><small>Top issue: {humanize(data?.metrics.top_issue_type)}</small></div></div>
    </section>

    <section className="dashboard-grid">
      <div className="panel chart-panel">
        <div className="panel-heading"><div><span className="eyebrow">Conversation intelligence</span><h3>Intent distribution</h3></div><Badge tone="info">Live data</Badge></div>
        {intentData.length ? <div className="pie-layout"><div className="pie-chart-wrap"><ResponsiveContainer width="100%" height={260}><PieChart><Pie data={intentData} dataKey="value" nameKey="name" innerRadius={64} outerRadius={96} paddingAngle={3}>{intentData.map((_, i) => <Cell key={i} fill={tones[i % tones.length]}/>)}</Pie><Tooltip contentStyle={{background:'#0c1727',border:'1px solid #213149',borderRadius:12}}/></PieChart></ResponsiveContainer><div className="pie-center"><strong>{data?.metrics.total_conversations ?? 0}</strong><span>conversations</span></div></div><div className="chart-legend">{intentData.map((item, i)=><div key={item.name}><span className="legend-dot" style={{background:tones[i % tones.length]}}/><label>{item.name}</label><strong>{item.value}</strong></div>)}</div></div> : <div className="empty-state chart-empty"><CircleAlert/><strong>No conversations yet</strong><span>Load the showcase workflow to populate analytics.</span></div>}
      </div>
      <div className="panel chart-panel">
        <div className="panel-heading"><div><span className="eyebrow">Safety profile</span><h3>Risk mix</h3></div><Badge tone="success">Guardrails active</Badge></div>
        {riskData.length ? <div className="risk-bars">{riskData.map((item, i) => { const max = Math.max(...riskData.map(x=>x.value),1); return <div className="risk-bar-row" key={item.name}><div><label>{item.name}</label><strong>{item.value}</strong></div><div className="bar-track"><span style={{width:`${item.value/max*100}%`,background:tones[(i+1)%tones.length]}}/></div></div>})}</div> : <div className="empty-state chart-empty"><ShieldAlert/><strong>No risk data yet</strong></div>}
        <div className="workflow-mini"><div><Bot/><span>Classify</span></div><ArrowRight/><div><Network/><span>Retrieve</span></div><ArrowRight/><div><Wrench/><span>Act</span></div><ArrowRight/><div><ShieldAlert/><span>Escalate</span></div></div>
      </div>
      <div className="panel activity-panel">
        <div className="panel-heading"><div><span className="eyebrow">System trace</span><h3>Recent workflow activity</h3></div><Link to="/audit" className="text-link">View audit <ArrowRight size={13}/></Link></div>
        <div className="activity-list">{(data?.recent_activity || []).slice(0,8).map(item=><div className="activity-row" key={item.id}><div className="activity-icon"><Activity size={15}/></div><div><strong>{humanize(item.event_type)}</strong><p>{item.message}</p></div><span>{time(item.created_at)}</span></div>)}</div>
      </div>
    </section>
  </div>
}
