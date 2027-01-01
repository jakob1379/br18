import type { Stage } from "@/lib/bff"

export const texts = {
  title: "Spørg om loven",
  emptyTitle: "Hvad vil du vide?",
  emptyText:
    "Svarene bygger på lovteksterne her på siden og henviser til den bestemmelse, de bygger på.",
  suggestions: [
    "Hvor langt opsigelsesvarsel har en funktionær?",
    "Hvor stort et depositum må en udlejer kræve?",
    "Hvor hurtigt skal en myndighed svare på en anmodning om aktindsigt?",
  ],
  disclaimer:
    "Svarene er information, ikke juridisk rådgivning. Læs altid den bestemmelse, der henvises til.",
  placeholder: "Stil et spørgsmål om lovteksterne",
  send: "Send spørgsmål",
  stop: "Stop svaret",
  reset: "Ny samtale",
  close: "Luk",
  conversation: "Samtale",
  toEnd: "Gå til det nyeste",
  starting: "Sender spørgsmålet",
  stages: {
    searching: "Søger i lovteksterne",
    reading: "Læser bestemmelserne",
    reasoning: "Overvejer",
    writing: "Skriver svaret",
  } satisfies Record<Stage, string>,
  sources: (n: number) => (n === 1 ? "1 kilde" : `${n} kilder`),
  source: (n: number, label: string) => `Kilde ${n}: ${label}`,
  ready: (n: number) =>
    n
      ? `Svaret er klar med ${n === 1 ? "1 kilde" : `${n} kilder`}.`
      : "Svaret er klar.",
  stopped: "Svaret blev stoppet.",
  interrupted: "Svaret blev afbrudt. Prøv igen.",
  offline: "Assistenten svarer ikke. Tjek forbindelsen, og prøv igen.",
  failed: "Noget gik galt. Prøv igen.",
  unavailable: "Assistenten er ikke tilgængelig lige nu. Prøv igen senere.",
  refused: {
    403: "Assistenten kan ikke bruges fra denne side.",
    413: "Spørgsmålet er for langt.",
    429: "Der er stillet for mange spørgsmål lige nu.",
  } as Record<number, string>,
  retryIn: (seconds: number) =>
    seconds < 90
      ? ` Prøv igen om ${seconds} sekunder.`
      : ` Prøv igen om ${Math.ceil(seconds / 60)} minutter.`,
  retry: "Prøv igen",
}
