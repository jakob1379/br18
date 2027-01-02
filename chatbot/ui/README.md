# Chat window

The chat window of legalbot, built with Vite, React and shadcn/ui.

1. Build: `npm ci && npm run build`. The result is `dist/`: `legalbot.js` (the loader), `index.html` and `assets/`.
2. Serve: `uvicorn legalbot.chat_ui:app` is the BFF plus `dist/` under `/chat/` (`CHAT_UI_DIST` names another folder).
3. Set `DOCS_SITE_URL` to the site, the only one that may embed the window, and add the BFF's own origin to `ALLOWED_ORIGINS`.
4. Load it on a Zensical site, in `zensical.toml`: `extra_javascript = ["https://bff.example/chat/legalbot.js"]`.
   That URL is the whole configuration of the site: the loader takes the BFF address from it.
5. If the site has a CSP, allow the BFF's origin in `script-src` and `frame-src` (`scripts/csp_header.py --connect-src` does it).
6. Test: `npm test`; in the browser `uv run pytest tests/test_ui_smoke.py` with `CHROMIUM_PATH` set. Add components with `npx shadcn add`.
