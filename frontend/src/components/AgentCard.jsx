import React from 'react'

const STATUS_CONFIG = {
  pending: {
    dot:   'bg-gray-600',
    ring:  'border-surface-500',
    text:  'text-gray-500',
    label: 'Waiting',
  },
  running: {
    dot:   'bg-brand-500 animate-pulse-slow',
    ring:  'border-brand-500/50',
    text:  'text-brand-400',
    label: 'Running',
  },
  done: {
    dot:   'bg-emerald-500',
    ring:  'border-emerald-500/30',
    text:  'text-emerald-400',
    label: 'Done',
  },
  error: {
    dot:   'bg-red-500',
    ring:  'border-red-500/30',
    text:  'text-red-400',
    label: 'Error',
  },
}

export default function AgentCard({ agentId, agent }) {
  const { status, label, emoji, logs = [], summary } = agent
  const cfg = STATUS_CONFIG[status] || STATUS_CONFIG.pending

  const displayLabel = label || agentId.replace(/_/g, ' ')
    .replace(/\b\w/g, c => c.toUpperCase())

  const latestLog = summary || logs[logs.length - 1] || ''

  return (
    <div
      className={`flex items-start gap-3 px-4 py-3 rounded-lg border transition-all duration-300 animate-slide-up
        ${status === 'pending' ? 'opacity-40' : 'opacity-100'}
        ${cfg.ring} bg-surface-800`}
    >
      {/* Status dot */}
      <div className="mt-1 flex-shrink-0">
        <span className={`inline-block w-2 h-2 rounded-full ${cfg.dot}`} />
      </div>

      {/* Content */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center justify-between gap-2">
          <span className="text-sm font-medium text-gray-200 truncate">
            {emoji && <span className="mr-1.5">{emoji}</span>}
            {displayLabel}
          </span>
          <span className={`text-xs font-medium ${cfg.text} flex-shrink-0`}>
            {cfg.label}
          </span>
        </div>

        {status !== 'pending' && latestLog && (
          <p className="mt-0.5 text-xs text-gray-500 truncate">{latestLog}</p>
        )}

        {status === 'running' && (
          <div className="mt-1.5 h-0.5 bg-surface-600 rounded-full overflow-hidden">
            <div className="h-full bg-gradient-to-r from-brand-500 to-purple-500 rounded-full animate-[shimmer_1.5s_ease-in-out_infinite]"
              style={{ width: '60%', animation: 'shimmer 1.5s ease-in-out infinite' }}
            />
          </div>
        )}
      </div>
    </div>
  )
}
