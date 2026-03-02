import React, { useState } from 'react'

interface UrlInputProps {
  onSubmit: (url: string) => void
  disabled: boolean
}

export default function UrlInput({ onSubmit, disabled }: UrlInputProps) {
  const [url, setUrl] = useState('')
  const [error, setError] = useState('')

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const trimmed = url.trim()
    if (!trimmed) {
      setError('Please enter a YouTube URL')
      return
    }
    // Basic YouTube URL validation
    const yt = /^(https?:\/\/)?(www\.)?(youtube\.com\/(watch\?.*v=|shorts\/)|youtu\.be\/)/i
    if (!yt.test(trimmed)) {
      setError('Please enter a valid YouTube URL')
      return
    }
    setError('')
    onSubmit(trimmed)
  }

  const examples = [
    { label: 'Wonderful Tonight', url: 'https://www.youtube.com/watch?v=rPqCT0TdY50' },
    { label: 'Hotel California', url: 'https://www.youtube.com/watch?v=BciS5krYL80' },
    { label: 'Knockin\' on Heaven\'s Door', url: 'https://www.youtube.com/watch?v=BDLlLEuKVAE' },
  ]

  return (
    <div className="glass-card" style={{ padding: '40px', maxWidth: 720, margin: '0 auto' }}>
      {/* Icon + title */}
      <div style={{ textAlign: 'center', marginBottom: 32 }}>
        <div style={{
          display: 'inline-flex',
          alignItems: 'center',
          justifyContent: 'center',
          width: 72,
          height: 72,
          borderRadius: '50%',
          background: 'linear-gradient(135deg, rgba(124,58,237,0.3), rgba(168,85,247,0.2))',
          border: '1px solid rgba(124,58,237,0.3)',
          marginBottom: 16,
          fontSize: 32,
        }}>
          🎸
        </div>
        <h2 style={{ fontSize: 24, fontWeight: 700, marginBottom: 8, color: 'var(--text-primary)' }}>
          Analyze Guitar
        </h2>
        <p style={{ color: 'var(--text-secondary)', fontSize: 15 }}>
          Paste a YouTube link to extract chords, tabs, and sheet music
        </p>
      </div>

      <form onSubmit={handleSubmit}>
        <div style={{
          display: 'flex',
          gap: 12,
          background: 'rgba(0,0,0,0.3)',
          border: `1px solid ${error ? 'var(--error)' : 'var(--border-glass)'}`,
          borderRadius: 'var(--radius-md)',
          padding: '6px 6px 6px 16px',
          transition: 'border-color 0.2s',
        }}>
          <span style={{ fontSize: 18, display: 'flex', alignItems: 'center', color: 'var(--text-muted)' }}>
            ▶
          </span>
          <input
            id="youtube-url-input"
            type="text"
            value={url}
            onChange={e => { setUrl(e.target.value); setError('') }}
            placeholder="https://www.youtube.com/watch?v=..."
            disabled={disabled}
            style={{
              flex: 1,
              background: 'transparent',
              border: 'none',
              outline: 'none',
              color: 'var(--text-primary)',
              fontSize: 15,
              fontFamily: 'Inter, sans-serif',
            }}
          />
          <button
            id="analyze-btn"
            type="submit"
            disabled={disabled || !url.trim()}
            className="btn-primary"
            style={{ padding: '10px 24px', fontSize: 14 }}
          >
            {disabled ? (
              <>
                <span style={{
                  width: 14, height: 14,
                  border: '2px solid rgba(255,255,255,0.3)',
                  borderTopColor: 'white',
                  borderRadius: '50%',
                  display: 'inline-block',
                  animation: 'spin 0.7s linear infinite',
                }} />
                Analyzing...
              </>
            ) : 'Analyze'}
          </button>
        </div>

        {error && (
          <p style={{ color: 'var(--error)', fontSize: 13, marginTop: 8, paddingLeft: 4 }}>
            ⚠ {error}
          </p>
        )}
      </form>

      {/* Example songs */}
      <div style={{ marginTop: 24, paddingTop: 24, borderTop: '1px solid var(--border-glass)' }}>
        <p style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 10, textTransform: 'uppercase', letterSpacing: '0.08em' }}>
          Try an example
        </p>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {examples.map(ex => (
            <button
              key={ex.label}
              onClick={() => { setUrl(ex.url); setError('') }}
              disabled={disabled}
              style={{
                padding: '6px 14px',
                border: '1px solid var(--border-glass)',
                borderRadius: 8,
                background: 'var(--bg-glass)',
                color: 'var(--text-secondary)',
                fontSize: 13,
                cursor: 'pointer',
                transition: 'all 0.2s',
                fontFamily: 'Inter, sans-serif',
              }}
              onMouseEnter={e => (e.currentTarget.style.borderColor = 'rgba(124,58,237,0.5)')}
              onMouseLeave={e => (e.currentTarget.style.borderColor = 'var(--border-glass)')}
            >
              {ex.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
