export type ToWindow = { type: "theme"; dark: boolean } | { type: "focus" }

export type ToSite =
  { type: "ready" } | { type: "close" } | { type: "navigate"; url: string }
