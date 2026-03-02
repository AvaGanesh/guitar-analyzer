import { useState, useRef } from 'react'
import './index.css'
import UrlInput from './components/UrlInput'
import ProgressStepper from './components/ProgressStepper'
import NotationViewer from './components/NotationViewer'
import TabViewer from './components/TabViewer'

type AppState = 'idle' | 'analyzing' | 'done' | 'error'
type ResultTab = 'staff' | 'tab'

interface ProgressEvent {
  stage: string
  message: string
  percent: number
}

interface AnalysisResult {
  meta: { title: string; duration: number; uploader: string; thumbnail: string }
  tempo_bpm: number
  time_signature: string
  chords: Array<{ onset: number; duration: number; symbol: string; root: string; quality: string; beat: number | null }>
  chord_tab: string
  lead_tab: string
  chord_staff_png: string | null
  lead_staff_png: string | null
  lilypond_available: boolean
}

export default function App() {
  const [appState, setAppState] = useState<AppState>('idle')
  const [events, setEvents] = useState<ProgressEvent[]>([])
  const [currentStage, setCurrentStage] = useState('')
  const [percent, setPercent] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<AnalysisResult | null>(null)
  const [resultTab, setResultTab] = useState<ResultTab>('staff')
  const esRef = useRef<EventSource | null>(null)

  const handleAnalyze = async (url: string) => {
    setAppState('analyzing')
    setEvents([])
    setError(null)
    setResult(null)
    setCurrentStage('download')
    setPercent(0)

    try {
      // 1. Start job
      const resp = await fetch('/api/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url }),
      })
      if (!resp.ok) {
        const err = await resp.json()
        throw new Error(err.detail || 'Failed to start analysis')
      }
      const { job_id } = await resp.json()

      // 2. Stream progress
      const es = new EventSource(`/api/stream/${job_id}`)
      esRef.current = es

      es.onmessage = async (e) => {
        try {
          const ev: ProgressEvent = JSON.parse(e.data)
          if (ev.stage === 'ping') return

          setEvents(prev => [...prev, ev])
          setCurrentStage(ev.stage)
          setPercent(ev.percent)

          if (ev.stage === 'done') {
            es.close()
            // Fetch results
            const resResp = await fetch(`/api/results/${job_id}`)
            if (!resResp.ok) throw new Error('Failed to fetch results')
            const data: AnalysisResult = await resResp.json()
            setResult(data)
            setAppState('done')
          } else if (ev.stage === 'error') {
            es.close()
            setError(ev.message)
            setAppState('error')
          }
        } catch (err) {
          console.error('SSE parse error:', err)
        }
      }

      es.onerror = () => {
        es.close()
        setError('Connection to server lost')
        setAppState('error')
      }
    } catch (err: any) {
      setError(err.message)
      setAppState('error')
    }
  }

  const handleReset = () => {
    esRef.current?.close()
    setAppState('idle')
    setEvents([])
    setError(null)
    setResult(null)
    setPercent(0)
    setCurrentStage('')
  }

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <header style={{
        padding: '20px 32px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        borderBottom: '1px solid var(--border-glass)',
        background: 'rgba(0,0,0,0.2)',
        backdropFilter: 'blur(16px)',
        position: 'sticky',
        top: 0,
        zIndex: 10,
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <div style={{ fontSize: 28 }}>🎸</div>
          <div>
            <h1 style={{ fontSize: 18, fontWeight: 700, lineHeight: 1.2 }} className="gradient-text">
              Guitar Analyzer
            </h1>
            <p style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 2 }}>
              YouTube → Chords · Staff · Tabs
            </p>
          </div>
        </div>
        {appState !== 'idle' && (
          <button
            onClick={handleReset}
            style={{
              padding: '8px 16px',
              border: '1px solid var(--border-glass)',
              borderRadius: 8,
              background: 'var(--bg-glass)',
              color: 'var(--text-secondary)',
              fontSize: 13,
              cursor: 'pointer',
              fontFamily: 'Inter, sans-serif',
            }}
          >
            ← New Analysis
          </button>
        )}
      </header>

      {/* Main */}
      <main style={{ flex: 1, padding: '40px 24px', maxWidth: 900, margin: '0 auto', width: '100%' }}>
        {appState === 'idle' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 40 }}>
            {/* Hero */}
            <div style={{ textAlign: 'center', paddingTop: 20 }}>
              <h2 style={{ fontSize: 42, fontWeight: 800, lineHeight: 1.15, marginBottom: 16 }}>
                <span className="gradient-text">Decode Any Guitar Song</span>
              </h2>
              <p style={{ fontSize: 17, color: 'var(--text-secondary)', maxWidth: 520, margin: '0 auto' }}>
                Paste a YouTube link. We'll isolate the guitar, detect chords, and generate
                staff notation and guitar tabs automatically.
              </p>
            </div>

            {/* Feature pills */}
            <div style={{ display: 'flex', justifyContent: 'center', gap: 10, flexWrap: 'wrap' }}>
              {['🤖 AI Separation', '🎵 Note Transcription', '🎼 Staff PNG', '🎸 ASCII Tabs', '📊 Beat Tracking'].map(f => (
                <div key={f} style={{
                  padding: '6px 14px',
                  border: '1px solid var(--border-glass)',
                  borderRadius: 100,
                  background: 'var(--bg-glass)',
                  fontSize: 13,
                  color: 'var(--text-secondary)',
                }}>
                  {f}
                </div>
              ))}
            </div>

            <UrlInput onSubmit={handleAnalyze} disabled={false} />
          </div>
        )}

        {(appState === 'analyzing' || appState === 'error') && (
          <ProgressStepper
            events={events}
            currentStage={currentStage}
            percent={percent}
            error={error}
          />
        )}

        {appState === 'done' && result && (
          <div className="fade-in" style={{ display: 'flex', flexDirection: 'column', gap: 28 }}>
            {/* Song meta */}
            <div className="glass-card" style={{ padding: '20px 24px', display: 'flex', gap: 16, alignItems: 'center' }}>
              {result.meta.thumbnail && (
                <img
                  src={result.meta.thumbnail}
                  alt={result.meta.title}
                  style={{ width: 72, height: 72, borderRadius: 8, objectFit: 'cover', flexShrink: 0 }}
                />
              )}
              <div>
                <h2 style={{ fontSize: 20, fontWeight: 700, marginBottom: 4 }}>{result.meta.title}</h2>
                <p style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
                  {result.meta.uploader} · {Math.floor(result.meta.duration / 60)}:{String(result.meta.duration % 60).padStart(2, '0')}
                </p>
              </div>
            </div>

            {/* Result tab switcher */}
            <div style={{ display: 'flex', justifyContent: 'center' }}>
              <div className="tab-bar">
                <button
                  id="staff-view-btn"
                  className={`tab-btn ${resultTab === 'staff' ? 'active' : ''}`}
                  onClick={() => setResultTab('staff')}
                >
                  🎼 Staff Notation
                </button>
                <button
                  id="tab-view-btn"
                  className={`tab-btn ${resultTab === 'tab' ? 'active' : ''}`}
                  onClick={() => setResultTab('tab')}
                >
                  🎸 Guitar Tab
                </button>
              </div>
            </div>

            {resultTab === 'staff' && (
              <NotationViewer
                chordStaffPng={result.chord_staff_png}
                leadStaffPng={result.lead_staff_png}
                chords={result.chords}
                tempoBpm={result.tempo_bpm}
                timeSignature={result.time_signature}
                lilypond={result.lilypond_available}
              />
            )}

            {resultTab === 'tab' && (
              <div className="glass-card" style={{ padding: '24px' }}>
                <TabViewer
                  chordTab={result.chord_tab}
                  leadTab={result.lead_tab}
                />
              </div>
            )}
          </div>
        )}
      </main>

      {/* Footer */}
      <footer style={{
        textAlign: 'center',
        padding: '20px',
        color: 'var(--text-muted)',
        fontSize: 12,
        borderTop: '1px solid var(--border-glass)',
      }}>
        Guitar Analyzer · Powered by Demucs + basic-pitch + music21 + LilyPond
      </footer>
    </div>
  )
}
