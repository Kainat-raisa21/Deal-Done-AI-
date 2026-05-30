import React, { useEffect, useRef } from 'react'
import { usePipeline, AGENT_ORDER } from './hooks/usePipeline'
import QueryInput from './components/QueryInput'
import AgentCard from './components/AgentCard'
import ResultsDashboard from './components/ResultsDashboard'

// ── Agent display config (label + emoji for agents not yet activated) ─────
const AGENT_META = {
  query_understanding:   { label: 'Query Understanding',   emoji: '🧠' },
  task_planning:         { label: 'Task Planning',          emoji: '📋' },
  brand_intelligence:    { label: 'Website Intelligence',   emoji: '🌐' },
  web_research:          { label: 'Web Research',           emoji: '🔍' },
  linkedin_intelligence: { label: 'LinkedIn Intelligence',  emoji: '💼' },
  crm_retrieval:         { label: 'CRM History',            emoji: '📂' },
  competitor_analysis:   { label: 'Competitor Analysis',    emoji: '⚔️' },
  supervisor:            { label: 'Supervisor Validation',  emoji: '🔎' },
  strategy_reasoning:    { label: 'Strategic Reasoning',    emoji: '💡' },
  opportunity_mapping:   { label: 'Opportunity Mapping',    emoji: '🎯' },
  sales_strategy:        { label: 'Sales Strategy',         emoji: '🗺️' },
  outreach_generator:    { label: 'Outreach Generation',    emoji: '✉️' },
}

export default function App() {
  const { isRunning, agents, result, error, currentStep, run, cancel } = usePipeline()
  const bottomRef = useRef(null)
  const hasStarted = Object.values(agents).some(a => a.status !== 'pending')
  const doneCount  = Object.values(agents).filter(a => a.status === 'done').length
  const totalCount = AGENT_ORDER.length
  const progress   = Math.round((doneCount / totalCount) * 100)

  // Auto-scroll to bottom as agents update
  useEffect(() => {
    if (isRunning) bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [agents, isRunning])

  return (
    <div className="min-h-screen bg-surface-900 flex flex-col">

      {/* ── Navbar ─────────────────────────────────────────────────── */}
      <header className="border-b border-surface-600 bg-surface-800/80 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-5xl mx-auto px-6 py-3.5 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-brand-500 to-purple-600
                            flex items-center justify-center text-sm shadow-lg shadow-brand-900/50">
              🎯
            </div>
            <div>
              <span className="font-bold text-white tracking-tight">Deal Done</span>
              <span className="font-bold gradient-text tracking-tight"> AI</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {isRunning && (
              <div className="flex items-center gap-2 text-xs text-gray-400">
                <span className="w-1.5 h-1.5 bg-brand-500 rounded-full animate-pulse" />
                {currentStep}
              </div>
            )}
            <a
              href="https://github.com"
              target="_blank"
              rel="noopener noreferrer"
              className="text-gray-500 hover:text-gray-300 transition-colors"
              title="GitHub"
            >
              <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 24 24">
                <path fillRule="evenodd" clipRule="evenodd"
                  d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483
                     0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466
                     -.908-.62.069-.608.069-.608 1.003.07 1.531 1.032 1.531 1.032.892 1.53 2.341 1.088 2.91.832
                     .092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688
                     -.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004
                     1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7
                     1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338
                     -.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z"
                />
              </svg>
            </a>
          </div>
        </div>
      </header>

      {/* ── Main content ────────────────────────────────────────────── */}
      <main className="flex-1 max-w-5xl mx-auto w-full px-6 py-8 flex flex-col gap-6">

        {/* Hero — only show when idle */}
        {!hasStarted && !result && (
          <div className="text-center py-12 animate-fade-in">
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full
                            bg-brand-500/10 border border-brand-500/20 text-brand-400
                            text-xs font-medium mb-6">
              <span className="w-1.5 h-1.5 bg-brand-500 rounded-full animate-pulse" />
              Autonomous GTM Intelligence
            </div>
            <h1 className="text-4xl font-bold text-white mb-3 tracking-tight">
              Turn research into{' '}
              <span className="gradient-text">revenue</span>
            </h1>
            <p className="text-gray-400 max-w-md mx-auto text-base leading-relaxed">
              Enter a company and watch 12 AI agents research, analyse, and craft
              hyper-personalised outreach — live.
            </p>
          </div>
        )}

        {/* ── Progress section (shown while running or after run) ──── */}
        {(hasStarted || isRunning) && !result && (
          <div className="animate-fade-in">
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-sm font-semibold text-gray-300">
                Agent Pipeline
              </h2>
              <span className="text-xs text-gray-500">
                {doneCount} / {totalCount} complete
              </span>
            </div>

            {/* Progress bar */}
            <div className="h-1 bg-surface-600 rounded-full mb-4 overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-brand-500 to-purple-500 rounded-full transition-all duration-500"
                style={{ width: `${progress}%` }}
              />
            </div>

            {/* Agent cards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {AGENT_ORDER.map(id => {
                const agent = agents[id] || {}
                const meta  = AGENT_META[id] || {}
                return (
                  <AgentCard
                    key={id}
                    agentId={id}
                    agent={{
                      label: agent.label || meta.label || id,
                      emoji: agent.emoji || meta.emoji || '🤖',
                      status: agent.status || 'pending',
                      logs: agent.logs || [],
                      summary: agent.summary,
                    }}
                  />
                )
              })}
            </div>

            <div ref={bottomRef} />
          </div>
        )}

        {/* ── Error state ──────────────────────────────────────────── */}
        {error && (
          <div className="glass-card border-red-500/30 bg-red-500/5 p-4 animate-fade-in">
            <div className="flex items-start gap-3">
              <span className="text-red-400 text-lg mt-0.5">⚠️</span>
              <div>
                <p className="text-sm font-medium text-red-400 mb-1">Pipeline error</p>
                <p className="text-xs text-gray-400 font-mono whitespace-pre-wrap">{error}</p>
              </div>
            </div>
          </div>
        )}

        {/* ── Results dashboard ────────────────────────────────────── */}
        {result && (
          <>
            {/* Collapsed agent summary */}
            {hasStarted && (
              <div className="flex flex-wrap gap-2 animate-fade-in">
                {AGENT_ORDER.filter(id => agents[id]?.status === 'done').map(id => {
                  const meta = AGENT_META[id]
                  return (
                    <span key={id} className="text-xs px-2.5 py-1 rounded-full
                                              bg-emerald-500/10 border border-emerald-500/20
                                              text-emerald-400 flex items-center gap-1">
                      <span className="w-1.5 h-1.5 bg-emerald-500 rounded-full" />
                      {meta?.emoji} {meta?.label}
                    </span>
                  )
                })}
              </div>
            )}

            <ResultsDashboard result={result} />
          </>
        )}

      </main>

      {/* ── Sticky input bar ────────────────────────────────────────── */}
      <div className="sticky bottom-0 bg-surface-900/95 backdrop-blur-sm border-t border-surface-600">
        <div className="max-w-5xl mx-auto px-6 py-4">
          <QueryInput onSubmit={run} isRunning={isRunning} onCancel={cancel} />
        </div>
      </div>

    </div>
  )
}
