# /// script
# requires-python = ">=3.11"
# dependencies = ["gkeepapi>=0.16", "gpsoauth>=1.1", "keyring"]
# ///
"""Lägg en inköpslista som ett nytt Google Keep-kort med kryssrutor.

    uv run scripts/keep_lista.py login                            # en gång: cookie -> master token i keyring
    uv run scripts/keep_lista.py 2026-v40/inkopslista.md --dry-run   # visa vad som skickas
    uv run scripts/keep_lista.py 2026-v40/inkopslista.md             # skapa kortet

Officiella Keep-API:t är bara för Workspace-domäner, så det här går via gkeepapi
(inofficiellt, samma API som Android-appen) med en master token i systemets keyring.
"""

import argparse
import getpass
import re
import secrets
import sys
from pathlib import Path

import keyring

EMAIL = "rasmus.ansin@gmail.com"
SHARE_WITH = "liselott.ekemar@gmail.com"  # varje nytt matkort delas, se CLAUDE.md
TOKEN_SERVICE = "google-keep-token"
DEVICE_SERVICE = "google-keep-device"


def login(email: str) -> None:
    import gpsoauth

    print(
        "1. Öppna https://accounts.google.com/EmbeddedSetup och logga in som", email,
        "\n2. Klicka 'I agree'. Sidan snurrar sedan för evigt – det är MENINGEN, cookien är redan satt"
        "\n3. DevTools (F12) → Application → Cookies → accounts.google.com → kopiera värdet på 'oauth_token'"
        "\n   (börjar med oauth2_4/ och gäller bara några minuter)\n"
    )
    if sys.stdin.isatty():
        oauth_token = getpass.getpass("oauth_token (syns inte när du klistrar): ").strip()
    else:
        oauth_token = sys.stdin.read().strip()
    android_id = secrets.token_hex(8)
    resp = gpsoauth.exchange_token(email, oauth_token, android_id)
    master_token = resp.get("Token")
    if not master_token:
        sys.exit(f"Fick ingen token. Google svarade: {resp.get('Error', resp)}")
    keyring.set_password(TOKEN_SERVICE, email, master_token)
    keyring.set_password(DEVICE_SERVICE, email, android_id)
    print(f"Klart – master token sparad i keyring ({TOKEN_SERVICE} / {email}).")


def parse(path: Path) -> tuple[str, list[str]]:
    """Titel + rader för Keep: rubrikerna (### …) och bara själva varorna.

    En varurad blir allt före första ' – ', utan fetstil och parenteser. Kursiva rader
    (*…*) är kommentarer och rader som börjar med gemen är radbrytningar av raden ovanför.
    Avsnitt utan varor (t.ex. Kött – *(inget)*) hoppas över.
    """
    title = None
    sections: list[tuple[str, list[str]]] = []
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if line.startswith("# ") and title is None:
            title = line[2:].strip()
        elif line.startswith("### "):
            sections.append((line, []))
        elif not sections:
            continue
        elif line == "---":
            break
        elif not line or line[0].islower() or line.startswith("–"):
            continue
        elif line.startswith("*") and not line.startswith("**"):
            continue
        else:
            item = line.split(" ← ")[0].replace("**", "")
            item = re.sub(r"\s*\*?\([^()]*\)\*?", "", item)
            item = item.split(" – ")[0]
            item = re.sub(r"\s+", " ", item).strip(" ,–")
            if item:
                sections[-1][1].append(item)
    lines = [l for head, items in sections if items for l in (head, *items)]
    return title or path.parent.name, lines


def create(path: Path, email: str, dry_run: bool, force: bool) -> None:
    title, lines = parse(path)
    print(f"{title}  ({len(lines)} rader)")
    for l in lines:
        print(("" if l.startswith("###") else "  ☐ ") + l)
    if dry_run:
        return

    import gkeepapi

    master_token = keyring.get_password(TOKEN_SERVICE, email)
    if not master_token:
        sys.exit("Ingen master token i keyring – kör först: uv run scripts/keep_lista.py login")
    device_id = keyring.get_password(DEVICE_SERVICE, email)

    keep = gkeepapi.Keep()
    keep.authenticate(email, master_token, device_id=device_id)
    existing = [n for n in keep.all() if n.title == title and not n.trashed]
    if existing and not force:
        sys.exit(f"Det finns redan ett kort som heter '{title}'. Kör med --force för att skapa ett till.")

    # Keep visar korten efter `sort` (högst överst), inte efter datum. gkeepapi ger nya kort ett
    # slumpvärde (1e9–1e10) som ofta hamnar under de befintliga – lägg det över alla andra.
    top_sort = max((n.sort for n in keep.all() if not n.trashed), default=0)
    note = keep.createList(title, [(l, False) for l in lines])
    note.sort = top_sort + 1
    note.collaborators.add(SHARE_WITH)
    keep.sync()

    # Läs tillbaka från servern i en ny session – en lyckad sync() är inte bevis nog.
    check = gkeepapi.Keep()
    check.authenticate(email, master_token, device_id=device_id)
    remote = check.get(note.id)
    if remote is None or len(remote.items) != len(lines):
        sys.exit(f"Kortet syns inte (eller är ofullständigt) på servern: {note.id}")
    if remote.sort < max(n.sort for n in check.all() if not n.trashed):
        sys.exit(f"Kortet skapades men ligger inte överst i Keep (sort {remote.sort}): {note.id}")
    if SHARE_WITH not in remote.collaborators.all():
        sys.exit(f"Kortet skapades men är inte delat med {SHARE_WITH}: {note.id}")
    print(f"\nSkapat i Google Keep: '{title}', {len(remote.items)} rader med kryssrutor (id {note.id}).")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fil", help="inkopslista.md, eller 'login' för engångsinloggningen")
    ap.add_argument("--email", default=EMAIL)
    ap.add_argument("--dry-run", action="store_true", help="visa raderna, skicka inget")
    ap.add_argument("--force", action="store_true", help="skapa även om ett kort med samma titel finns")
    a = ap.parse_args()
    if a.fil == "login":
        login(a.email)
    else:
        create(Path(a.fil), a.email, a.dry_run, a.force)


if __name__ == "__main__":
    main()
