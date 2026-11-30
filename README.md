# Datacircle for Hugo

Find the best GTM APIs. We benchmark all the GTM APIs and we put the results on our website. See them on [datacircle.dev](https://datacircle.dev).

This Hugo module puts our results in your pages as tables. The tables come from our open API at https://api.datacircle.dev/v1. You need no key and no account. Hugo calls the API when Hugo builds your site.

| Shortcode | Partial | Call |
| --- | --- | --- |
| `datacircle-best` | `datacircle/best.html` | `GET /apis/{slug}/best` |
| `datacircle-plans` | `datacircle/plans.html` | `GET /plans` |
| `datacircle-provider` | `datacircle/provider.html` | `GET /providers/{slug}` |
| `datacircle-apis` | `datacircle/apis.html` | `GET /apis` |

## Install

You need Hugo 0.141.0 or later.

With Go installed, use a Hugo module. Add the import to `hugo.toml`:

```toml
[module]
  [[module.imports]]
    path = "github.com/waynehamadi/hugo-datacircle"
```

Then get the module:

```bash
hugo mod init github.com/you/your-site   # only if your site is not a module yet
hugo mod get github.com/waynehamadi/hugo-datacircle
```

With no Go, add the module as a theme component:

```bash
git submodule add https://github.com/waynehamadi/hugo-datacircle.git themes/hugo-datacircle
```

```toml
theme = ["your-theme", "hugo-datacircle"]
```

## Shortcodes

```markdown
{{< datacircle-best api="email-finder" limit="5" >}}

{{< datacircle-plans api="email-finder" sort="price" limit="10" >}}

{{< datacircle-provider "Bright Data" >}}

{{< datacircle-apis >}}
```

- **datacircle-best** shows one API's plans, best first, by our score out of 100. Set `api` to a slug like `email-finder` or a name like `Employee email`. Set `limit` from 1 to 50. Leave `limit` out and you get 10.
- **datacircle-plans** searches every plan. Filter by `api`. Filter by `query` with words from the provider name or the plan name. Sort by `score`, `provider` or `price`. Page with `limit` and `offset`. Set `limit` from 1 to 50.
- **datacircle-provider** shows one provider's rank and best plan on each API. Give the provider's slug, like `bright-data`, or the provider's name.
- **datacircle-apis** shows every API on our sheet, with the best plan for each.

Each table has the class `datacircle`. The caption links to the source page on datacircle.dev. The data is under CC BY 4.0. Keep the link.

## Partials

The partials give you the API's data for your own layouts:

```go-html-template
{{ $best := partial "datacircle/best.html" (dict "api" "email-finder" "limit" 3) }}
<ol>
  {{ range $best.plans }}
    <li><a href="{{ .page }}">{{ .provider }} {{ .plan }}</a>: {{ .score }}/100</li>
  {{ end }}
</ol>
```

- `partial "datacircle/best.html" "email-finder"` gives one API with `plans`, best first. Pass a dict to set `limit` too.
- `partial "datacircle/plans.html" (dict "api" "email-finder" "sort" "price")` gives `total` and `plans`. The dict takes `api`, `query`, `sort`, `limit` and `offset`.
- `partial "datacircle/provider.html" "bright-data"` gives one provider with `apis`. Each API has the provider's `rank` and `plans`.
- `partial "datacircle/apis.html"` gives every API with `slug`, `plans`, `providers` and `best`, the best plan.

Each plan comes with `provider`, `plan`, `rank`, `score` and `perThousand`, the price of 1,000 results in dollars. The `page` field links the plan's page on datacircle.dev. The [spec](https://api.datacircle.dev/v1/openapi.json) lists every field.

## Fresh data

Hugo keeps each API response in a file cache. By default, the cache never expires. To call the API again once a day, add this to `hugo.toml`:

```toml
[caches.getresource]
  maxAge = "24h"
```

## Errors

A failed call stops the build with the API's own words, like `sort must be one of: score, provider, price`. An unknown API or provider stops the build too.

The API takes 60 calls a minute from one address. Hugo makes each call once a build. After a 429, Hugo waits and calls again.

## Links

- Website: https://datacircle.dev
- API: https://api.datacircle.dev/v1
- Spec: https://api.datacircle.dev/v1/openapi.json

MIT License.
