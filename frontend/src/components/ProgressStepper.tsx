interface Stage {
  key: string
  label: string
  icon: string
}

const STAGES: Stage[] = [
  { key: 'download',  label: 'Download Audio',    icon: '⬇' },
  { key: 'separate',  label: 'Isolate Guitar',    icon: '🎸' },
  { key: 'transcribe',label: 'Transcribe Notes',  icon: '🎵' },
  { key: 'chords',    label: 'Detect Chords',     icon: '🎼' },
  { key: 'notation',  label: 'Generate Notation', icon: '📄' },
  { key: 'done',      label: 'Complete',          icon: '✓' },
]

interface ProgressEvent {
  stage: string
  message: string
  percent: number
}

interface Props {
  events: ProgressEvent[]
  currentStage: string
  percent: number
  error: string | null
}

export default function ProgressStepper({ events, currentStage, percent, error }: Props) {
  const currentIdx = STAGES.findIndex(s => s.key === currentStage)

  return (
    <div className="glass-card fade-in" style={{ padding: '32px', maxWidth: 720, margin: '0 auto' }}>
      <h3 style={{ fontSize: 18, fontWeight: 600, marginBottom: 24, color: 'var(--text-primary)' }}>
        Analysis in Progress
      </h3>

      {/* Progress bar */}
      <div style={{
        height: 6,
        background: 'rgba(255,255,255,0.06)',
        borderRadius: 3,
        marginBottom: 28,
        overflow: 'hidden',
      }}>
        <div style={{
          height: '100%',
          width: `${percent}%`,
          background: error
            ? 'var(--error)'
            : 'linear-gradient(90deg, var(--accent-primary), var(--accent-secondary))',
          borderRadius: 3,
          transition: 'width 0.5s ease',
          boxShadow: error ? 'none' : '0 0 12px var(--accent-glow)',
        }} />
      </div>

      {/* Stage steps */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginBottom: 24 }}>
        {STAGES.map((stage, idx) => {
          const isDone = idx < currentIdx || currentStage === 'done'
          const isActive = stage.key === currentStage && currentStage !== 'done'
          const isError = error && stage.key === currentStage

          return (
            <div
              key={stage.key}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 14,
                opacity: idx > currentIdx && currentStage !== 'done' ? 0.35 : 1,
                transition: 'opacity 0.3s',
              }}
            >
              {/* Circle indicator */}
              <div style={{
                width: 36,
                height: 36,
                borderRadius: '50%',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: 14,
                flexShrink: 0,
                border: isError ? '2px solid var(--error)'
                  : isDone || currentStage === 'done' ? '2px solid var(--success)'
                  : isActive ? '2px solid var(--accent-secondary)'
                  : '2px solid var(--border-glass)',
                background: isError ? 'rgba(248,113,113,0.15)'
                  : isDone || currentStage === 'done' ? 'rgba(34,211,160,0.15)'
                  : isActive ? 'rgba(124,58,237,0.25)'
                  : 'transparent',
                animation: isActive ? 'pulseGlow 2s infinite' : 'none',
                transition: 'all 0.3s',
              }}>
                {isActive ? (
                  <span style={{
                    width: 12, height: 12,
                    border: '2px solid rgba(255,255,255,0.3)',
                    borderTopColor: 'var(--accent-tertiary)',
                    borderRadius: '50%',
                    display: 'inline-block',
                    animation: 'spin 0.7s linear infinite',
                  }} />
                ) : isError ? '✗'
                  : isDone || currentStage === 'done' ? '✓'
                  : stage.icon}
              </div>

              {/* Label */}
              <div>
                <div style={{
                  fontSize: 14,
                  fontWeight: isActive ? 600 : 500,
                  color: isError ? 'var(--error)'
                    : isDone || currentStage === 'done' ? 'var(--success)'
                    : isActive ? 'var(--accent-tertiary)'
                    : 'var(--text-secondary)',
                  transition: 'color 0.3s',
                }}>
                  {stage.label}
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {/* Live log tail */}
      <div style={{
        background: 'rgba(0,0,0,0.4)',
        border: '1px solid var(--border-glass)',
        borderRadius: 8,
        padding: '12px 16px',
        maxHeight: 120,
        overflowY: 'auto',
      }}>
        {events.slice(-6).map((ev, i) => (
          <div key={i} style={{
            fontSize: 12,
            color: ev.stage === 'error' ? 'var(--error)' : 'var(--text-secondary)',
            fontFamily: 'JetBrains Mono, monospace',
            lineHeight: 1.8,
          }}>
            <span style={{ color: 'var(--text-muted)', marginRight: 8 }}>›</span>
            {ev.message}
          </div>
        ))}
        {error && (
          <div style={{ fontSize: 12, color: 'var(--error)', fontFamily: 'JetBrains Mono, monospace' }}>
            <span style={{ marginRight: 8 }}>✗</span>{error}
          </div>
        )}
      </div>
    </div>
  )
}
