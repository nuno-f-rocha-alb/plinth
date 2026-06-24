import { useEffect, useState } from 'react'

export default function App() {
  const [status, setStatus] = useState<string>('checking…')

  useEffect(() => {
    fetch('/api/health')
      .then((r) => r.json())
      .then((j) => setStatus(j.status ?? 'unknown'))
      .catch(() => setStatus('offline'))
  }, [])

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="border-b border-border">
        <div className="mx-auto max-w-6xl px-6 py-4 flex items-center gap-3">
          <img src="/plinth-mark.svg" alt="" className="h-8 w-8" />
          <h1 className="text-xl font-semibold tracking-tight">Plinth</h1>
          <span className="ml-auto text-xs text-muted-foreground">api: {status}</span>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-6 py-10">
        <p className="text-muted-foreground">Scaffold. Catalog UI lands in the next /flow unit.</p>
      </main>
    </div>
  )
}
