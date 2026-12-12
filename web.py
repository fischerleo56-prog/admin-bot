"""Web-Dashboard für den Admin-Bot (läuft im selben Prozess wie der Bot)."""
import hashlib
import hmac
import os
import secrets
import time
from datetime import timedelta
from html import escape

import discord
from aiohttp import web

PASSWORT = os.getenv("DASHBOARD_PASSWORD", "")
SCHLUESSEL = secrets.token_bytes(32)  # nach einem Neustart neu einloggen
DAUER = 8 * 3600
FEHLVERSUCHE: list[float] = []

STATUS = {"online": "Online", "idle": "Abwesend", "dnd": "Nicht stören", "invisible": "Offline (unsichtbar)"}

CSS = """
*{box-sizing:border-box}body{margin:0;background:#14161a;color:#e8e6e3;font:15px/1.5 system-ui,sans-serif}
main{max-width:960px;margin:auto;padding:16px}a{color:#8ab4ff}
h1{font-size:24px}h2{font-size:17px;margin:0 0 10px}
.box{background:#1d2026;border:1px solid #2c313a;border-radius:10px;padding:16px;margin-bottom:16px}
form{display:flex;flex-wrap:wrap;gap:8px;margin:0;padding:12px 0;border-top:1px solid #2c313a}
input,select,button{font:inherit;color:inherit;background:#14161a;border:1px solid #39404c;border-radius:7px;padding:8px 10px;max-width:100%}
input,select{flex:1 1 160px;min-width:0}button{cursor:pointer;background:#3a5bd9;border-color:#3a5bd9}
button.rot{background:#a33a3a;border-color:#a33a3a}
.info{border-color:#3a5bd9}
"""


def seite(inhalt: str) -> web.Response:
    html = (f'<!doctype html><html lang="de"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Bot-Dashboard</title><style>{CSS}</style></head><body><main>{inhalt}</main></body></html>')
    return web.Response(text=html, content_type="text/html")


def signatur(text: str) -> str:
    return hmac.new(SCHLUESSEL, text.encode(), hashlib.sha256).hexdigest()


def sitzung(request: web.Request) -> str | None:
    wert = request.cookies.get("sitzung", "")
    ablauf, _, sig = wert.partition(".")
    if ablauf.isdigit() and hmac.compare_digest(sig.encode(), signatur(ablauf).encode()) and int(ablauf) > time.time():
        return wert
    return None


# ---------- Login ----------
async def login_seite(request, meldung=""):
    return seite(f'<div class="box"><h1>Bot-Dashboard</h1><p>{meldung}</p>'
                 '<form method="post" action="/login"><input type="password" name="passwort" '
                 'placeholder="Passwort" required><button>Einloggen</button></form></div>')


async def login(request: web.Request):
    jetzt = time.time()
    FEHLVERSUCHE[:] = [t for t in FEHLVERSUCHE if jetzt - t < 300]
    if len(FEHLVERSUCHE) >= 8:
        return await login_seite(request, "Zu viele Versuche. Warte 5 Minuten.")
    daten = await request.post()
    if not hmac.compare_digest(str(daten.get("passwort", "")).encode(), PASSWORT.encode()):
        FEHLVERSUCHE.append(jetzt)
        return await login_seite(request, "Falsches Passwort.")
    ablauf = str(int(jetzt) + DAUER)
    antwort = web.HTTPSeeOther("/")
    antwort.set_cookie("sitzung", f"{ablauf}.{signatur(ablauf)}", max_age=DAUER, httponly=True,
                       samesite="Strict", secure=bool(os.getenv("RAILWAY_ENVIRONMENT_NAME")))
    raise antwort


# ---------- Seiten ----------
async def start(request: web.Request):
    if not sitzung(request):
        return await login_seite(request)
    bot = request.app["bot"]
    liste = "".join(f'<p><a href="/server/{g.id}">{escape(g.name)}</a> ({g.member_count} Mitglieder)</p>'
                    for g in bot.guilds) or "<p>Der Bot ist noch auf keinem Server.</p>"
    optionen = "".join(
        f'<option value="{wert}"{" selected" if bot.wunsch_status.value == wert else ""}>{titel}</option>'
        for wert, titel in STATUS.items())
    status_box = ('<div class="box"><h2>So wird der Bot angezeigt</h2><form method="post" action="/status">'
                  f'<input type="hidden" name="csrf" value="{signatur(sitzung(request))}">'
                  f'<select name="status">{optionen}</select><button>Speichern</button></form></div>')
    return seite(f'<h1>Deine Server</h1><div class="box">{liste}</div>{status_box}')


async def status_setzen(request: web.Request):
    s = sitzung(request)
    daten = await request.post()
    if not s or not hmac.compare_digest(str(daten.get("csrf", "")).encode(), signatur(s).encode()):
        raise web.HTTPSeeOther("/")
    wert = str(daten.get("status", ""))
    if wert in STATUS:
        bot = request.app["bot"]
        bot.wunsch_status = discord.Status(wert)
        await bot.change_presence(status=bot.wunsch_status)
    raise web.HTTPSeeOther("/")


def auswahl(name, objekte, titel):
    optionen = "".join(f'<option value="{o.id}">{escape(str(o))}</option>' for o in objekte)
    return f'<select name="{name}" required><option value="">{titel}</option>{optionen}</select>'


async def server(request: web.Request):
    s = sitzung(request)
    if not s:
        raise web.HTTPSeeOther("/")
    g = request.app["bot"].get_guild(int(request.match_info["gid"]))
    if not g:
        raise web.HTTPNotFound(text="Server nicht gefunden")

    token = f'<input type="hidden" name="csrf" value="{signatur(s)}">'

    def form(aktion, felder, knopf, rot=False):
        frage = ' onsubmit="return confirm(\'Wirklich ausführen?\')"' if rot else ""
        klasse = ' class="rot"' if rot else ""
        return (f'<form method="post" action="/server/{g.id}"{frage}>{token}'
                f'<input type="hidden" name="a" value="{aktion}">{felder}<button{klasse}>{knopf}</button></form>')

    mitglied = auswahl("mitglied", sorted(g.members, key=lambda m: str(m).lower()), "Mitglied wählen")
    rollen = auswahl("rolle", [r for r in g.roles if not r.is_default() and not r.managed], "Rolle wählen")
    texte = auswahl("kanal", g.text_channels, "Textkanal wählen")
    alle = auswahl("kanal", g.channels, "Kanal wählen")
    name = '<input name="text" placeholder="Name" maxlength="90" required>'
    zahl = '<input name="zahl" type="number" min="0" placeholder="{}" required>'
    meldung = request.query.get("m", "")
    hinweis = f'<div class="box info">{escape(meldung)}</div>' if meldung else ""

    return seite(
        f'<p><a href="/">&larr; Alle Server</a></p><h1>{escape(g.name)}</h1>{hinweis}'
        '<div class="box"><h2>Mitglieder</h2>'
        + form("kick", mitglied, "Kicken", True)
        + form("ban", mitglied, "Bannen", True)
        + form("timeout", mitglied + zahl.format("Minuten (0 = aufheben)"), "Timeout")
        + form("nick", mitglied + name, "Nickname ändern")
        + form("rolle_geben", mitglied + rollen, "Rolle geben")
        + form("rolle_nehmen", mitglied + rollen, "Rolle nehmen")
        + form("unban", '<input name="text" inputmode="numeric" placeholder="User-ID" required>', "Entbannen")
        + '</div><div class="box"><h2>Kanäle</h2>'
        + form("text_neu", name, "Textkanal erstellen")
        + form("voice_neu", name, "Sprachkanal erstellen")
        + form("sagen", texte + '<input name="text" placeholder="Nachricht" maxlength="2000" required>', "Senden")
        + form("sperren", texte, "Sperren")
        + form("entsperren", texte, "Entsperren")
        + form("slowmode", texte + zahl.format("Sekunden"), "Slowmode setzen")
        + form("clear", texte + zahl.format("Anzahl (max. 100)"), "Nachrichten löschen", True)
        + form("kanal_weg", alle, "Kanal löschen", True)
        + '</div><div class="box"><h2>Rollen und Server</h2>'
        + form("rolle_neu", name, "Rolle erstellen")
        + form("rolle_weg", rollen, "Rolle löschen", True)
        + form("servername", name, "Server umbenennen")
        + "</div>")


# ---------- Aktionen ----------
async def ausfuehren(g: discord.Guild, d) -> str:
    a = d.get("a")
    text = str(d.get("text", "")).strip()
    zahl = int(d.get("zahl") or 0)
    kanal = g.get_channel(int(d.get("kanal") or 0))
    rolle = g.get_role(int(d.get("rolle") or 0))
    m = g.get_member(int(d.get("mitglied") or 0))

    if a == "kick":
        await m.kick(reason="Dashboard")
    elif a == "ban":
        await m.ban(reason="Dashboard")
    elif a == "unban":
        await g.unban(discord.Object(id=int(text)))
    elif a == "timeout":
        await m.timeout(timedelta(minutes=min(zahl, 40320)) if zahl > 0 else None)
    elif a == "nick":
        await m.edit(nick=text[:32])
    elif a == "rolle_geben":
        await m.add_roles(rolle)
    elif a == "rolle_nehmen":
        await m.remove_roles(rolle)
    elif a == "rolle_neu":
        await g.create_role(name=text)
    elif a == "rolle_weg":
        await rolle.delete()
    elif a == "text_neu":
        await g.create_text_channel(text)
    elif a == "voice_neu":
        await g.create_voice_channel(text)
    elif a == "sagen":
        await kanal.send(text)
    elif a in ("sperren", "entsperren"):
        regeln = kanal.overwrites_for(g.default_role)
        regeln.send_messages = False if a == "sperren" else None
        await kanal.set_permissions(g.default_role, overwrite=regeln)
    elif a == "slowmode":
        await kanal.edit(slowmode_delay=max(0, min(zahl, 21600)))
    elif a == "clear":
        weg = await kanal.purge(limit=max(1, min(zahl, 100)))
        return f"{len(weg)} Nachrichten gelöscht."
    elif a == "kanal_weg":
        await kanal.delete()
    elif a == "servername":
        await g.edit(name=text)
    else:
        return "Unbekannte Aktion."
    return "Erledigt."


async def aktion(request: web.Request):
    s = sitzung(request)
    daten = await request.post()
    if not s or not hmac.compare_digest(str(daten.get("csrf", "")).encode(), signatur(s).encode()):
        raise web.HTTPSeeOther("/")
    g = request.app["bot"].get_guild(int(request.match_info["gid"]))
    if not g:
        raise web.HTTPNotFound(text="Server nicht gefunden")
    try:
        meldung = await ausfuehren(g, daten)
    except discord.Forbidden:
        meldung = "Keine Rechte. Zieh die Bot-Rolle weiter nach oben."
    except Exception as e:
        print("Dashboard-Fehler:", repr(e))
        meldung = "Hat nicht geklappt. Eingaben prüfen."
    raise web.HTTPSeeOther(request.rel_url.with_query(m=meldung))


async def starte_web(bot: discord.Client):
    if len(PASSWORT) < 12:
        print("Dashboard AUS: DASHBOARD_PASSWORD fehlt oder hat weniger als 12 Zeichen.")
        return
    app = web.Application()
    app["bot"] = bot
    app.add_routes([
        web.get("/", start),
        web.post("/login", login),
        web.post("/status", status_setzen),
        web.get(r"/server/{gid:\d+}", server),
        web.post(r"/server/{gid:\d+}", aktion),
    ])
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", "8080"))
    await web.TCPSite(runner, "0.0.0.0", port).start()
    print(f"Dashboard läuft auf Port {port}")
