import { useState, useEffect, useRef } from 'react'
import { engineApi } from '../api/engineApi'
import { useSimStore } from '../api/stateStore'

interface AlgoMetrics {
  algorithm:    string
  total_runs:   number
  successes:    number
  success_rate: number
  avg_time_ms:  number
  min_time_ms:  number
  max_time_ms:  number
  std_time_ms:  number
  avg_path_len: number
  min_path_len: number
  max_path_len: number
}

const BAR_COLOURS = ['#2196f3','#00c853','#ff9800','#e91e63','#9c27b0','#00bcd4']

export function DataPanel() {
  const connected = useSimStore(s => s.connected)

  const [recording,   setRecording]   = useState(false)
  const [recCount,    setRecCount]     = useState(0)
  const [metrics,     setMetrics]      = useState<AlgoMetrics[]>([])
  const [status,      setStatus]       = useState('')
  const [metricKey,   setMetricKey]    = useState<keyof AlgoMetrics>('avg_time_ms')
  const canvasRef = useRef<HTMLCanvasElement>(null)

  // Poll recording status when connected
  useEffect(() => {
    if (!connected) return
    const id = setInterval(async () => {
      try {
        const r = await engineApi.send({ type: 'get_recordings' }) as string
        const j = JSON.parse(r)
        setRecording(j.recording)
        setRecCount(j.count)
      } catch { /* ignore */ }
    }, 2000)
    return () => clearInterval(id)
  }, [connected])

  // Draw bar chart whenever metrics or metricKey changes
  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas || metrics.length === 0) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    const W = canvas.width, H = canvas.height
    const pad = { top: 20, right: 10, bottom: 50, left: 55 }
    const chartW = W - pad.left - pad.right
    const chartH = H - pad.top - pad.bottom

    ctx.clearRect(0, 0, W, H)
    ctx.fillStyle = '#1a1a2e'
    ctx.fillRect(0, 0, W, H)

    const vals = metrics.map(m => Number(m[metricKey]) || 0)
    const maxVal = Math.max(...vals, 0.001)
    const barW = Math.floor(chartW / metrics.length) - 4

    metrics.forEach((m, i) => {
      const val  = Number(m[metricKey]) || 0
      const barH = Math.round((val / maxVal) * chartH)
      const x    = pad.left + i * (barW + 4)
      const y    = pad.top + chartH - barH

      ctx.fillStyle = BAR_COLOURS[i % BAR_COLOURS.length]
      ctx.fillRect(x, y, barW, barH)

      // Value label
      ctx.fillStyle = '#e0e0f0'
      ctx.font = '10px monospace'
      ctx.textAlign = 'center'
      ctx.fillText(val.toFixed(1), x + barW / 2, Math.max(y - 3, pad.top + 10))

      // Algorithm label (rotated)
      ctx.save()
      ctx.translate(x + barW / 2, pad.top + chartH + 8)
      ctx.rotate(-Math.PI / 4)
      ctx.fillText(m.algorithm, 0, 0)
      ctx.restore()
    })

    // Y axis label
    ctx.fillStyle = '#888aaa'
    ctx.font = '10px sans-serif'
    ctx.textAlign = 'right'
    ctx.fillText(String(maxVal.toFixed(1)), pad.left - 4, pad.top + 10)
    ctx.fillText('0', pad.left - 4, pad.top + chartH)

    // Grid line at top
    ctx.strokeStyle = '#2a2a4a'
    ctx.beginPath()
    ctx.moveTo(pad.left, pad.top)
    ctx.lineTo(pad.left + chartW, pad.top)
    ctx.stroke()
  }, [metrics, metricKey])

  async function toggleRecording() {
    if (!connected) return
    try {
      if (recording) {
        await engineApi.send({ type: 'stop_recording' })
        setRecording(false)
        setStatus('Recording stopped.')
        await refreshMetrics()
      } else {
        await engineApi.send({ type: 'start_recording' })
        setRecording(true)
        setStatus('Recording started — run paths to collect data.')
      }
    } catch (e) { setStatus('Error: ' + String(e)) }
  }

  async function refreshMetrics() {
    try {
      const r = JSON.parse(await engineApi.send({ type: 'get_metrics' }) as string)
      setMetrics(r.metrics ?? [])
    } catch { /* ignore */ }
  }

  async function exportCSV() {
    if (!connected) return
    try {
      const r = JSON.parse(
        await engineApi.send({ type: 'export_dataset', format: 'csv' }) as string
      )
      if (r.type === 'error') { setStatus('Export error: ' + r.message); return }
      const blob = new Blob([r.data], { type: 'text/csv' })
      const url  = URL.createObjectURL(blob)
      const a    = document.createElement('a')
      a.href = url; a.download = `simpath_dataset_${Date.now()}.csv`; a.click()
      URL.revokeObjectURL(url)
      setStatus(`Exported ${r.count} runs as CSV.`)
    } catch (e) { setStatus('Export error: ' + String(e)) }
  }

  async function exportJSON() {
    if (!connected) return
    try {
      const r = JSON.parse(
        await engineApi.send({ type: 'export_dataset', format: 'json' }) as string
      )
      if (r.type === 'error') { setStatus('Export error: ' + r.message); return }
      const blob = new Blob([r.data], { type: 'application/json' })
      const url  = URL.createObjectURL(blob)
      const a    = document.createElement('a')
      a.href = url; a.download = `simpath_dataset_${Date.now()}.json`; a.click()
      URL.revokeObjectURL(url)
      setStatus(`Exported ${r.count} runs as JSON.`)
    } catch (e) { setStatus('Export error: ' + String(e)) }
  }

  async function clearData() {
    if (!connected) return
    await engineApi.send({ type: 'clear_recordings' })
    setRecCount(0); setMetrics([]); setStatus('Recordings cleared.')
  }

  const METRIC_LABELS: Record<string, string> = {
    avg_time_ms:  'Avg Time (ms)',
    min_time_ms:  'Min Time (ms)',
    max_time_ms:  'Max Time (ms)',
    std_time_ms:  'Std Time (ms)',
    success_rate: 'Success Rate',
    avg_path_len: 'Avg Path Length',
  }

  return (
    <div className="panel data-panel">
      <h3>Data &amp; Analytics</h3>

      {/* Recording */}
      <fieldset>
        <legend>Recording</legend>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
          <div className={`status-dot ${recording ? 'ok' : ''}`}
               style={{ animation: recording ? 'pulse 1s infinite' : 'none' }} />
          <span className="status-text">
            {recording ? `Recording — ${recCount} run(s)` : `Stopped — ${recCount} run(s)`}
          </span>
        </div>
        <div className="actions">
          <button
            className={recording ? 'btn-danger' : 'btn-primary'}
            onClick={toggleRecording}
            disabled={!connected}
          >{recording ? '⏹ Stop' : '⏺ Start'}</button>
          <button onClick={clearData} disabled={!connected || recCount === 0}>
            Clear
          </button>
        </div>
      </fieldset>

      {/* Metrics */}
      <fieldset>
        <legend>Metrics</legend>
        <div style={{ display: 'flex', gap: 6, marginBottom: 6 }}>
          <button onClick={refreshMetrics} disabled={!connected || recCount === 0}>
            Refresh
          </button>
          <select
            value={metricKey}
            onChange={e => setMetricKey(e.target.value as keyof AlgoMetrics)}
            style={{ flex: 1, padding: '2px 4px' }}
          >
            {Object.entries(METRIC_LABELS).map(([k, v]) =>
              <option key={k} value={k}>{v}</option>
            )}
          </select>
        </div>

        {metrics.length > 0 ? (
          <>
            <canvas ref={canvasRef} width={200} height={140}
              style={{ width: '100%', borderRadius: 4, display: 'block' }} />
            <div className="metrics-table">
              {metrics.map(m => (
                <div key={m.algorithm} className="metric-row">
                  <span className="metric-algo">{m.algorithm}</span>
                  <span className="metric-val">
                    {m.successes}/{m.total_runs} runs
                    &nbsp;·&nbsp;{(m.success_rate * 100).toFixed(0)}%
                    &nbsp;·&nbsp;{m.avg_time_ms.toFixed(1)} ms
                  </span>
                </div>
              ))}
            </div>
          </>
        ) : (
          <p className="data-hint">
            Start recording, run paths with different algorithms, then Refresh.
          </p>
        )}
      </fieldset>

      {/* Export */}
      <fieldset>
        <legend>Export Dataset</legend>
        <div className="actions">
          <button onClick={exportCSV}  disabled={!connected || recCount === 0}>CSV</button>
          <button onClick={exportJSON} disabled={!connected || recCount === 0}>JSON</button>
        </div>
        <small style={{ color: 'var(--text-dim)', fontSize: '0.7rem' }}>
          JSON format is loadable by the SIMPATH training tool.
        </small>
      </fieldset>

      {status && <p className="data-status">{status}</p>}
    </div>
  )
}
