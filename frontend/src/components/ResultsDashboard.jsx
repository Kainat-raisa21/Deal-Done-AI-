import React, { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

// ── Copy button ────────────────────────────────────────────────────────────
function CopyButton({ text }) {
  const [copied, setCopied] = useState(false)
  const handleCopy = async () => {
    await navigator.clipboard.writeText(text)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }
  return (
    <button onClick={handleCopy} className="copy-btn">
      {copied ? (
        <><CheckIcon className="w-3.5 h-3.5 text-emerald-400" /> Copied!</>
      ) : (
        <><CopyIcon className="w-3.5 h-3.5" /> Copy</>
      )}
    </button>
  )
}

// ── Tab definitions ────────────────────────────────────────────────────────
const TABS = [
  { id: 'report',    label: 'Report',      icon: '📄' },
  { id: 'email',     label: 'Cold Email',  icon: '✉️' },
  { id: 'linkedin',  label: 'LinkedIn',    icon: '💼' },
  { id: 'call',      label: 'Call Script', icon: '📞' },
  { id: 'followups', label: 'Follow-ups',  icon: '🔁' },
  { id: 'sources',   label: 'Sources',     icon: '🔗' },
]

// ── Formatted text block ───────────────────────────────────────────────────
function TextBlock({ content, placeholder = 'No content generated.' }) {
  return (
    <div className="relative">
      <div className="absolute top-3 right-3 z-10">
        {content && <CopyButton text={content} />}
      </div>
      <pre className="whitespace-pre-wrap text-sm text-gray-300 leading-relaxed
                      bg-surface-800 rounded-xl p-5 pr-24 min-h-[120px] font-sans">
        {content || <span className="text-gray-600 italic">{placeholder}</span>}
      </pre>
    </div>
  )
}

// ── Source card ────────────────────────────────────────────────────────────
const AGENT_LABELS = {
  brand_intelligence:   { label: 'Website',    color: 'text-sky-400',    bg: 'bg-sky-500/10 border-sky-500/20' },
  web_research:         { label: 'Web Search', color: 'text-violet-400', bg: 'bg-violet-500/10 border-violet-500/20' },
  linkedin_intelligence:{ label: 'LinkedIn',   color: 'text-blue-400',   bg: 'bg-blue-500/10 border-blue-500/20' },
  crm_retrieval:        { label: 'CRM',        color: 'text-amber-400',  bg: 'bg-amber-500/10 border-amber-500/20' },
  competitor_analysis:  { label: 'Competitor', color: 'text-rose-400',   bg: 'bg-rose-500/10 border-rose-500/20' },
}

function SourceCard({ source, index }) {
  const meta = AGENT_LABELS[source.agent] || { label: source.agent, color: 'text-gray-400', bg: 'bg-surface-600 border-surface-500' }
  return (
    <div className={`rounded-lg border p-3.5 ${meta.bg} animate-fade-in`}>
      <div className="flex items-start justify-between gap-3 mb-1.5">
        <span className={`text-xs font-semibold uppercase tracking-wide ${meta.color}`}>
          {meta.label}
        </span>
        <span className="text-xs text-gray-600">
          {Math.round((source.confidence || 0) * 100)}% confidence
        </span>
      </div>
      <p className="text-sm font-medium text-gray-200 mb-1 line-clamp-2">
        {source.title || '(No title)'}
      </p>
      {source.url && (
        <a
          href={source.url}
          target="_blank"
          rel="noopener noreferrer"
          className="text-xs text-brand-400 hover:text-brand-300 underline break-all line-clamp-1"
        >
          {source.url}
        </a>
      )}
      {source.snippet && (
        <p className="mt-1.5 text-xs text-gray-500 line-clamp-2 leading-relaxed">
          {source.snippet}
        </p>
      )}
    </div>
  )
}

// ── Main Dashboard ─────────────────────────────────────────────────────────
export default function ResultsDashboard({ result }) {
  const [activeTab, setActiveTab] = useState('report')

  const followUps = result.follow_up_sequence || []
  const sources   = result.collected_sources  || []

  // Source counts for badge
  const sourceCounts = sources.reduce((acc, s) => {
    acc[s.agent] = (acc[s.agent] || 0) + 1
    return acc
  }, {})

  return (
    <div className="glass-card overflow-hidden animate-slide-up">
      {/* Company header */}
      <div className="px-5 py-4 border-b border-surface-500 bg-gradient-to-r from-surface-700 to-surface-800">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div>
            <h2 className="text-lg font-bold gradient-text">
              {result.target_company || 'Analysis Complete'}
            </h2>
            <p className="text-xs text-gray-500 mt-0.5">
              {result.steps_completed?.length || 0} agents completed
              {result.errors?.length > 0 && (
                <span className="ml-2 text-amber-400">
                  · {result.errors.length} warning{result.errors.length !== 1 ? 's' : ''}
                </span>
              )}
            </p>
          </div>
          <div className="flex gap-2 flex-wrap">
            {result.pain_points?.slice(0, 2).map((p, i) => (
              <span key={i} className="text-xs px-2.5 py-1 rounded-full bg-surface-600 border border-surface-500 text-gray-400">
                {typeof p === 'string' ? p.slice(0, 40) : ''}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Tab bar */}
      <div className="flex items-center gap-1 px-4 py-2 border-b border-surface-500 overflow-x-auto">
        {TABS.map(tab => {
          const badge = tab.id === 'sources' ? sources.length : null
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`tab-btn flex items-center gap-1.5 whitespace-nowrap ${activeTab === tab.id ? 'active' : ''}`}
            >
              <span>{tab.icon}</span>
              {tab.label}
              {badge > 0 && (
                <span className="text-xs px-1.5 py-0.5 rounded-full bg-brand-600/40 text-brand-300">
                  {badge}
                </span>
              )}
            </button>
          )
        })}
      </div>

      {/* Tab content */}
      <div className="p-5 overflow-y-auto max-h-[60vh]">

        {activeTab === 'report' && (
          <div>
            <div className="flex justify-end mb-3">
              <CopyButton text={result.final_report || ''} />
            </div>
            <div className="markdown-body">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {result.final_report || '*No report generated.*'}
              </ReactMarkdown>
            </div>
          </div>
        )}

        {activeTab === 'email' && (
          <div className="space-y-4">
            <div>
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-sm font-semibold text-gray-300">Cold Email</h3>
              </div>
              <TextBlock content={result.cold_email} placeholder="No email generated." />
            </div>
            {(result.pain_points?.length > 0 || result.opportunities?.length > 0) && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2">
                {result.pain_points?.length > 0 && (
                  <div className="bg-surface-800 rounded-xl p-4 border border-surface-500">
                    <h4 className="text-xs font-semibold text-red-400 uppercase tracking-wide mb-2">Pain Points</h4>
                    <ul className="space-y-1">
                      {result.pain_points.slice(0, 4).map((p, i) => (
                        <li key={i} className="text-xs text-gray-400 flex items-start gap-1.5">
                          <span className="text-red-500 mt-0.5">•</span>{p}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
                {result.opportunities?.length > 0 && (
                  <div className="bg-surface-800 rounded-xl p-4 border border-surface-500">
                    <h4 className="text-xs font-semibold text-emerald-400 uppercase tracking-wide mb-2">Opportunities</h4>
                    <ul className="space-y-1">
                      {result.opportunities.slice(0, 4).map((o, i) => (
                        <li key={i} className="text-xs text-gray-400 flex items-start gap-1.5">
                          <span className="text-emerald-500 mt-0.5">•</span>{o}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {activeTab === 'linkedin' && (
          <div>
            <TextBlock
              content={result.linkedin_message}
              placeholder="No LinkedIn message generated."
            />
            {result.linkedin_message && (
              <p className="mt-2 text-xs text-gray-600">
                {result.linkedin_message.length} / 300 characters
              </p>
            )}
          </div>
        )}

        {activeTab === 'call' && (
          <TextBlock
            content={result.call_script}
            placeholder="No call script generated."
          />
        )}

        {activeTab === 'followups' && (
          <div className="space-y-4">
            {followUps.length === 0 ? (
              <p className="text-gray-600 italic text-sm">No follow-up sequence generated.</p>
            ) : followUps.map((email, i) => (
              <div key={i}>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-semibold text-gray-400 uppercase tracking-wide">
                    Follow-up {i + 1} — {['Day 3', 'Day 7', 'Day 14'][i] || `Email ${i+1}`}
                  </span>
                </div>
                <TextBlock content={email} />
              </div>
            ))}
          </div>
        )}

        {activeTab === 'sources' && (
          <div>
            {sources.length === 0 ? (
              <p className="text-gray-600 italic text-sm">No sources collected (mock data used).</p>
            ) : (
              <>
                <div className="flex flex-wrap gap-2 mb-4">
                  {Object.entries(sourceCounts).map(([agent, count]) => {
                    const meta = AGENT_LABELS[agent] || { label: agent, color: 'text-gray-400', bg: 'bg-surface-600 border-surface-500' }
                    return (
                      <span key={agent} className={`text-xs px-2.5 py-1 rounded-full border font-medium ${meta.color} ${meta.bg}`}>
                        {meta.label} · {count}
                      </span>
                    )
                  })}
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {sources.map((s, i) => (
                    <SourceCard key={i} source={s} index={i} />
                  ))}
                </div>
              </>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

// ── Tiny icons ─────────────────────────────────────────────────────────────
function CopyIcon({ className }) {
  return (
    <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
        d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
    </svg>
  )
}

function CheckIcon({ className }) {
  return (
    <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
    </svg>
  )
}
