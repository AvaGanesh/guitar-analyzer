interface Chord {
  onset: number
  duration: number
  symbol: string
  root: string
  quality: string
  beat: number | null
}

interface Props {
  chordStaffPng: string | null    // base64 PNG
  leadStaffPng: string | null     // base64 PNG
  chords: Chord[]
  tempoBpm: number
  timeSignature: string
  lilypond: boolean
}

export default function NotationViewer({
  chordStaffPng, leadStaffPng, chords, tempoBpm, timeSignature, lilypond
}: Props) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 24 }}>
      {/* Meta info */}
      <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap' }}>
        {[
          { label: 'Tempo', value: `${tempoBpm.toFixed(0)} BPM` },
          { label: 'Time Sig', value: timeSignature },
          { label: 'Chords Found', value: String(chords.length) },
          { label: 'LilyPond', value: lilypond ? '✓ Available' : '✗ Not Installed' },
        ].map(item => (
          <div key={item.label} className="glass-card" style={{ padding: '12px 20px', flex: '1 1 120px' }}>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.07em', marginBottom: 4 }}>
              {item.label}
            </div>
            <div style={{ fontSize: 18, fontWeight: 700, color: 'var(--text-primary)' }}>
              {item.value}
            </div>
          </div>
        ))}
      </div>

      {/* Chord progression display */}
      {chords.length > 0 && (
        <div className="glass-card" style={{ padding: '24px' }}>
          <h4 style={{ fontSize: 15, fontWeight: 600, marginBottom: 16, color: 'var(--text-secondary)' }}>
            Chord Progression
          </h4>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
            {chords.map((c, i) => (
              <div key={i} className="chord-badge" title={`${c.root} ${c.quality} @ ${c.onset.toFixed(1)}s`}>
                {c.symbol || c.root}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Staff notation PNGs */}
      {(chordStaffPng || leadStaffPng) ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {chordStaffPng && (
            <div className="glass-card" style={{ padding: '24px' }}>
              <h4 style={{ fontSize: 14, fontWeight: 600, marginBottom: 16, color: 'var(--text-secondary)' }}>
                Chord Staff Notation
              </h4>
              <div style={{ overflowX: 'auto' }}>
                <img
                  src={`data:image/png;base64,${chordStaffPng}`}
                  alt="Chord staff notation"
                  style={{ maxWidth: '100%', borderRadius: 8, filter: 'invert(0.85) hue-rotate(200deg)' }}
                />
              </div>
            </div>
          )}
          {leadStaffPng && (
            <div className="glass-card" style={{ padding: '24px' }}>
              <h4 style={{ fontSize: 14, fontWeight: 600, marginBottom: 16, color: 'var(--text-secondary)' }}>
                Lead Melody Notation
              </h4>
              <div style={{ overflowX: 'auto' }}>
                <img
                  src={`data:image/png;base64,${leadStaffPng}`}
                  alt="Lead melody notation"
                  style={{ maxWidth: '100%', borderRadius: 8, filter: 'invert(0.85) hue-rotate(200deg)' }}
                />
              </div>
            </div>
          )}
        </div>
      ) : (
        <div className="glass-card" style={{ padding: '24px', textAlign: 'center', color: 'var(--text-muted)' }}>
          <div style={{ fontSize: 32, marginBottom: 8 }}>🎼</div>
          <p style={{ fontSize: 14 }}>
            {lilypond
              ? 'Staff notation images will appear here after generation'
              : 'Install LilyPond to enable staff notation: brew install lilypond'}
          </p>
        </div>
      )}
    </div>
  )
}
