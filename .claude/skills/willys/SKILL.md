---
name: willys
description: Hämtar veckans extrapriser från willys.se för en specifik butik (default Älvsjö, butik 2219). Använd när en meny eller inköpslista ska viktas mot rea, när användaren frågar vad som är på extrapris, eller inför en Willys-handling.
---

# Willys extrapris

Hämta veckans erbjudanden via Willys JSON-API. Inget login, ingen browser, inget Chrome-tillägg.

## Kör

```bash
uv run .claude/skills/willys/scripts/erbjudanden.py                      # Älvsjö, alla ~250
uv run .claude/skills/willys/scripts/erbjudanden.py --sok lax ost tomat  # filtrera på namn
uv run .claude/skills/willys/scripts/erbjudanden.py --plus               # bara Plus-erbjudanden
uv run .claude/skills/willys/scripts/erbjudanden.py --butik Bromma       # annan butik
uv run .claude/skills/willys/scripts/erbjudanden.py --json               # rådata
```

Default är **Willys Stockholm Älvsjö (2219)** — den butik användaren handlar i.

`PLUS` i vänsterkolumnen = kräver Willys Plus. Användaren **har** Plus, så de gäller.

## Tolka resultatet

Full listning är ~250 rader. Läs hela när du planerar en meny — det är där menyn ska förankras — men filtrera med `--sok` när du bara kollar enstaka varor.

- **`pris`** är kampanjpriset (`"2 för 34,00"`, `"39,90/st"`, `"19,90/kg"`). `"Välj & blanda!"` betyder att flerköpet får kombineras fritt inom kampanjen.
- **`ord`** är ordinariepriset — använd det för att bedöma om reans faktiskt är bra.
- **`spar`** kan säga `"Tillfälligt parti"` i stället för ett belopp. Det är fortfarande ett skarpt pris.

## Två saker som lätt blir fel

**Erbjudandena är butiksspecifika.** Älvsjö och Bromma har olika sortiment på rea samma vecka. Kör alltid mot rätt butiks-id — anta inte rikspriser.

**De flesta erbjudanden går ut söndag kväll.** Scriptet varnar när något går ut samma dag. Användaren handlar ofta samma dag som menyn görs, så kolla när han tänker åka: går han imorgon i stället är hela listan ogiltig.

## Om API:et (för felsökning)

```
GET https://www.willys.se/axfood/rest/v1/store            → 255 butiker, {storeId, name, address}
GET https://www.willys.se/search/campaigns/offline?q=<storeId>&size=2000
```

Fällor:
- `/axfood/rest/v1/search/campaigns/offline` ger **404** — rätt väg är `/search/campaigns/offline` utan `/axfood/rest/v1`-prefixet.
- `endDate`/`startDate` är strängar i formatet `DD/MM-ÅÅÅÅ`. `validUntil` i samma objekt är epoch — blanda inte ihop dem.
- Fält blandar `int` och `str` godtyckligt → coerca innan du slicear.
- `googleAnalyticsCategory` är tomt. Ingen kategoriindelning finns i svaret; sortera själv.
- `/sortiment/<kategori>`-sidorna är SSG och renderar produkterna klient-sida, så curl + `__NEXT_DATA__` ger noll produkter. Skrapa inte dem — använd API:et.
