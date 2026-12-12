# Admin-Bot mit Dashboard: GitHub + Railway

Du brauchst: Discord-Account, GitHub-Account, Railway-Account.
Auf deinem PC muss nichts installiert werden.

## Schritt 1: Bot bei Discord anlegen
1. https://discord.com/developers/applications öffnen > **New Application** > Name eingeben.
2. Links **Bot** > **Reset Token** > Token kopieren und kurz sicher merken. Niemandem zeigen.
3. Auf derselben Seite bei **Privileged Gateway Intents** den **Server Members Intent** einschalten > **Save Changes**.
   Ohne das startet der Bot nicht.

## Schritt 2: Bot auf den Server holen
1. Links **OAuth2** > **URL Generator**.
2. Bei Scopes `bot` und `applications.commands` anhaken.
3. Bei Bot Permissions `Administrator` anhaken.
4. Unten den Link kopieren, im Browser öffnen, Server wählen.
5. In Discord: Servereinstellungen > Rollen > Bot-Rolle ganz nach oben ziehen.

## Schritt 3: Deine User-ID holen
Discord > Einstellungen > Erweitert > **Entwicklermodus** an.
Dann Rechtsklick auf deinen Namen > **ID kopieren**.

## Schritt 4: Dateien auf GitHub laden
1. Auf https://github.com oben rechts **+** > **New repository**.
2. Name z. B. `admin-bot`, **Private** auswählen > **Create repository**.
3. Auf den Link **uploading an existing file** klicken.
4. Diese Dateien reinziehen: `bot.py`, `web.py`, `requirements.txt`, `railway.json`
5. **Commit changes** klicken.

Token und Passwort gehören NIE in eine Datei auf GitHub.

## Schritt 5: Railway einrichten
1. https://railway.com öffnen > mit **GitHub** einloggen.
2. **New Project** > **Deploy from GitHub repo**.
3. Falls dein Repo fehlt: **Configure GitHub App** und Zugriff auf `admin-bot` erlauben.
4. `admin-bot` auswählen. (Der erste Start darf fehlschlagen, die Variablen fehlen noch.)

## Schritt 6: Variablen eintragen
Auf den Dienst klicken > Tab **Variables** > **New Variable**:

| Name | Wert |
|---|---|
| `DISCORD_TOKEN` | Token aus Schritt 1 |
| `OWNER_IDS` | deine ID aus Schritt 3 (mehrere mit Komma) |
| `DASHBOARD_PASSWORD` | eigenes langes Passwort, mindestens 12 Zeichen |

Danach oben auf **Deploy** klicken, um die Änderungen zu übernehmen.

## Schritt 7: Internet-Adresse erzeugen
Dienst > Tab **Settings** > **Networking** > **Generate Domain**.
Falls nach einem Port gefragt wird: `8080`.

## Schritt 8: Testen
1. Tab **Deployments** > neuestes Deployment > Logs. Da muss stehen:
   `Dashboard läuft auf Port ...` und `Online als ...`
2. Die Adresse aus Schritt 7 öffnen und mit deinem Passwort einloggen.
3. In Discord `/` tippen, die Befehle gehen auch weiterhin.

## Wenn etwas nicht klappt
| Problem | Lösung |
|---|---|
| Log: `PrivilegedIntentsRequired` | Schritt 1.3 vergessen |
| Log: `LoginFailure` / `Improper token` | Token neu erzeugen und in Railway ersetzen |
| Log: `Bitte DISCORD_TOKEN und OWNER_IDS...` | Variablen prüfen, neu deployen |
| Log: `Dashboard AUS` | Passwort fehlt oder ist zu kurz |
| Seite zeigt "Application failed to respond" | Bei Networking den Port aus dem Log eintragen |
| Dashboard meldet "Keine Rechte" | Bot-Rolle höher ziehen |

## Später etwas ändern
Datei auf GitHub ändern oder neu hochladen > Railway deployt automatisch neu.
