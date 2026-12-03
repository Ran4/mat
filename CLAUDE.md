Jag behöver hitta på en meny för nästa vecka.
Utöver det behöver jag köpa maten, så jag behöver skapa en inköpslista.
Jag åker till Willys i Älvsjö om 2h för att handla allt.
Antag att inte har något (annat än typ salt, vatten, vitlök...) hemma - jag dubbelcheckar och
tar bort från inköpslistan det jag har hemma när du är klar:

Kolla willys.se för att hitta saker på extrapris. Vi har willys plus.
Du kan använda willys-skillen för att hämta extrapriserna.

**Köp Eldorado endast som sista utväg.** Välj ett annat märke på inköpslistan och i
Willys-varukorgen även om Eldorado är billigare eller på kampanj. Välj Eldorado först när
du har kontrollerat att butiken saknar en motsvarande vara av annat märke, även i annan
förpackningsstorlek.

Godkända maträtter i @matrattor.txt men du får hitta annat, bara det är pescetariskt (el. dyrt kött)
och rätt enkelt att göra.

### Outputstil meny:

*Legend*: R=jag, L=frun. Jag vill ha de enklaste rätterna att tillaga,
och jag vill laga mat tis, tors och sön (min fru är hemma så hon lagar lite svårare mat och oftare).

```
Meny v26
Mån L
Tis R
Ons L
Tor R
Fre L
Lör L
Sön R
```

obs: min fru avskyr kaviar på tub, ha inte med till lunch eller middag

### Outputstil inköpslista:

Sortera enligt hur willys är upplagt, dvs.
lök&potatis->grönsaker&bröd->fisk->kött->såser->mejeri->ost->veg fryst->annat fryst->övriga torrvaror->snacks->läsk->hushåll->fryst frukt

```
Tomater
1 färsk broccoli
...
```

Spara meny och inköpslista som två separata filer, e.g.
2026-v28/meny.md (meny + recept) och 2026-v28/inkopslista.md,
där v28 står för v28 (kolla dagens vecka). Lunch i 2026-v28/lunch_meny.md
(lunchvarorna står med i den gemensamma inkopslista.md).

### Matkort i Google Keep

**Dela varje nytt matkort med Liselott när kortet skapas.** Lägg till
`liselott.ekemar@gmail.com` som medarbetare på kortet. Det gäller bland annat
veckomenyer, lunchmenyer, recept och inköpslistor, oavsett om kortet skapas med
skriptet eller direkt i Keep.

Lägg inköpslistan som ett nytt Keep-kort (rasmus.ansin@gmail.com) med kryssrutor ("show tick
boxes"), med `### Fisk`-rubrikerna kvar och bara varorna:

```bash
uv run scripts/keep_lista.py 2026-vNN/inkopslista.md --dry-run   # kolla raderna först
uv run scripts/keep_lista.py 2026-vNN/inkopslista.md             # skapa kortet
```

- Det officiella Keep-API:t är bara för Workspace-domäner, inte gmail. Skriptet använder
  därför det inofficiella `gkeepapi` (samma API som Android-appen). Ett list-kort i Keep ÄR ett
  kort med kryssrutor, så rubrikerna blir också egna (okryssade) rader.
- **Inloggningen görs en gång** och sparas som master token i systemets keyring
  (`google-keep-token`). Får du "Ingen master token" eller ett auth-fel: kör
  `uv run scripts/keep_lista.py login` i en egen tmux-ruta (prompten är interaktiv och token ska
  inte hamna i konversationen). Användaren öppnar https://accounts.google.com/EmbeddedSetup,
  loggar in, klickar "I agree" och kopierar cookien `oauth_token`
  (DevTools → Application → Cookies). **Sidan snurrar för evigt efter "I agree" – det är
  meningen, cookien är redan satt.** Säg det till användaren i förväg; annars tror hen att det
  hängt sig. Cookien gäller bara några minuter.
  Enklast (det som fungerade första gången): användaren klistrar cookien i chatten, och du kör
  direkt `printf '%s' '<cookien>' | uv run scripts/keep_lista.py login`. Skriptet läser stdin när
  det inte är en terminal. Cookien förbrukas vid bytet, så kopian i chatten blir värdelös.
  Skriv aldrig ut master token.
- **Vad som blir en Keep-rad:** allt på varuraden före första ` – `, utan fetstil och parenteser.
  Skriv alltså det som behövs i butiken *före* tankstrecket (t.ex.
  `Mango, 2 st: 1 mogen + 1 hård – …`), och pris och användning efter. Kursiva rader (`*…*`) och
  radbrytningar (rader som börjar med gemen) hoppar skriptet över, liksom avsnitt utan varor.
- Skriptet vägrar skapa ett andra kort med samma titel (`--force` för att göra det ändå). Det
  läser tillbaka kortet från servern efteråt för att bekräfta att det kom fram.
- **Nya kort ska ALLTID hamna högst upp i Keep** – även kort som inte skapas med
  `keep_lista.py` (t.ex. textkort med recept). Keep sorterar efter kortets dolda `sort`-värde
  (högst överst), inte efter när det skapades, och gkeepapi ger nya kort ett slumpvärde som
  ofta ligger under de befintliga. Kortet hamnar då långt ner och användaren hittar det inte.
  Sätt därför `note.sort = max(n.sort for n in keep.all() if not n.trashed) + 1` innan
  `keep.sync()`, och kontrollera vid tillbakaläsningen att kortet har högst `sort`.
  `keep_lista.py` gör redan detta.
- Keep-token ligger i systemets keyring (D-Bus), som sandboxen stänger ute: skriptet
  måste köras utanför sandboxen, annars blir det `NoKeyringError`.
