# Vendored front-end libraries

Kept in the repo so the app works fully offline (no CDN at runtime).

| File | Library | Version | Source | SHA-256 |
|------|---------|---------|--------|---------|
| `konva.min.js` | Konva (MIT) | 10.11.0 | https://unpkg.com/konva@10.11.0/konva.min.js | `CB785ECAB6DB13C5F444751D1BFB13A8E0BD024539AD6C0801ADDD7642FB53D2` |
| `../fonts/Geist-Variable.woff2` | Geist (SIL OFL 1.1, `../fonts/OFL.txt`) | 1.9.2 | npm `geist@1.9.2`, `dist/fonts/geist-sans/` | `3626EBA547294501C8A4D662C7D9EA3B49734409A4C5A1CCF12FA86429B1687E` |
| `../fonts/GeistMono-Variable.woff2` | Geist Mono (SIL OFL 1.1, `../fonts/OFL.txt`) | 1.9.2 | npm `geist@1.9.2`, `dist/fonts/geist-mono/` | `5D93EE62680BBEC1ABC5405C2658311F9396F6F9A821EF8551EC463887E600D4` |

The fonts are variable files (one file covers weights 400, 500 and 600). They were
downloaded once at development time; nothing is fetched at runtime.
