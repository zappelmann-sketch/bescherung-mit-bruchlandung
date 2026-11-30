# -*- coding: utf-8 -*-
"""Kostenaufstellung: zählt alle Tokens der Claude-Code-Sitzungen dieses Projekts und rechnet sie zu API-Listenpreisen um.

Aufruf:  python produktion/kosten.py [--abo-name "Claude Max 5x"] [--abo-preis 100] [--waehrung USD]
Quelle:  ~/.claude/projects/e--Projekt-Ship-it-Adventure/**/*.jsonl  (Feld message.usage)
Ausgabe: docs/kosten.json (Projektseite) und abgabe/01-diorama/kosten.md
"""
import json, os, glob, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(os.path.expanduser("~"), ".claude", "projects", "e--Projekt-Ship-it-Adventure")

# API-Listenpreise in USD je 1 Mio. Tokens (Stand Preisreferenz 03.11.2026)
PREISE = {
    "claude-opus-5-5": dict(input=4.00, output=20.00, write_5m=5.00, write_1h=8.00, read=0.20),
    "claude-fable-5-2": dict(input=8.00, output=40.00, write_5m=10.00, write_1h=16.00, read=0.20),
}


def arg(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


abo_name = arg("--abo-name", "")
abo_preis = arg("--abo-preis", 0.0)
waehrung = arg("--waehrung", "USD")

seen = set()
tot = {}
modelle = {}
erste, letzte = None, None
dateien = sorted(glob.glob(os.path.join(PROJ, "**", "*.jsonl"), recursive=True))
for path in dateien:
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            try:
                o = json.loads(line)
            except Exception:
                continue
            m = o.get("message")
            if not isinstance(m, dict) or not m.get("usage"):
                continue
            key = (m.get("id"), o.get("requestId"))
            if key in seen:
                continue
            seen.add(key)
            u = m["usage"]
            model = m.get("model") or "unbekannt"
            t = tot.setdefault(model, dict(input=0, output=0, write_5m=0, write_1h=0, read=0, antworten=0))
            t["antworten"] += 1
            t["input"] += u.get("input_tokens", 0) or 0
            t["output"] += u.get("output_tokens", 0) or 0
            t["read"] += u.get("cache_read_input_tokens", 0) or 0
            cc = u.get("cache_creation") or {}
            w5 = cc.get("ephemeral_5m_input_tokens")
            w1 = cc.get("ephemeral_1h_input_tokens")
            if w5 is None and w1 is None:
                w1 = u.get("cache_creation_input_tokens", 0) or 0   # Claude Code nutzt 1-Stunden-Cache
                w5 = 0
            t["write_5m"] += w5 or 0
            t["write_1h"] += w1 or 0
            ts = o.get("timestamp")
            if ts:
                erste = min(erste, ts) if erste else ts
                letzte = max(letzte, ts) if letzte else ts

def de(x, nachkomma=0):
    return f"{x:,.{nachkomma}f}".replace(",", "X").replace(".", ",").replace("X", ".")


NAMEN = [("input", "Eingabe (ungecacht)"), ("write_5m", "Cache schreiben (5 Min.)"), ("write_1h", "Cache schreiben (1 Std.)"),
         ("read", "Cache lesen"), ("output", "Ausgabe (inkl. Denken)")]
posten, summe_t, summe_k = [], 0, 0.0
for model, t in tot.items():
    pr = PREISE.get(model)
    for k, label in NAMEN:
        n = t[k]
        if n == 0 and k == "write_5m":
            continue
        kosten = n / 1e6 * pr[k] if pr else 0.0
        posten.append(dict(name=f"{label} · {model}", tokens=n, preis=f"{de(pr[k], 2)} $ je 1 Mio." if pr else "–", kosten=round(kosten, 2)))
        summe_t += n
        summe_k += kosten

stand = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
ein_gesamt = sum(t["input"] + t["write_5m"] + t["write_1h"] + t["read"] for t in tot.values()) or 1
cache_anteil = sum(t["read"] for t in tot.values()) / ein_gesamt * 100
anz = sum(t["antworten"] for t in tot.values())
hinweis = (f"Stand {stand}. {anz} Modellantworten aus {len(dateien)} Protokolldatei(en). "
           f"Preise: Anthropic-API-Listenpreise für Claude Opus 5.5 und Claude Fable 5.2. {de(cache_anteil, 1)} % der Eingabe kamen aus dem "
           "Prompt-Cache, der nur einen Bruchteil des normalen Eingabepreises kostet.")
if abo_name:
    hinweis += (f" Tatsächlich bezahlt wurde über das Abo „{abo_name}“ für {abo_preis:.2f} {waehrung} im Monat – "
                f"die API-Rechnung entspricht {summe_k / abo_preis * 100:.0f} % eines vollen Abo-Monats." if abo_preis else "")
daten = dict(stand=stand, posten=posten, summe_tokens=summe_t, summe_kosten=round(summe_k, 2), hinweis=hinweis,
             zeitraum=[erste, letzte], abo=dict(name=abo_name, preis=abo_preis, waehrung=waehrung))
with open(os.path.join(ROOT, "docs", "kosten.json"), "w", encoding="utf-8") as fh:
    json.dump(daten, fh, ensure_ascii=False, indent=2)

md = ["# Kostenaufstellung (Woche 1)", "", hinweis, "", "| Posten | Tokens | Listenpreis | API-Kosten |", "|---|---:|---:|---:|"]
for p in posten:
    md.append(f"| {p['name']} | {de(p['tokens'])} | {p['preis']} | {de(p['kosten'], 2)} $ |")
md.append(f"| **Summe** | **{de(summe_t)}** | | **{de(summe_k, 2)} $** |")
with open(os.path.join(ROOT, "abgabe", "01-diorama", "kosten.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(md) + "\n")
print("\n".join(md))
