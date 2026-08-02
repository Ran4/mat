# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Hämtar veckans extrapriser från willys.se för en given butik.

    uv run erbjudanden.py                      # Älvsjö, alla erbjudanden
    uv run erbjudanden.py --butik Kungens      # sök butik på namn
    uv run erbjudanden.py --sok lax tomat ost  # filtrera på produktnamn
    uv run erbjudanden.py --json               # rådata som JSON

Inget login krävs. API:et svarar med butiksspecifika priser.
"""

import argparse
import json
import sys
import urllib.request
from datetime import date, datetime

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
STORE_URL = "https://www.willys.se/axfood/rest/v1/store"
# OBS: /axfood/rest/v1/search/campaigns/offline ger 404 — prefixet ska bort.
OFFERS_URL = "https://www.willys.se/search/campaigns/offline?q={store}&size=2000"
ALVSJO = "2219"  # Willys Stockholm Älvsjö


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def txt(v):
    """API:et blandar int och str i samma fält — coerca allt till str."""
    return v if isinstance(v, str) else ("" if v is None else str(v))


def find_store(term):
    stores = get(STORE_URL)
    hits = [s for s in stores if term.lower() in txt(s.get("name")).lower()]
    if not hits:
        sys.exit(f"Hittade ingen butik som matchar {term!r} (av {len(stores)} butiker).")
    if len(hits) > 1:
        print("Flera träffar — använder den första:", file=sys.stderr)
        for s in hits[:8]:
            print(f"  {s['storeId']}  {s['name']}", file=sys.stderr)
    return hits[0]["storeId"], hits[0]["name"]


def parse(raw):
    out = []
    for p in raw["results"]:
        promo = (p.get("potentialPromotions") or [{}])[0]
        out.append(
            {
                "namn": txt(p.get("name")),
                "storlek": txt(p.get("displayVolume")),
                "pris": txt(promo.get("cartLabel")) or txt(promo.get("textLabelGenerated")),
                "ord": txt(p.get("price")),
                "spar": txt(promo.get("savePrice")),
                "fran": txt(promo.get("startDate")),  # "DD/MM-ÅÅÅÅ", inte epoch
                "till": txt(promo.get("endDate")),
                "plus": promo.get("campaignType") == "LOYALTY",
            }
        )
    return sorted(out, key=lambda o: o["namn"])


def days_left(endstr):
    """endDate är 'DD/MM-ÅÅÅÅ'. (validUntil är epoch — använd inte den.)"""
    try:
        d = datetime.strptime(endstr, "%d/%m-%Y").date()
    except ValueError:
        return None
    return (d - date.today()).days


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--butik", default=None, help="butiksnamn att söka på (default: Älvsjö)")
    ap.add_argument("--sok", nargs="*", default=[], help="visa bara produkter vars namn matchar")
    ap.add_argument("--plus", action="store_true", help="bara Willys Plus-erbjudanden")
    ap.add_argument("--json", action="store_true", help="skriv rådata som JSON")
    a = ap.parse_args()

    if a.butik:
        store_id, store_name = find_store(a.butik)
    else:
        store_id, store_name = ALVSJO, "Willys Stockholm Älvsjö"

    offers = parse(get(OFFERS_URL.format(store=store_id)))

    if a.sok:
        terms = [t.lower() for t in a.sok]
        offers = [o for o in offers if any(t in o["namn"].lower() for t in terms)]
    if a.plus:
        offers = [o for o in offers if o["plus"]]

    if a.json:
        json.dump(offers, sys.stdout, ensure_ascii=False, indent=2)
        return

    print(f"{store_name} (butik {store_id}) — {len(offers)} erbjudanden\n")
    for o in offers:
        tag = "PLUS" if o["plus"] else "    "
        spar = f"  {o['spar']}" if o["spar"] else ""
        print(f"{tag} {o['namn'][:40]:40} {o['storlek'][:14]:14} {o['pris'][:26]:26} ord {o['ord']:>10}{spar}")

    # Varna om priserna går ut idag — han handlar ofta samma dag.
    expiring = [o for o in offers if days_left(o["till"]) == 0]
    if expiring:
        print(f"\n⚠️  {len(expiring)} av {len(offers)} erbjudanden går ut IDAG ({date.today()}).")


if __name__ == "__main__":
    main()
