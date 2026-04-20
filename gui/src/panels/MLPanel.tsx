import { useState } from 'react'

type SimpathApi = {
  launchMLTraining?: (args: string[]) => void
}
const simpath = (window as Window & { simpath?: SimpathApi }).simpath

export function MLPanel() {
  const isElectron = !!simpath?.launchMLTraining

  // Dataset generation params
  const [genSamples, setGenSamples] = useState(2000)
  const [genGrid,    setGenGrid]    = useState(20)
  const [genDensity, setGenDensity] = useState(20)
  const [multiSize,  setMultiSize]  = useState(false)

  // Training params
  const [epochs,  setEpochs]  = useState(20)
  const [batch,   setBatch]   = useState(32)
  const [outPath, setOutPath] = useState('../models/path_cnn')

  const [status, setStatus] = useState('')

  function launch(mode: 'gui' | 'generate' | 'train') {
    if (!simpath?.launchMLTraining) {
      setStatus('Run inside the SIMPATH 5 desktop app to launch Python tools.')
      return
    }

    if (mode === 'gui') {
      simpath.launchMLTraining([])
      setStatus('Opening ML Training Tool…')
      return
    }

    if (mode === 'generate') {
      const args = [
        '-n', String(genSamples),
        '-g', String(genGrid),
        '-d', String(genDensity / 100),
        '--out', '../datasets/simpath5',
      ]
      if (multiSize) args.push('--multi-size')
      simpath.launchMLTraining(['generate_dataset.py', ...args])
      setStatus(`Generating ${genSamples} scenarios in terminal…`)
      return
    }

    if (mode === 'train') {
      simpath.launchMLTraining([
        'train.py',
        '--generate', String(genSamples),
        '--grid', String(genGrid),
        '--density', String(genDensity / 100),
        '--epochs', String(epochs),
        '--batch', String(batch),
        '--out', outPath,
      ])
      setStatus('Training started — check terminal for progress…')
    }
  }

  return (
    <div className="panel ml-panel">
      <h3>ML Training</h3>

      {/* Dataset */}
      <fieldset>
        <legend>Dataset Generation</legend>

        <label className="coord-label">
          Scenarios
          <input type="number" min={100} max={50000} step={100}
            value={genSamples}
            onChange={e => setGenSamples(parseInt(e.target.value) || 2000)}
            style={{ width: 70, marginLeft: 6 }} />
        </label>

        <label className="coord-label" style={{ marginTop: 4 }}>
          Grid size
          <input type="number" min={10} max={50}
            value={genGrid}
            onChange={e => setGenGrid(parseInt(e.target.value) || 20)}
            style={{ width: 55, marginLeft: 6 }} />
          <span style={{ marginLeft: 4, fontSize: '0.72rem', color: 'var(--text-dim)' }}>
            ×{genGrid}
          </span>
        </label>

        <label className="coord-label" style={{ marginTop: 4 }}>
          Obstacle %
          <input type="range" min={5} max={50}
            value={genDensity}
            onChange={e => setGenDensity(parseInt(e.target.value))}
            style={{ flex: 1, marginLeft: 8, marginRight: 6 }} />
          <span style={{ fontSize: '0.72rem', minWidth: 28 }}>{genDensity}%</span>
        </label>

        <label className="coord-label" style={{ marginTop: 4 }}>
          <input type="checkbox" checked={multiSize}
            onChange={e => setMultiSize(e.target.checked)}
            style={{ marginRight: 6 }} />
          Mixed sizes (10/15/20/25)
        </label>
      </fieldset>

      {/* Training */}
      <fieldset>
        <legend>Training Config</legend>

        <label className="coord-label">
          Epochs
          <input type="number" min={1} max={500}
            value={epochs}
            onChange={e => setEpochs(parseInt(e.target.value) || 20)}
            style={{ width: 60, marginLeft: 6 }} />
        </label>

        <label className="coord-label" style={{ marginTop: 4 }}>
          Batch
          <input type="number" min={8} max={256} step={8}
            value={batch}
            onChange={e => setBatch(parseInt(e.target.value) || 32)}
            style={{ width: 60, marginLeft: 6 }} />
        </label>

        <label className="coord-label" style={{ marginTop: 4, flexWrap: 'wrap' }}>
          Output
          <input type="text"
            value={outPath}
            onChange={e => setOutPath(e.target.value)}
            style={{ flex: 1, marginLeft: 6, minWidth: 0 }} />
        </label>
      </fieldset>

      {/* Actions */}
      <fieldset>
        <legend>Launch</legend>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>

          <button className="btn-primary" onClick={() => launch('gui')}>
            🖥 Open Full Training GUI
          </button>

          <button onClick={() => launch('generate')}
                  disabled={!isElectron}>
            📊 Generate Dataset Only
          </button>

          <button onClick={() => launch('train')}
                  disabled={!isElectron}>
            ⚡ Generate + Train (CLI)
          </button>
        </div>

        {!isElectron && (
          <p style={{ fontSize: '0.7rem', color: 'var(--text-dim)', marginTop: 6 }}>
            Run inside the desktop app to enable launching.
          </p>
        )}
      </fieldset>

      {status && (
        <p style={{ fontSize: '0.72rem', color: 'var(--ok)', marginTop: 4 }}>{status}</p>
      )}
    </div>
  )
}
