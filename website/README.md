# Bloodsack website

The production site is at [bloodsack.pages.dev](https://bloodsack.pages.dev/).

Run `npm ci`, `npm test`, and `npm run build` in this directory. Vite writes the site to `dist`.

## Cloudflare Pages

Connect the Pages project to `Stephanvs/Bloodsack` using the Cloudflare GitHub app. Use these build settings.

| Setting | Value |
| --- | --- |
| Production branch | `main` |
| Root directory | `website` |
| Build command | `npm ci --no-audit --no-fund && npm test && npm run build` |
| Build output directory | `dist` |
| `SKIP_DEPENDENCY_INSTALL` | `true` |
| Build watch paths | `website/*` |

Enable automatic production deployments. Cloudflare builds from GitHub using the Node version in `.node-version`. The GitHub app handles repository access. This setup requires no GitHub Actions secret or Cloudflare API token.
