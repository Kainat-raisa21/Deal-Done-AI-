import React, { useState, useRef, useEffect } from 'react'

const EXAMPLES = [
  'How should we sell our AI sales agent to Zoom?',
  'What\'s the best approach to sell to Notion for an upsell deal?',
  'Help me prepare a cold outreach strategy for HubSpot',
  'Competitive displacement pitch for Slack — we\'re selling a better async comms tool',
]

export default function QueryInput({ onSubmit, isRunning, onCancel }) {
  const [query, setQuery] = useState('')
  const [focused, setFocused] = useState(false)
  const textareaRef = useRef(null)

  // Auto-resize textarea
  useEffect(() => {
    const el = textareaRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = Math.min(el.scrollHeight, 120) + 'px'
  }, [query])

  const handleSubmit = (e) => {
    e.preventDefault()
    const q = query.trim()
    if (!q || isRunning) return
    onSubmit(q)
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit(e)
    }
  }

  return (
    <div className="relative">
      {/* Example chips */}
      {!isRunning && !query && (
        <div className="flex flex-wrap gap-2 mb-3">
          {EXAMPLES.slice(0, 2).map((ex, i) => (
            <button
              key={i}
              onClick={() => setQuery(ex)}
              className="text-xs px-3 py-1.5 rounded-full border border-surface-500
                         text-gray-400 hover:text-gray-200 hover:border-brand-500/50
                         hover:bg-surface-700 transition-all duration-150"
            >
              {ex.slice(0, 48)}…
            </button>
          ))}
        </div>
      )}

      <form onSubmit={handleSubmit}>
        <div className={`flex items-end gap-3 p-3 rounded-xl border transition-all duration-200
          ${focused
            ? 'border-brand-500/60 bg-surface-700 shadow-[0_0_0_3px_rgba(99,102,241,0.1)]'
            : 'border-surface-500 bg-surface-700'
          }`}
        >
          <textarea
            ref={textareaRef}
            value={query}
            onChange={e => setQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            onFocus={() => setFocused(true)}
            onBlur={() => setFocused(false)}
            placeholder="Ask about a company — e.g. 'How should we sell to Zoom?'"
            rows={1}
            disabled={isRunning}
            className="flex-1 bg-transparent text-gray-100 placeholder-gray-500 text-sm
                       resize-none outline-none leading-relaxed disabled:opacity-60"
          />

          {isRunning ? (
            <button
              type="button"
              onClick={onCancel}
              className="flex-shrink-0 flex items-center gap-1.5 px-4 py-2 rounded-lg
                         bg-red-500/20 hover:bg-red-500/30 text-red-400 text-sm font-medium
                         border border-red-500/30 transition-all duration-150"
            >
              <span className="w-2 h-2 bg-red-400 rounded-sm" />
              Stop
            </button>
          ) : (
            <button
              type="submit"
              disabled={!query.trim()}
              className="flex-shrink-0 flex items-center gap-2 px-5 py-2 rounded-lg
                         bg-gradient-to-r from-brand-600 to-purple-600
                         hover:from-brand-500 hover:to-purple-500
                         disabled:from-surface-600 disabled:to-surface-600
                         disabled:text-gray-500 text-white text-sm font-medium
                         transition-all duration-150 shadow-lg shadow-brand-900/40"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
              Analyze
            </button>
          )}
        </div>
        <p className="mt-1.5 text-xs text-gray-600 text-right">
          Press Enter to analyze · Shift+Enter for new line
        </p>
      </form>
    </div>
  )
}
