import { useState } from 'react'

interface Props {
  chordTab: string
  leadTab: string
}

type TabView = 'chords' | 'lead'

export default function TabViewer({ chordTab, leadTab }: Props) {
  const [view, setView] = useState<TabView>('chords')
  const [copied, setCopied] = useState(false)

  const currentTab = view === 'chords' ? chordTab : leadTab

  const handleCopy = async () => {
    if (!currentTab) return
    await navigator.clipboard.writeText(currentTab)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Controls */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
        <div className="tab-bar">
          <button
            id="chords-tab-btn"
            className={`tab-btn ${view === 'chords' ? 'active' : ''}`}
            onClick={() => setView('chords')}
          >
            🎸 Rhythm Chords
          </button>
          <button
            id="lead-tab-btn"
            className={`tab-btn ${view === 'lead' ? 'active' : ''}`}
            onClick={() => setView('lead')}
          >
            🎵 Lead Melody
          </button>
        </div>

        <button
          onClick={handleCopy}
          style={{
            padding: '8px 16px',
            border: '1px solid var(--border-glass)',
            borderRadius: 8,
            background: copied ? 'rgba(34,211,160,0.15)' : 'var(--bg-glass)',
            color: copied ? 'var(--success)' : 'var(--text-secondary)',
            fontSize: 13,
            cursor: 'pointer',
            fontFamily: 'Inter, sans-serif',
            transition: 'all 0.2s',
            display: 'flex',
            alignItems: 'center',
            gap: 6,
          }}
        >
          {copied ? '✓ Copied!' : '📋 Copy Tab'}
        </button>
      </div>

      {/* Tab content */}
      <div style={{
        background: 'rgba(0,0,0,0.45)',
        border: '1px solid var(--border-glass)',
        borderRadius: 'var(--radius-md)',
        padding: '24px',
        overflowX: 'auto',
        minHeight: 200,
      }}>
        {currentTab ? (
          <pre
            className="mono"
            style={{
              color: 'var(--text-primary)',
              whiteSpace: 'pre',
              margin: 0,
            }}
          >
            {currentTab}
          </pre>
        ) : (
          <div style={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            minHeight: 160,
            color: 'var(--text-muted)',
            gap: 8,
          }}>
            <span style={{ fontSize: 28 }}>🎵</span>
            <p style={{ fontSize: 14 }}>
              {view === 'chords' ? 'No chord tab available' : 'No lead tab available'}
            </p>
          </div>
        )}
      </div>

      {/* Guide */}
      <div style={{
        display: 'flex',
        gap: 16,
        padding: '16px 20px',
        background: 'rgba(124,58,237,0.08)',
        border: '1px solid rgba(124,58,237,0.2)',
        borderRadius: 10,
        flexWrap: 'wrap',
      }}>
        {[
          { label: 'e', desc: 'High E string (thinnest)' },
          { label: 'B', desc: 'B string' },
          { label: 'G', desc: 'G string' },
          { label: 'D', desc: 'D string' },
          { label: 'A', desc: 'A string' },
          { label: 'E', desc: 'Low E string (thickest)' },
        ].map(s => (
          <div key={s.label} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <code style={{
              background: 'rgba(124,58,237,0.25)',
              padding: '2px 7px',
              borderRadius: 4,
              fontSize: 12,
              fontFamily: 'JetBrains Mono, monospace',
              color: 'var(--accent-tertiary)',
            }}>
              {s.label}
            </code>
            <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>{s.desc}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
