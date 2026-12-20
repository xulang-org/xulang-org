# Cloudflare Pages & DNS Cutover Runbook (`xulang.org` Ecosystem)

All 7 active sites deploy pure static artifacts built by GitHub Actions directly to **Cloudflare Pages** (`$0/month`, unlimited static bandwidth, production on `main`, branch preview on `dev`).

## 1. Cloudflare Pages Projects (Direct Upload)

| Domain | Cloudflare Pages Project | Source Repo | Production Branch | Preview Branch |
| :--- | :--- | :--- | :--- | :--- |
| `xulang.org` | `xulang-org` | `xulang-org/xulang-org` | `main` | `dev` |
| `os.xulang.org` | `xulang-os` | `xulang-org/xuos` | `main` | `dev` |
| `xum.xulang.org` | `xulang-xum` | `xulang-org/xum` | `main` | `dev` |
| `nexus.xulang.org` | `xulang-nexus` | `xulang-org/nexus` | `main` | `dev` |
| `horizon.xulang.org` | `xulang-horizon` | `xulang-org/horizon` | `main` | `dev` |
| `xun.xulang.org` | `xulang-xun` | `xulang-org/xun` | `main` | `dev` |
| `ui.xulang.org` | `xulang-ui` | `xulang-org/xu-ui-design` | `main` | `dev` |

### Required Organization / Repository Secrets
- `CLOUDFLARE_API_TOKEN` (Account: Cloudflare Pages Edit)
- `CLOUDFLARE_ACCOUNT_ID` (`d378786a2e198ade35bef577bc5afaee`)
- Optional: `ECOSYSTEM_DISPATCH_TOKEN` (for subsite `main` deploys to dispatch `subsite-deployed` to `xulang-org/xulang-org`)

## 2. DNS Records Switchover (`xulang.org` Zone)

1. Attach each custom domain to its Cloudflare Pages project (`*.pages.dev` target is provisioned automatically by Cloudflare when adding the custom domain inside Pages).
2. Remove the 4 legacy GitHub Pages `A` records (`185.199.108-111.153`) on `xulang.org` once the `CNAME xulang.org -> xulang-org.pages.dev` (proxied) is provisioned by Cloudflare Pages.
3. Point `os`, `xum`, `nexus`, `horizon`, `xun`, `ui` `CNAME` records to their `<project>.pages.dev` targets (`proxied: true`).
4. Disable GitHub Pages on `xulang-org`, `xuos`, `xum`, `nexus`, `xun`, `xu-ui-design`, and `xu` after confirming HTTP 200 on Cloudflare Pages.

## 3. Edge 301 Redirect Rules (Cloudflare Zone Rules -> Redirect Rules)

Create proxied `AAAA` (`100::`, `proxied: true`) DNS records for `www`, `xu`, `docs`, `play`, `dl`, `pkg` (replace `www` / `xu` CNAMEs), then configure 6 Redirect Rules:

1. `http.host eq "www.xulang.org"` → Dynamic `301`: `concat("https://xulang.org", http.request.uri.path)` (Preserve query string: true)
2. `http.host eq "xu.xulang.org"` → Dynamic `301`: `concat("https://xulang.org", http.request.uri.path)` (Preserve query string: true)
3. `http.host eq "docs.xulang.org"` → Dynamic `301`: `concat("https://xulang.org/docs", http.request.uri.path)` (Preserve query string: true)
4. `http.host eq "play.xulang.org"` → Dynamic `301`: `concat("https://xulang.org/playground", http.request.uri.path)` (Preserve query string: true)
5. `http.host eq "dl.xulang.org"` → Dynamic `301`: `concat("https://xulang.org/download", http.request.uri.path)` (Preserve query string: true)
6. `http.host eq "pkg.xulang.org"` → Dynamic `301`: `concat("https://xulang.org/docs/packages", http.request.uri.path)` (Preserve query string: true)
