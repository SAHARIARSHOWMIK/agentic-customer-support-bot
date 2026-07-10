import { Bot, ChevronRight, CircleUserRound, Loader2, MessageSquareText, RotateCcw, Send, ShieldAlert, Sparkles } from 'lucide-react'
import { useEffect, useState, type CSSProperties } from 'react'
import { api } from '../api'
import { Badge } from '../components/Badge'
import type { ChatResult, Customer } from '../types'

const starters = [
  'Where is order ORD-1002?',
  'I was charged twice for order ORD-1006.',
  'Can I return an item after 20 days?',
  'My account may have a suspicious login.',
]

export default function SupportPage() {
  const [customers,setCustomers]=useState<Customer[]>([])
  const [customer,setCustomer]=useState('CUST-1001')
  const [message,setMessage]=useState(starters[0])
  const [conversationId,setConversationId]=useState<number|null>(null)
  const [history,setHistory]=useState<Array<{sender:'customer'|'ai';text:string}>>([])
  const [last,setLast]=useState<ChatResult|null>(null)
  const [loading,setLoading]=useState(false)
  const [error,setError]=useState('')
  useEffect(()=>{api.customers().then(setCustomers).catch(()=>{})},[])

  const send=async()=>{
    if(!message.trim()) return
    const text=message.trim(); setLoading(true); setError(''); setHistory(h=>[...h,{sender:'customer',text}]); setMessage('')
    try{
      const result=await api.sendMessage({text,customer_code:conversationId?null:customer,conversation_id:conversationId})
      setConversationId(result.conversation.id); setLast(result); setHistory(h=>[...h,{sender:'ai',text:result.response_text}])
    }catch(e){setError(e instanceof Error?e.message:'Message failed')}
    finally{setLoading(false)}
  }
  const reset=()=>{setConversationId(null);setHistory([]);setLast(null);setMessage(starters[0])}
  return <div className="page-stack">
    <div className="page-header"><div><span className="eyebrow">Agentic support workspace</span><h1>Live customer support</h1><p>Watch the full pipeline classify intent, retrieve policy, call business tools, and decide whether a human must take over.</p></div><div className="page-actions"><button className="button button-secondary" onClick={reset}><RotateCcw size={15}/> New conversation</button></div></div>
    <div className="support-workspace">
      <section className="panel chat-console">
        <div className="chat-console-head"><div><span className="eyebrow">Conversation channel</span><h3>{conversationId ? `Conversation #${conversationId}` : 'New web chat'}</h3></div><select value={customer} onChange={e=>setCustomer(e.target.value)} disabled={!!conversationId}>{customers.map(c=><option key={c.customer_code} value={c.customer_code}>{c.customer_code} · {c.name}</option>)}</select></div>
        <div className="chat-stream">
          {!history.length && <div className="chat-welcome"><div className="ai-core small-core"><Bot size={30}/></div><h3>ResolveFlow agent is ready</h3><p>Select a controlled support scenario or type your own message.</p><div className="starter-grid">{starters.map(s=><button onClick={()=>setMessage(s)} key={s}>{s}<ChevronRight size={14}/></button>)}</div></div>}
          {history.map((item,i)=><div key={i} className={`chat-bubble-row ${item.sender==='customer'?'customer-row':'ai-row'}`}><div className="chat-avatar">{item.sender==='customer'?<CircleUserRound/>:<Bot/>}</div><div className={`chat-bubble ${item.sender==='customer'?'customer-bubble':'ai-bubble'}`}>{item.text}</div></div>)}
          {loading && <div className="chat-bubble-row ai-row"><div className="chat-avatar"><Bot/></div><div className="chat-bubble ai-bubble"><Loader2 className="spin" size={16}/> Running agent tool loop…</div></div>}
        </div>
        <div className="composer"><textarea value={message} onChange={e=>setMessage(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();void send()}}} placeholder="Ask about an order, payment, refund, account, or policy…"/><button className="send-button" onClick={send} disabled={loading||!message.trim()}><Send size={18}/></button></div>
        {error&&<div className="inline-error">{error}</div>}
      </section>
      <aside className="panel agent-inspector">
        <div className="panel-heading"><div><span className="eyebrow">Agent decision</span><h3>Current response trace</h3></div><Sparkles className="muted-icon"/></div>
        {last ? <div className="inspector-stack">
          <div className="decision-card"><span>Intent</span><strong>{last.ai_message.intent?.replaceAll('_',' ')}</strong><Badge tone={last.ai_message.risk_level==='high'?'danger':last.ai_message.risk_level==='medium'?'warning':'success'}>{last.ai_message.risk_level || 'low'} risk</Badge></div>
          <div className="confidence-panel"><div className="confidence-ring" style={{'--score':`${(last.ai_message.intent_confidence||0)*360}deg`} as CSSProperties}><span>{Math.round((last.ai_message.intent_confidence||0)*100)}%</span></div><div><span>Intent confidence</span><strong>{last.conversation.escalated?'Human escalation required':'Automation can continue'}</strong></div></div>
          <div className="trace-card"><span>Action taken</span><p>{last.action_taken}</p></div>
          <div className="trace-card"><span>Next step</span><p>{last.next_step}</p></div>
          {last.policy_basis&&<div className="trace-card policy-card"><span>Policy basis</span><p>{last.policy_basis}</p></div>}
          {last.escalation_notice&&<div className="escalation-card"><ShieldAlert/><div><strong>Escalation notice</strong><p>{last.escalation_notice}</p></div></div>}
        </div> : <div className="empty-state large-empty"><MessageSquareText/><strong>No response yet</strong><span>Send a message to inspect the agent's intent, confidence, action, policy basis, and escalation decision.</span></div>}
      </aside>
    </div>
  </div>
}
