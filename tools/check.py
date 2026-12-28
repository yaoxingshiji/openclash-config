"""Validate generated files, node pools and domain routing. No subscription data needed."""
import argparse
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import sleep
from urllib.request import urlopen

from sync import DOMESTIC, MANUAL, MEDIA, OC, OWN, RAW, ROOT, SR, entries, groups, route_pairs, sync


def require(ok, desc):
    if not ok:
        raise ValueError(desc)


def check_groups(ini, sr):
    rows = groups(ini)
    names = {g[0] for g in rows}
    pools = {g[0] for g in rows if g[1] == "url-test" or g[0] == MANUAL}
    require(len(rows) == len(names) == 39 and len(pools) == 11, "group list")
    require(all(g in names | {"DIRECT"} for g, _ in route_pairs(ini)), "undefined route")
    portable = groups((ROOT / "openclash/AutoStart.ini").read_text(encoding="utf-8"))
    phone = dict(l.split(" = ", 1) for l in sr.split("[Proxy Group]")[1].split("[Rule]")[0].splitlines() if " = " in l)
    require(set(phone) == names, "phone groups")
    regex = {}
    for (name, mode, *opts), alt in zip(rows, portable, strict=True):
        if name not in pools:
            expected = "DIRECT" if name == DOMESTIC else MANUAL
            require(alt[2] == "[]" + expected, "startup: " + name)
            require(mode == "select" and opts[0] == "[]DIRECT" and
                    set(opts) == {"[]" + s for s in pools | {"DIRECT", "REJECT"}}, name)
            require(phone[name].endswith("policy-select-name=" + expected), name)
            continue
        require(opts[1] == "[]REJECT", name + " empty guard")
        if name != MANUAL:
            require(opts[2:] == ["https://www.gstatic.com/generate_204", "180,5,100"], name)
            require("interval=600,timeout=5,tolerance=100," in phone[name], name)
        require(phone[name].endswith("policy-regex-filter=" + opts[0]), name)
        regex[name] = re.compile(opts[0])
    for label in ["剩余流量 7GB", "到期时间 2027", "香港 官网", "HK Expired", "JP Traffic 3 GB"]:
        require(not any(p.search(label) for p in regex.values()), label)
    cases = {"香港→日本 01": "日本", "HK2->US01": "美国", "JP ⇒ SG 3": "新加坡",
             "HK → DE": "其他", "JP01": "日本", "台湾 02": "台湾", "KR 03": "韩国",
             "HK→JP→香港": "香港", "新加坡 01": "新加坡", "Tokyo=>Seoul": "韩国"}
    for label, region in cases.items():
        expected = {MANUAL, "所有-自动", region + "-自动"}
        if region in ("香港", "日本", "台湾", "韩国", "新加坡"):
            expected.add("港台日新韩-自动")
            if region != "香港":
                expected.add("台日新韩-自动")
        got = {g for g, p in regex.items() if p.search(label)}
        require(got == expected, (label, got, expected))
    print("39 groups, 15 node labels OK")


def key(url):
    require(url.startswith(RAW), url)
    path = url[len(RAW):].split("?")[0].replace("/refs/heads/", "/")
    require(".." not in path and not path.startswith("/"), path)
    return path


def read_source(url, cache):
    path = key(url)
    if path.startswith(OWN):
        return entries(ROOT / path[len(OWN):])
    if cache:
        return entries(cache / path)
    for attempt in range(3):
        try:
            with urlopen(url, timeout=25) as response:
                body = response.read(8000001)
                require(len(body) < 8000001, url)
                return [s.strip() for s in body.decode("utf-8-sig").splitlines()
                        if s.strip() and not s.lstrip().startswith(("#", ";"))]
        except OSError:
            if attempt == 2:
                raise
            sleep(2 ** attempt)


def build(routes, sources):
    exact, suffix, keywords = {}, {}, {}
    for pos, (g, src) in enumerate(routes):
        data = [src[2:]] if src.startswith("[]") else sources[src]
        for rule in data:
            if src.endswith("_Domain.list"):
                kind = "DOMAIN-SUFFIX" if rule.startswith(".") else "DOMAIN"
                domain = rule.lstrip(".")
            else:
                parts = rule.split(",")
                kind = parts[0]
                if kind not in ("DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"):
                    continue
                domain = parts[1]
            table = {"DOMAIN": exact, "DOMAIN-SUFFIX": suffix, "DOMAIN-KEYWORD": keywords}[kind]
            table.setdefault(domain.lower(), (pos, g))

    def match(host):
        candidates = [value for word, value in keywords.items() if word in host]
        if host in exact:
            candidates.append(exact[host])
        while True:
            if host in suffix:
                candidates.append(suffix[host])
            if "." not in host:
                break
            host = host.split(".", 1)[1]
        return min(candidates, default=(len(routes), None))[1]
    return set(exact) | set(suffix), match


def check_routes(ini, sr, cache):
    oc = route_pairs(ini)
    phone = []
    for line in sr.split("[Rule]")[1].strip().splitlines():
        rule, group = line.rsplit(",", 1)
        if rule.startswith(("RULE-SET,", "DOMAIN-SET,")):
            src = rule.split(",", 1)[1]
            require("/rule/Clash/" not in src, src)
        else:
            src = "[]" + rule
        phone.append((group, src))
    for client in [oc, phone]:
        require([s for _, s in client[-2:]] == ["[]GEOIP,CN", "[]FINAL"], "tail")
        require(len({(g, src) for g, src in client}) == len(client), "duplicate source")
    require(sum(s.endswith("_Domain.list") for _, s in phone) == 2, "missing domain supplements")
    urls = sorted({s for _, s in oc + phone if not s.startswith("[]")})
    with ThreadPoolExecutor(5) as executor:
        data = dict(zip(urls, executor.map(lambda url: read_source(url, cache), urls)))
    for url, lines in data.items():
        require(lines and not lines[0].startswith(("<", "404", "{")), url)
        if not url.endswith("_Domain.list"):
            require(any(l.startswith(("IP-", "DOMAIN")) for l in lines), url)
    left, a = build(oc, data)
    right, b = build(phone, data)
    probes = {
        "DIRECT": "nas.home.arpa nas.lan",
        "美国-自动": (
            "toslc.thinkorswim.com "
+            "thinkorswim-desktop1.schwab.com "
            "update-thinkorswim-desktop1.schwab.com "
            "thinkorswim-desktop2.schwab.com "
            "update-thinkorswim-desktop2.schwab.com "
            "thinkorswim-desktop1-b.tos-prd.prd.gcp.schwabcloud.com "
            "thinkorswim-desktop2-b.tos-prd.prd.gcp.schwabcloud.com "
            "thinkorswim-desktop3-b.tos-prd.prd.gcp.schwabcloud.com "
        ),
        "✨ ChatGPT": "chatgpt.com ws.chatgpt.com files.oaiusercontent.com api.openai.com cdn.workos.com chatgpt.livekit.cloud",
        "✨ Claude": "claude.ai api.anthropic.com",
        "✨ Gemini": "gemini.google.com aistudio.google.com",
        "✨ Copilot": "copilot.microsoft.com",
        "✨ AI": "grok.com x.ai",
        "🎞️ YouTube": "www.youtube.com i.ytimg.com r1.googlevideo.com",
        "🎥 Netflix": "fast.com netflix.com test.nflxvideo.net",
        "📺 Disney": "disneyplus.com bamgrid.com",
        "🎬 HBO": "max.com hbomax.com",
        "🌳 Amazon": "demo.s3.us-west-2.amazonaws.com demo.execute-api.us-east-1.amazonaws.com demo.execute-api.ap-southeast-1.amazonaws.com",
        "🐟 漏网之鱼": "example.akadns.net",
        "🍎 Apple": "push-apple.com.akadns.net www-cdn.icloud.com.akadns.net",
        "🔍 Google": "www.google.com crashlytics.com",
        "🪂 TikTok": "isnssdk.com www.tiktok.com",
        "➡️ 国内": "example.snssdk.com weixin.qq.com",
        "🌍 国外": "ip.sb ipinfo.io test-ipv6.com",
        "👌 虚拟币": "bybit-exchange.github.io",
        "📘 GitHub": "github.com",
    }
    for group, hosts in probes.items():
        for host in hosts.split():
            require(a(host) == b(host) == group, (host, a(host), b(host), group))
    for host in ("cookielaw.org", "onetrust.com", "js-agent.newrelic.com"):
        for match in (a, b):
            require(match(host) not in ("🎥 Netflix", "🎬 HBO", "📺 Disney"), host)
    differences = [(h, a(h), b(h)) for h in sorted(left | right) if a(h) != b(h)]
    require(not differences, f"Domain drift: {differences[:10]}")
    print(f"{len(urls)} rule sources, {len(left | right)} domain samples and "
          f"{sum(len(s.split()) for s in probes.values()) + 3} targeted tests OK")


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--online", action="store_true", help="fetch upstream lists")
    mode.add_argument("--cache", type=Path, help="raw GitHub owner/repo/ref/path mirror")
    args = parser.parse_args()
    sync(check=True)
    ini, sr = (p.read_text(encoding="utf-8") for p in (OC, SR))
    check_groups(ini, sr)
    for name in MEDIA:
        rules = entries(ROOT / f"rules/media/{name}.list")
        require(len(rules) == len(set(rules)) > 0, name)
        for row in rules:
            require(row.startswith(("DOMAIN,", "DOMAIN-SUFFIX,")) and
                    not row.endswith("amazonaws.com") and row.split(",")[1] not in ("cookielaw.org", "onetrust.com"), row)
    if args.online or args.cache:
        check_routes(ini, sr, args.cache)


if __name__ == "__main__":
    main()
