import { StrictMode, useCallback, useEffect, useState } from "react"
import { createRoot } from "react-dom/client"

import "./index.css"
import { ChatWindow } from "@/components/chat-window"
import { Button } from "@/components/ui/button"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
} from "@/components/ui/empty"
import { loadConfig } from "@/lib/bff"
import type { ToSite, ToWindow } from "@/messages"
import { texts } from "@/texts"

type Config = Awaited<ReturnType<typeof loadConfig>>

const setDark = (dark: boolean) =>
  document.documentElement.classList.toggle("dark", dark)

function App() {
  const [config, setConfig] = useState<Config | "failed">()
  const [attempt, setAttempt] = useState(0)
  const siteUrl = typeof config === "object" ? config.siteUrl : undefined

  useEffect(() => {
    const controller = new AbortController()
    loadConfig(controller.signal).then(setConfig, () => {
      if (!controller.signal.aborted) setConfig("failed")
    })
    return () => controller.abort()
  }, [attempt])

  const post = useCallback(
    (message: ToSite) => {
      if (siteUrl) parent.postMessage(message, new URL(siteUrl).origin)
    },
    [siteUrl]
  )

  useEffect(() => {
    if (!siteUrl) return
    const onMessage = ({ data, origin, source }: MessageEvent<ToWindow>) => {
      if (source !== parent || origin !== new URL(siteUrl).origin) return
      if (data.type === "theme") setDark(data.dark)
      if (data.type === "focus") document.querySelector("textarea")?.focus()
    }
    addEventListener("message", onMessage)
    post({ type: "ready" })
    return () => removeEventListener("message", onMessage)
  }, [siteUrl, post])

  if (!config) return null
  if (config === "failed") {
    return (
      <Empty className="h-dvh">
        <EmptyHeader>
          <EmptyDescription role="alert">{texts.offline}</EmptyDescription>
        </EmptyHeader>
        <EmptyContent>
          <Button
            onClick={() => {
              setConfig(undefined)
              setAttempt(attempt + 1)
            }}
          >
            {texts.retry}
          </Button>
        </EmptyContent>
      </Empty>
    )
  }
  return <ChatWindow {...config} post={post} />
}

setDark(location.hash === "#dark")
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>
)
