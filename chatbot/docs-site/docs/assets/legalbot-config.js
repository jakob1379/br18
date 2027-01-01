/*
 * LegalBot widget configuration for the Zensical docs site. Loaded before legalbot-widget.js, the
 * small loader, which reads window.LegalBotConfig and on first open imports the Deep Chat based chat
 * (legalbot-chat.mjs; see extra_javascript in zensical.toml). Other keys: title, lang ("en"|"da"),
 * getTurnstileToken (async () => token, sent as X-Turnstile-Token on every turn).
 *
 * - endpoint: the public BFF. Local development talks to the BFF on :8787; a deployment routes
 *   /api/* on the docs origin to the BFF (deploy/Caddyfile). Either way the BFF's ALLOWED_ORIGINS
 *   must contain this site's origin.
 * - docsUrl: deliberately unset. The widget then takes `site_url` from GET {endpoint}/api/config,
 *   i.e. the BFF's DOCS_SITE_URL - the same value the BFF builds citation URLs from - so the two
 *   can never drift apart (a mismatch would silently turn every citation into plain text).
 * - sameSite: citations are re-rooted on this site (so they also work on localhost previews),
 *   navigate in place, and a citation for the current page scrolls to and flashes the section.
 */
window.LegalBotConfig = {
  endpoint: ["localhost", "127.0.0.1"].includes(location.hostname) ? "http://localhost:8787" : location.origin,
  sameSite: true,
  title: "Ask the legal library",
};
