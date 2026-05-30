import { useState, useCallback, useRef } from 'react'

export const AGENT_ORDER = [
  'query_understanding',
  'task_planning',
  'brand_intelligence',
  'web_research',
  'linkedin_intelligence',
  'crm_retrieval',
  'competitor_analysis',
  'supervisor',
  'strategy_reasoning',
  'opportunity_mapping',
  'sales_strategy',
  'outreach_generator',
]

const initialAgentState = () =>
  Object.fromEntries(
    AGENT_ORDER.map(id => [id, { status: 'pending', label: '', emoji: '', logs: [] }])
  )

export function usePipeline() {
  const [isRunning, setIsRunning]   = useState(false)
  const [agents, setAgents]         = useState(initialAgentState())
  const [rawLogs, setRawLogs]       = useState([])
  const [result, setResult]         = useState(null)
  const [error, setError]           = useState(null)
  const [currentStep, setCurrentStep] = useState('')
  const abortRef = useRef(null)

  const reset = useCallback(() => {
    setAgents(initialAgentState())
    setRawLogs([])
    setResult(null)
    setError(null)
    setCurrentStep('')
  }, [])

  const updateAgent = useCallback((agentId, patch) => {
    setAgents(prev => ({
      ...prev,
      [agentId]: { ...prev[agentId], ...patch },
    }))
  }, [])

  const handleEvent = useCallback((event) => {
    switch (event.type) {

      case 'pipeline_start':
        setCurrentStep('Starting pipeline...')
        break

      case 'agent_log': {
        const { agent, label, emoji, message } = event
        setCurrentStep(`${emoji} ${label}`)
        setAgents(prev => {
          const existing = prev[agent] || { status: 'pending', logs: [] }
          const isFirst  = existing.status === 'pending'
          return {
            ...prev,
            [agent]: {
              status: 'running',
              label,
              emoji,
              logs: [...(existing.logs || []), message].slice(-5), // keep last 5 log lines
              // If the message looks like a completion line, mark done
              ...(isCompletionMessage(message) ? { status: 'done', summary: message } : {}),
            },
          }
        })
        break
      }

      case 'raw':
      case 'log':
        setRawLogs(prev => [...prev, event.text].slice(-200))
        break

      case 'result': {
        setResult(event.data)
        setCurrentStep('Done')
        // Mark any still-running agents as done
        setAgents(prev => {
          const updated = { ...prev }
          for (const id of Object.keys(updated)) {
            if (updated[id].status === 'running') {
              updated[id] = { ...updated[id], status: 'done' }
            }
          }
          return updated
        })
        break
      }

      case 'error':
        setError(event.message)
        setCurrentStep('Error')
        break

      case 'done':
        setIsRunning(false)
        break

      default:
        break
    }
  }, [])

  const run = useCallback(async (query) => {
    reset()
    setIsRunning(true)
    setError(null)

    const controller = new AbortController()
    abortRef.current = controller

    try {
      const response = await fetch('/api/analyze', {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ query }),
        signal:  controller.signal,
      })

      if (!response.ok) {
        throw new Error(`Server error: ${response.status}`)
      }

      const reader  = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer    = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() // keep incomplete line

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue
          try {
            const event = JSON.parse(line.slice(6))
            handleEvent(event)
          } catch { /* skip malformed */ }
        }
      }
    } catch (err) {
      if (err.name !== 'AbortError') {
        setError(err.message)
      }
    } finally {
      setIsRunning(false)
    }
  }, [reset, handleEvent])

  const cancel = useCallback(() => {
    abortRef.current?.abort()
    setIsRunning(false)
    setCurrentStep('Cancelled')
  }, [])

  return { isRunning, agents, rawLogs, result, error, currentStep, run, cancel, reset }
}

function isCompletionMessage(msg) {
  const lower = msg.toLowerCase()
  return (
    lower.includes('generated') ||
    lower.includes('found') ||
    lower.includes('extracted') ||
    lower.includes('complete') ||
    lower.includes('finished') ||
    lower.includes('signals') ||
    lower.includes('executives')
  )
}
