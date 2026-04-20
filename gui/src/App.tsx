import { useEffect, useRef, useState } from 'react'
import { MapCanvas }      from './canvas/MapCanvas'
import { MapCanvas3D, type MapCanvas3DHandle } from './canvas/MapCanvas3D'
import { ControlPanel }   from './panels/ControlPanel'
import { AlgorithmPanel } from './panels/AlgorithmPanel'
import { PluginPanel }    from './panels/PluginPanel'
import { Panel3D }        from './panels/Panel3D'
import { DataPanel }      from './panels/DataPanel'
import { MLPanel }        from './panels/MLPanel'
import { useSimStore }    from './api/stateStore'
import { engineApi }      from './api/engineApi'
import { engineApi3D }    from './api/engineApi3D'

import { UpdateChecker }         from './licensing/UpdateChecker'
import { LicenseDialog }         from './licensing/components/LicenseDialog'
import { UpdateBanner }          from './licensing/components/UpdateBanner'
import { ElectronUpdateBanner }  from './licensing/components/ElectronUpdateBanner'
import type { LicenseStatus } from './api/engineApi'
import type { UpdateStatus }  from './licensing/UpdateChecker'

// ── Configuration ─────────────────────────────────────────────────────────────
const APP_VERSION         = '5.0.0'
const UPDATE_MANIFEST_URL = 'https://www.roboticser.com/simpath/version.json'

const updateChecker = new UpdateChecker(APP_VERSION, UPDATE_MANIFEST_URL, 'simpath5')

type AppMode = '2D' | '3D'

type SimpathApi = {
  onToggleLeftPanel?:  (cb: () => void) => void
  onToggleRightPanel?: (cb: () => void) => void
}
const simpathApi = (window as Window & { simpath?: SimpathApi }).simpath

export default function App() {
  const connect = useSimStore(s => s.connect)

  const [mode,          setMode]          = useState<AppMode>('2D')
  const [license,       setLicense]       = useState<LicenseStatus | null>(null)
  const [updateStatus,  setUpdateStatus]  = useState<UpdateStatus  | null>(null)
  const [showLicDialog, setShowLicDialog] = useState(false)

  // ── Panel visibility ──────────────────────────────────────────────────────
  const [showLeft,  setShowLeft]  = useState(true)
  const [showRight, setShowRight] = useState(true)

  // ── 3D state ──────────────────────────────────────────────────────────────
  const [conn3D,   setConn3D]   = useState(false)
  const [algos3D,  setAlgos3D]  = useState<string[]>([])
  const [status3D, setStatus3D] = useState('Disconnected')
  const xs3D = 15, ys3D = 15, zs3D = 8
  const [start3D] = useState<[number,number,number]>([0,0,0])
  const [goal3D]  = useState<[number,number,number]>([14,14,7])
  const canvas3DRef = useRef<MapCanvas3DHandle>(null)

  // ── 2D init ───────────────────────────────────────────────────────────────
  useEffect(() => {
    connect()
    updateChecker.check().then(setUpdateStatus).catch(() => {})

    // Listen for panel toggle events from the Electron View menu
    simpathApi?.onToggleLeftPanel?.(() => setShowLeft(v => !v))
    simpathApi?.onToggleRightPanel?.(() => setShowRight(v => !v))
  }, [connect])

  const connected2D = useSimStore(s => s.connected)
  useEffect(() => {
    if (!connected2D) return
    engineApi.getLicense().then(setLicense).catch(() => {})
  }, [connected2D])

  // ── 3D connect / disconnect ───────────────────────────────────────────────
  useEffect(() => {
    if (mode !== '3D') {
      engineApi3D.disconnect()
      setConn3D(false); setStatus3D('Disconnected')
      return
    }
    setStatus3D('Connecting…')
    engineApi3D.connect(
      async () => {
        setConn3D(true); setStatus3D('Connected')
        try { const algos = await engineApi3D.listAlgorithms(); setAlgos3D(algos) } catch {}
        try { await engineApi3D.setGrid(xs3D, ys3D, zs3D); canvas3DRef.current?.refreshGrid() } catch {}
        setStatus3D('Ready')
      },
      () => { setConn3D(false); setStatus3D('Disconnected') },
    )
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode])

  // ── CSS grid columns driven by panel visibility ───────────────────────────
  const gridStyle: React.CSSProperties = {
    '--left-w':  showLeft  ? '280px' : '0px',
    '--right-w': showRight ? '320px' : '0px',
  } as React.CSSProperties

  const tier = license?.tier ?? '…'

  return (
    <>
      <UpdateBanner status={updateStatus} />
      <ElectronUpdateBanner />

      <div className="app-layout" style={gridStyle}>
        <header className="app-header">
          {/* Logo */}
          <span className="logo">SIMPATH <strong>5</strong></span>
          <span className="subtitle">Path Planning Simulation</span>

          {/* Mode toggle */}
          <div className="mode-toggle">
            <button className={mode === '2D' ? 'mode-btn active' : 'mode-btn'}
              onClick={() => { if (mode !== '2D') setMode('2D') }}>2D</button>
            <button className={mode === '3D' ? 'mode-btn active' : 'mode-btn'}
              onClick={() => { if (mode !== '3D') setMode('3D') }}>3D</button>
          </div>

          {/* Panel toggles */}
          <button
            className={`panel-toggle${showLeft ? ' active' : ''}`}
            onClick={() => setShowLeft(v => !v)}
            title="Toggle left panel"
          >◧ Controls</button>

          <button
            className={`panel-toggle${showRight ? ' active' : ''}`}
            onClick={() => setShowRight(v => !v)}
            title="Toggle right panel (Data & ML)"
          >▧ Data & ML</button>

          <div className="header-right">
            <button className="license-badge"
              data-tier={license?.tier ?? 'TRIAL'}
              onClick={() => setShowLicDialog(true)}
              title={license?.message ?? 'Click to manage license'}
            >{tier}</button>

            <span className="update-status"
              title={updateStatus?.message ?? 'Checking for updates…'}
            >{
              updateStatus === null ? '⟳'
              : updateStatus.message.startsWith('Could not') ? '⚠ offline'
              : updateStatus.updateAvailable ? '↑ update'
              : '✓'
            }</span>

            <span className="version">v{APP_VERSION}</span>
          </div>
        </header>

        {/* ── Left sidebar ─────────────────────────────────────────────────── */}
        <aside className={`sidebar${showLeft ? '' : ' collapsed'}`}>
          {mode === '2D' ? (
            <>
              <ControlPanel />
              <AlgorithmPanel />
              <PluginPanel />
            </>
          ) : (
            <Panel3D
              connected={conn3D}
              algorithms={algos3D}
              status={status3D}
              onStatusChange={setStatus3D}
              onGridChanged={async () => { canvas3DRef.current?.refreshGrid() }}
              onPathFound={(path, _ms) => { canvas3DRef.current?.setPath(path) }}
              onPathClear={() => { canvas3DRef.current?.setPath([]) }}
              onAlgosChanged={setAlgos3D}
            />
          )}
          <div className="sidebar-footer">
            <span>© 2025 Amir Ali Mokhtarzadeh</span>
            <span>SIMPATH 5{mode === '3D' ? ' — 3D' : ''}</span>
          </div>
        </aside>

        {/* ── Canvas ───────────────────────────────────────────────────────── */}
        <main className={mode === '3D' ? 'canvas-area canvas-area-3d' : 'canvas-area'}>
          {mode === '2D'
            ? <MapCanvas />
            : <MapCanvas3D ref={canvas3DRef}
                xs={xs3D} ys={ys3D} zs={zs3D}
                start={start3D} goal={goal3D} />
          }
        </main>

        {/* ── Right sidebar — ML ────────────────────────────────────────────── */}
        <aside className={`right-sidebar${showRight ? '' : ' collapsed'}`}>
          <DataPanel />
          <MLPanel />
        </aside>
      </div>

      {showLicDialog && (
        <LicenseDialog
          current={license}
          onActivated={result => { setLicense(result); setShowLicDialog(false) }}
          onClose={() => setShowLicDialog(false)}
        />
      )}
    </>
  )
}
