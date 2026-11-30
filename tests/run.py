"""Builds the test site (tests/site) with the module, as a site that imports it does.

  python3 tests/run.py <hugo>          on the stand-in API (stub.py): every table, partial and failure
  python3 tests/run.py <hugo> --live   on api.datacircle.dev/v1

The site imports github.com/waynehamadi/hugo-datacircle; HUGO_MODULE_REPLACEMENTS points it at this folder.
"""
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HUGO = str(Path(sys.argv[1]).resolve())
LIVE = "--live" in sys.argv
failed = []


def check(what, ok):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        failed.append(what)


def build(work, content=None, env=None, config=None):
    args = [HUGO, "--source", str(HERE / "site"), "--destination", str(work / "public"), "--cacheDir", str(work / "cache")]
    if config:
        args += ["--config", config]
    if content:
        args += ["--contentDir", str(content)]
    return subprocess.run(args, capture_output=True, text=True, env={**os.environ, **(env or {})}, timeout=180)


def tables(html):
    return re.findall(r"<table class=\"datacircle\">.*?</table>", html, re.S)


def text(html, id):
    found = re.search(rf'<p id="{id}">(.*?)</p>', html, re.S)
    return found[1] if found else ""


def main():
    os.environ["HUGO_MODULE_REPLACEMENTS"] = f"github.com/waynehamadi/hugo-datacircle -> {ROOT}"
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        stub = None
        if not LIVE:
            with socket.socket() as s:
                s.bind(("127.0.0.1", 0))
                port = s.getsockname()[1]
            stub = subprocess.Popen([sys.executable, str(HERE / "stub.py"), str(port), str(work / "calls.log")])
            for _ in range(50):
                try:
                    socket.create_connection(("127.0.0.1", port), 0.2).close()
                    break
                except OSError:
                    time.sleep(0.1)
            os.environ["HUGO_PARAMS_DATACIRCLE_API"] = f"http://127.0.0.1:{port}/v1"
        try:
            run(work)
        finally:
            if stub:
                stub.kill()
    print(f"{len(failed)} failed" if failed else "all passed")
    sys.exit(1 if failed else 0)


def run(work):
    done = build(work)
    check("the site builds" + ("" if done.returncode == 0 else ": " + (done.stderr + done.stdout)[-2000:]), done.returncode == 0)
    if done.returncode:
        return
    home = (work / "public" / "index.html").read_text()
    page = (work / "public" / "tables" / "index.html").read_text()
    found = tables(page)
    check("six tables", len(found) == 6)
    check("each table credits datacircle.dev with a link",
          all(re.search(r'<caption>.*<a href="https://datacircle\.dev[^"]*">Datacircle</a>\.</caption>', t) for t in found))
    links = [href for t in found for href in re.findall(r'href="([^"]+)"', t)]
    check("every link goes to datacircle.dev" + "".join(f" {h}" for h in links if not h.startswith("https://datacircle.dev")),
          all(href.startswith("https://datacircle.dev") for href in links))
    if LIVE:
        apis = text(home, "apis")
        check("apis.html: every API (over 50)", int(apis.split()[0]) > 50 and "email-finder" in apis)
        best = text(home, "best")
        check("best.html by name: three plans best first, each scored",
              best.startswith("Employee email https://datacircle.dev/best-email-finder-api 1 ")
              and re.fullmatch(r".*?(\d+ [^;]+ \d+(\.\d+)?;){3}", best) is not None)
        check("best.html by slug: ten plans when no limit", text(home, "best-slug") == "email-finder 10")
        plans = text(home, "plans").split(";")
        prices = [float(p.split()[-1]) for p in plans if p.strip()]
        check("plans.html by price: three, cheapest first", len(prices) == 3 and prices == sorted(prices))
        check("provider.html by name: Bright Data on its APIs", text(home, "provider").startswith("Bright Data linkedin-profile "))
        check("the best table: three rows", found[0].count("<tr>") == 4)
        check("the apis table: a row each", found[5].count("<tr>") > 50)
        print(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", found[0]))[:400])
        return
    check("apis.html", text(home, "apis") == "5 linkedin-profile Reverse Contact;people-enrichment LeadOcean;similar-people Reverse Contact;kuaishou-profile ;email-finder GetProspect;")
    check("best.html by name", text(home, "best") == "Employee email https://datacircle.dev/best-email-finder-api 1 GetProspect 84.1;2 GetProspect 82.2;3 WizLeads 78.2;")
    check("best.html by slug", text(home, "best-slug") == "email-finder 3")
    check("plans.html", text(home, "plans") == "5456 A-Leads 0;A-Leads 0;AeroLeads 0;")
    check("provider.html by name", text(home, "provider") == "Bright Data linkedin-profile 87;linkedin-people-search ;website-contacts ;")
    calls = (work / "calls.log").read_text().split()
    check("the calls sent", {"/v1/apis", "/v1/apis/email-finder/best?limit=3", "/v1/apis/email-finder/best",
                             "/v1/plans?api=email-finder&limit=3&sort=price", "/v1/plans?query=bright+data",
                             "/v1/providers/bright-data"} == set(calls))
    check("each call once a build", len(calls) == len(set(calls)))
    check("the best table", "The best Employee email APIs." in found[0] and "<td>Growth 50k</td>" in found[0]
          and "<td>84.1</td>" in found[0] and "<td>$7.98</td>" in found[0] and found[0] == found[1])
    check("the plans table by price", "Employee email API plans, cheapest first." in found[2]
          and 'href="https://datacircle.dev/email-finder-api-pricing"' in found[2] and "<td>$0</td>" in found[2]
          and "<td>–</td>" in found[2] and "<th>API</th>" not in found[2])
    check("the plans table by words: an API column", "API plans, best first." in found[3] and "<th>API</th>" in found[3]
          and "<td>Employee profile</td>" in found[3])
    check("the provider table: its best scored plan", "Bright Data on every API it sells." in found[4]
          and "Pay as you go</a></td>" in found[4] and "<td>87</td>" in found[4])
    check("the apis table", "<td>4554</td>" in found[5] and "GetProspect Growth 50k</a>" in found[5] and "<td>$0.0166</td>" in found[5]
          and re.search(r"Kuaishou profile</a></td>\s*<td>2</td>\s*<td>1</td>\s*<td>–</td>\s*<td>–</td>\s*<td>–</td>", found[5]) is not None)

    before = len((work / "calls.log").read_text().split())
    done = build(work)
    check("a second build calls nothing: the file cache", done.returncode == 0 and len((work / "calls.log").read_text().split()) == before)
    time.sleep(1.2)
    done = build(work, config="hugo.toml,../maxage.toml")
    check("past caches.getresource.maxAge, a build calls again",
          done.returncode == 0 and len((work / "calls.log").read_text().split()) == 2 * before)

    done = build(work, HERE / "retry")
    retried = (work / "calls.log").read_text().split().count("/v1/providers/busy-data")
    check("a 429 is called again", done.returncode == 0 and retried == 2
          and "Busy Data on every API it sells." in (work / "public" / "page" / "index.html").read_text())
    for case, words, env in [
        ("unknown-api", 'Datacircle: no API has the slug or name "Lead magnets". Its slugs: linkedin-profile, people-enrichment, similar-people, kuaishou-profile, email-finder', None),
        ("bad-sort", "plans?api=email-finder&sort=cheapest answered: sort must be one of: score, provider, price", None),
        ("unknown-provider", "providers/nobody-data answered 404: no provider has the slug nobody-data", None),
        ("broken", "providers/broken-data failed: ", {"HUGO_TIMEOUT": "3s"}),
        ("no-api", "datacircle-best needs an API's slug or name", None),
        ("no-provider", "datacircle-provider needs a provider's slug or name", None),
    ]:
        done = build(work, HERE / "errors" / case, env)
        errors = [line for line in done.stderr.splitlines() if line.startswith("ERROR") and not line.startswith("ERROR error building site")]
        check(f"{case} stops the build with one error: {words}" + ("" if len(errors) == 1 and words in errors[0] else ": " + done.stderr[-600:]),
              done.returncode != 0 and len(errors) == 1 and words in errors[0])
    done = build(work, HERE / "errors" / "unknown-provider", {"HUGO_PARAMS_DATACIRCLE_API": "http://127.0.0.1:9/v1"})
    check("an API that's down stops the build", done.returncode != 0 and "Datacircle: http://127.0.0.1:9/v1/" in done.stderr
          and "connection refused" in done.stderr)


main()
