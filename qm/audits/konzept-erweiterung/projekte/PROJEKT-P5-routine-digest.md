# PROJEKT P5 — Routine-/Digest-Fundament + Alltags-Jobs

> Umsetzungsreife Spezifikation · Team qpr-r1r2 · Teammate p5-routine · Stand 2026-05-25
> Status: Entwurf zur Umsetzung. Referenz-Konzept: [alltag-anwendungsfelder.md](../alltag-anwendungsfelder.md),
> [_konzept.md](../_konzept.md).

---

## 1. Mappt auf

| Quelle | Bezug |
|---|---|
| `alltag-anwendungsfelder.md` Feld 6 | **Wöchentlicher QM-Push** aus `today_overview` (Top-1, Aufwand S) |
| `alltag-anwendungsfelder.md` Feld 1 | **Fortbildungs-/Pflichtschulungs-Wächter** aus `training_history` (Top-2, M) |
| `alltag-anwendungsfelder.md` Feld 3 | **Ereignis-Routine + Maßnahmen-Tracking** (Top-3, M) |
| `_konzept.md` Bau-Ebene „Alltag" | „Gemeinsamer Nenner: **ein Routine-/Digest-Fundament** trägt alle drei" |
| `_konzept.md` Priorisierung Rang 3 | „Alltags-Inkremente, die **R1 füttern**" — Digest-Aggregate erzeugen `facts`-Signale |
| Bereits live: **#14 Fristen-Wächter** | `cockpit_service.today_overview()` — wird hier generalisiert, NICHT neu erfunden |

P5 ist bewusst **kein** neues Fachmodul, sondern die **Infrastruktur-Klammer**: ein generalisiertes
Cron-+E-Mail-Digest-Fundament plus drei darauf aufsetzende Alltags-Jobs. Die Felder 2/4/5/7/8 aus
`alltag-anwendungsfelder.md` werden mit demselben Fundament später trivial nachrüstbar (siehe §13).

---

## 2. Ziel & Nutzen

**Problem:** QPR-2026 ist heute ein Stoßbetrieb-Werkzeug (vor der Prüfung gefüllt, danach brach).
Das ist der Bindungs-Killer. Die Daten und Fristen sind da — das System muss sie **proaktiv und
routinemäßig** zurückgeben, statt passiv zu warten.

**Ziel:** Ein verlässlicher, niedrigschwelliger Push-Rhythmus, der den Nutzer ins Tool holt, ohne
dass er es aktiv öffnen muss.

- **Bindung/Frequenz:** Der wöchentliche Montag-Digest etabliert einen festen Touchpoint. „Alles
  grün" schafft Vertrauen; konkrete Zeilen erzeugen Handlungsanlass. Personal-Fortbildung und
  Ereignisse sind kontinuierliche Pflicht-Rhythmen mit echter Prüfungs-/Haftungsrelevanz → hoher
  Wechsel-Widerstand, sobald Personal/Ereignisse eingepflegt sind.
- **Füttert den facts-Graph (R1):** Jeder Job erzeugt nicht nur eine Mail, sondern auch **Signale**,
  die in `facts_service` (z. B. `org_facts`/abgeleitete Werte) einfließen können: „Fortbildungs-Soll
  Betreuungskräfte nicht erfüllt", „N überfällige Maßnahmen", „Risiko-Häufung Sturz". Damit wird der
  Alltag zum Motor, der den Graphen füllt — genau die Wette aus `_konzept.md`.
- **Erzeugt Pflicht-Berichte als Nebenprodukt:** Die monatliche Ereignis-Auswertung ist die im
  QM-Handbuch geforderte CIRS-/Risikoauswertung (QB5.6.3), die sonst niemand macht.

**Nicht-Ziel:** keine Echtzeit-Benachrichtigung, kein Posteingang im Tool, keine zusätzliche
Doku-Pflicht (siehe Risiko §12 „noch eine Doku"-Falle).

---

## 3. Abhängigkeiten

**Vorhanden und tragend (Wiederverwendung, keine Neuentwicklung):**

- `cockpit_service.today_overview(db, org_id, *, now)` — rein lesendes Tages-Aggregat (#14).
- `expiry_reminder_service.run_expiry()` + `scripts/expiry_reminder.py` — **Cron-Muster** (Idempotenz
  über Audit, Org-Schleife, Empfänger-Ermittlung, „delivered or not email_enabled"-Pattern).
- `funnel_service.run_funnel()` + `scripts/email_funnel.py` — **Cron-Muster** mit Opt-out
  (`organizations.lifecycle_opt_out`), Idempotenz über eigene Sent-Tabelle, signiertem
  Unsubscribe-Token (`make_unsubscribe_token`/`verify_unsubscribe_token`), `send_lifecycle`-Versand.
- `email_service` — `send_email`, `send_expiry_digest`, `send_lifecycle` (+ `_WRAP`/`_button`),
  `List-Unsubscribe`-Header, robust ohne SMTP.
- `staff_qualification_check` — kodierte Schwellwerte (`_LEITUNG_MIN_UE=460`, `_BETREUUNG_MIN_UE=160`).
- `StaffMember.training_history` `[{theme,date,hours}]`, `additional_qualifications`
  `[{title,year?,expiry?}]`, `weiterbildung_ue`, `functions`, `employment_date`.
- `Event`/`EventAction` (`due_date`/`done_at`/`result_text`/`severity`/`event_type`/`occurred_at`).
- `audit_service.log(...)` — Idempotenz-Anker; `audit_repository`.
- `settings.email_enabled`, `settings.frontend_base_url`, `settings.secret_key`.

**Keine harte Abhängigkeit, aber Synergie:** `facts_service` (R1) für die Signal-Projektion.
Die Jobs funktionieren ohne R1; die Signal-Schreibung ist additiv und kann nachgezogen werden.

**Migrations-Stand:** zuletzt `0018`. Neue Tabellen → Revision `0019` (siehe §4).

---

## 4. Datenmodell & Migrationen

Zwei neue Tabellen. Beide additiv — keine Bestandstabelle wird verändert.

### 4.1 `digest_subscriptions` — Opt-in/Opt-out je Org und Digest-Typ

Bewusste Abgrenzung zu `lifecycle_opt_out` (Marketing-Funnel): die QM-Digests sind **funktionale,
betriebsrelevante** Mails (Pflicht-Fristen), nicht Werbung. Default = **aktiviert** (opt-out-Modell),
aber pro Digest-Typ einzeln abschaltbar. Empfängerkreis frei wählbar (Default: Inhaber + QMB).

```
digest_subscriptions
  id              PK
  org_id          FK organizations.id ON DELETE CASCADE, indexed
  digest_kind     str(40)   -- 'weekly_overview' | 'training_guard' | 'event_routine_weekly'
                            --   | 'event_routine_monthly' (Auswertung)
  enabled         bool      default true, not null
  weekday         int|null  -- 0=Mo..6=So; nur für wöchentliche; null → Default je Job
  recipients_role str(40)   default 'inhaber,qmb'  -- CSV der Rollen; leer → Fallback Inhaber
  created_at, updated_at  datetime
  UNIQUE (org_id, digest_kind)   -- uq_digest_org_kind
```

> Vereinfachungsoption für MVP: Die Tabelle kann zunächst entfallen, wenn man rein opt-out über ein
> einzelnes Org-Flag `digest_opt_out` (analog `lifecycle_opt_out`) fährt. Empfehlung trotzdem: die
> Tabelle gleich anlegen, weil die Top-3-Jobs **vier verschiedene Rhythmen** haben (1 wöchentlich, 1
> wöchentlich, 2× Ereignis wöchentlich+monatlich) — ein einzelnes Flag wird der Granularität nicht
> gerecht und müsste sofort wieder aufgebohrt werden.

### 4.2 `digest_log` — Versand-Log + Idempotenz-Anker

Idempotenz pro (org, digest_kind, period_key). `period_key` = der Bucket, der nur einmal versendet
werden darf: `2026-W22` (ISO-Woche) bzw. `2026-05` (Monat). Verhindert Doppelversand auch bei
mehrfachem Cron-Lauf pro Tag.

```
digest_log
  id              PK
  org_id          FK organizations.id ON DELETE CASCADE, indexed
  digest_kind     str(40)
  period_key      str(16)   -- 'YYYY-Www' | 'YYYY-MM'
  recipients      str(512)  -- tatsächlich adressierte Empfänger (CSV, Audit/Nachvollzug)
  item_count      int       -- Zeilen im Digest (0 = "alles grün")
  delivered       bool      -- True = SMTP-OK; False = nur geloggt (kein SMTP)
  sent_at         datetime  default utcnow
  UNIQUE (org_id, digest_kind, period_key)  -- uq_digestlog_org_kind_period
```

> Warum eine eigene Tabelle statt nur Audit-Log (wie `expiry_reminder`)? Der Audit-Log ist
> entity-zentriert (`entity_id` = Dok-/Event-ID). Ein Digest hat **kein einzelnes Entity**, sondern
> einen Zeitraum + Org. Eine dedizierte Tabelle mit `UNIQUE`-Constraint ist der saubere, in einer
> DB-Query prüfbare Idempotenz-Anker (Muster identisch zu `email_funnel_sent`). Zusätzlich wird der
> Versand **auch** in den Audit-Log geschrieben (`action="digest.sent"`), damit der Versand-Trail
> einheitlich bleibt.

**Migration `0019_digest_routine.py`** (Muster wie 0018): `create_table` für beide; Indizes auf
`org_id`; beide `UNIQUE`-Constraints. `downgrade()` droppt beide Tabellen. **Kein Backfill** (Opt-in
ist Default-an; bestehende Orgs erhalten den Digest beim nächsten Lauf).

---

## 5. API/Endpunkte

Der Kern ist Cron-getrieben; die API ist minimal (Einstellungen + Unsubscribe + manueller Test).

| Methode | Pfad | Zweck | Auth |
|---|---|---|---|
| `GET` | `/api/digest/settings` | Abos der eigenen Org lesen (alle `digest_kind` mit enabled/weekday/recipients) | inhaber/qmb |
| `PUT` | `/api/digest/settings` | Abos setzen (enabled, weekday, recipients_role je kind) | inhaber/qmb |
| `GET` | `/api/digest/preview?kind=weekly_overview` | Vorschau-Render des nächsten Digests (kein Versand) — für UI + QA | inhaber/qmb |
| `POST` | `/api/digest/send-test?kind=weekly_overview` | Test-Versand an den aufrufenden Nutzer (umgeht Idempotenz, markiert nichts) | inhaber/qmb |
| `GET` | `/api/digest/unsubscribe?token=…&kind=…` | One-Click-Opt-out je Digest-Typ (kein Login, HMAC-Token) | öffentlich (Token) |

**Unsubscribe-Token:** Wiederverwendung von `funnel_service.make_unsubscribe_token(org_id)` /
`verify_unsubscribe_token` — derselbe HMAC-Mechanismus. `kind` wird als Query-Param mitgegeben und
serverseitig validiert; setzt `digest_subscriptions.enabled=False` für genau dieses `kind`. Der
`List-Unsubscribe`-Header der Mail zeigt auf diesen Endpunkt (DSGVO/CAN-SPAM-konform, §12).

> Bewusst **kein** API-Trigger zum scharfen Versand (das macht ausschließlich der Cron) — ein
> öffentlich/intern auslösbarer Massenversand-Endpunkt wäre ein Missbrauchs-/Doppelversand-Risiko.

---

## 6. Services/Kernlogik

### 6.1 Das Fundament: `digest_service` (neu)

Ein einziger generalisierter Service, der den Cron-Tag-Lauf orchestriert. Muster 1:1 aus
`funnel_service.run_funnel` / `expiry_reminder_service.run_expiry` übernommen.

```
digest_service.run_digests(db, *, now=None) -> dict
```

Ablauf je Tageslauf:

1. `today = (now or utcnow()).date()`; `iso_week = today.isocalendar()` → `period_week="YYYY-Www"`;
   `period_month="YYYY-MM"`.
2. Über alle aktiven, nicht-gelöschten Orgs iterieren (Filter wie `funnel_service`).
3. Pro Org und pro registriertem **Job** (siehe Registry unten) prüfen:
   - **Fällig heute?** (Job entscheidet selbst: z. B. „nur montags", „nur am 1. des Monats").
   - **Abo aktiv?** (`digest_subscriptions.enabled` für `digest_kind`; fehlende Zeile = Default-an).
   - **Schon versendet?** (`digest_log` UNIQUE auf (org, kind, period_key)).
4. Job berechnet sein **Aggregat** (rein lesend) → `DigestPayload {kind, period_key, rows[], counts}`.
5. **Leer-Logik:** Wöchentlicher Overview wird auch bei „alles grün" versendet (Vertrauens-Anker,
   Feld 6). Reine Wächter-Jobs (training/event) werden bei 0 Treffern **nicht** versendet (kein Lärm),
   aber im `digest_log` mit `item_count=0` vermerkt, damit sie nicht erneut geprüft werden.
6. Empfänger ermitteln (Rollen aus `recipients_role`, Fallback Inhaber) → `email_service`-Versand.
7. Bei `delivered or not settings.email_enabled`: `digest_log`-Zeile schreiben +
   `audit_service.log(action="digest.sent", payload={kind, period_key, item_count})`. Bei Versandfehler
   **nicht** schreiben → nächster Lauf versucht erneut (Pattern aus `expiry_reminder`).
8. Optional (R1): pro Org `facts_service.set_fact(...)` mit den Kennzahlen (z. B.
   `routine.training_overdue_count`, `routine.actions_overdue_count`).

**Job-Registry** (Liste analog `funnel_service.STEPS`):

```python
@dataclass
class DigestJob:
    kind: str
    due: Callable[[date, DigestSubscription | None], bool]   # ist heute der Versandtag?
    period: Callable[[date], str]                            # "YYYY-Www" | "YYYY-MM"
    build: Callable[[Session, Organization, date], DigestPayload]   # rein lesendes Aggregat
    send_empty: bool                                         # True nur für weekly_overview
```

### 6.2 Job A — Wöchentlicher QM-Push (`weekly_overview`, Feld 6, Aufwand S)

- **due:** `today.weekday() == weekday` (Default Montag = 0).
- **period:** ISO-Woche.
- **build:** ruft **direkt** `cockpit_service.today_overview(db, org_id, now=now)` auf — das ist die
  Generalisierung von #14, keine neue Aggregationslogik. Reichert um die Wächter-Zeilen an (siehe
  6.3/6.4), sodass die eine Montag-Mail „3 Dinge: 1 Dokument läuft ab, 1 Maßnahme überfällig, 2
  Fortbildungen fällig" enthält — der Overview ist der **Träger/Container** der anderen Jobs.
- **send_empty:** True → „alles grün"-Mail.
- **email:** neue Vorlage `email_service.send_weekly_digest(...)` (Abschnitte: Dokumente, Maßnahmen,
  Fortbildungen; bei leer ein ruhiger Grün-Block). Basiert auf `_WRAP`/`_button`/`List-Unsubscribe`.

### 6.3 Job B — Fortbildungs-/Pflichtschulungs-Wächter (`training_guard`, Feld 1, Aufwand M)

Neue Aggregationslogik in `digest_service` (oder ausgelagert nach `training_guard_service`), die über
aktive `StaffMember` läuft. **Regeln** (Schwellwerte aus `staff_qualification_check` wiederverwenden):

1. **Jahres-Soll Betreuungskräfte (§ 53b):** Summe `training_history[].hours` mit `date` im laufenden
   Kalenderjahr < Pflichtstunden → „Frau X braucht dieses Jahr noch N UE". (Pflichtstundenwert
   fachlich noch zu schärfen — laut `alltag-anwendungsfelder.md` Feld 1; als Konstante
   `_BETREUUNG_JAHRES_UE` kapseln, Default 16, kommentiert „fachlich zu bestätigen".)
2. **Ablaufende Zusatzqualifikationen:** `additional_qualifications[].expiry` innerhalb 6 Wochen
   (Fenster `_QUALI_WARN_DAYS=42`, analog zu `expiry_reminder`-Fenstern) → „Erste-Hilfe-Schein von Y
   läuft in 6 Wochen ab".
3. **Überfällige Pflichtbelehrungen:** kein `training_history`-Eintrag mit passendem `theme`
   (z. B. „Hygiene", „Datenschutz") im letzten 12-Monats-Fenster → „Hygienebelehrung für 3
   Mitarbeiter überfällig". (Theme-Mapping als kleine Liste; konservativ, nur eindeutige Themen.)
- **due:** wöchentlich (Default Montag, gleicher Tag wie Overview → kann in dieselbe Mail wandern,
  s. 6.2). **period:** ISO-Woche. **send_empty:** False.
- **Idempotenz:** über `digest_log` (period_key Woche). Anlassbezogener Check beim Bearbeiten eines
  Mitarbeiterprofils ist **out-of-scope** für P5 (gehört zu Personal-Modul; P5 liefert nur die
  wiederkehrende Sicht).

### 6.4 Job C — Ereignis-Routine + Maßnahmen-Tracking (`event_routine`, Feld 3, Aufwand M)

Zwei Teil-Jobs, ein gemeinsames Aggregat:

**C1 — Maßnahmen-Reminder (`event_routine_weekly`, S):** nutzt **direkt** den Maßnahmen-Teil aus
`today_overview` (offene `EventAction` mit `due_date`, `done_at IS NULL`, überfällig/bald fällig). Bei
überfälligen Maßnahmen ohne `result_text`: Aufforderung zur Wirksamkeitsprüfung (QB-relevant). Wandert
i. d. R. in die Overview-Mail (6.2); eigenständiger Versand nur, wenn `weekly_overview` deaktiviert ist.

**C2 — Monatliche Auswertung (`event_routine_monthly`, M):** Trend-/Häufungs-Sicht über `Event` des
Vormonats und gleitend 90 Tage:
- Zählung je `event_type` (Sturzhäufungen, wiederkehrende Beschwerdethemen, Beinahe-Ereignisse).
- Eskalations-Markierung bei `severity="kritisch"`.
- Output speist Vorlagen `cirs_meldebogen` / `massnahmen_evaluierungsbogen` (über
  `document_generator`, schon vorhanden) — die Mail verlinkt den Generator, erstellt aber kein Dokument
  automatisch (keine „noch eine Doku"-Falle, §12).
- **due:** am 1. des Monats. **period:** Vormonat `YYYY-MM`. **send_empty:** False (kein Ereignis →
  kein Report, aber im `digest_log` vermerkt).

> **Sofort-Eskalation bei `severity="kritisch"`** (anlassbezogene Mail beim Anlegen eines kritischen
> Ereignisses) ist als **anlassbezogener Trigger** im `event_service.create_event` zu verankern, nicht
> im Cron — daher in P5 nur referenziert, Umsetzung optional in derselben PR (klein: ein
> `email_service.send_event_alert` + Aufruf in `create_event`).

### 6.5 Cron-Einstiegspunkt

Neues `scripts/run_digests.py` (Muster 1:1 wie `scripts/email_funnel.py`):

```
python -m scripts.run_digests
```

Empfohlene Cron (täglich, früh, nach `expiry_reminder`/`email_funnel`):
```
30 6 * * *  docker exec qpr_backend_prod python -m scripts.run_digests >> /var/log/qpr_digest.log 2>&1
```
Der Service entscheidet **intern** je Job, ob heute Versandtag ist (Wochentag/Monatserster) — der Cron
läuft schlicht täglich. Das hält das Cron-Setup so simpel wie die bestehenden zwei Jobs.

---

## 7. Frontend/UI (Einstellungen/Opt-in)

Minimal, additiv. Ein Abschnitt „Benachrichtigungen / QM-Routine" unter `Konto`/`Einstellungen`:

- **Toggle je Digest-Typ:** Wöchentlicher Überblick · Fortbildungs-Wächter · Ereignis-Routine
  (wöchentlich) · Monats-Auswertung. Default alle an.
- **Versandtag** (Wochentag-Dropdown) für die wöchentlichen Digests.
- **Empfänger** (Rollen-Checkboxen Inhaber/QMB; Default beide).
- **Vorschau-Button** → ruft `/api/digest/preview` und zeigt das gerenderte HTML inline (nutzt die
  bestehende E-Mail-Vorlage, kein eigenes Layout).
- **„Test an mich senden"** → `/api/digest/send-test`.

Kein eigenes Dashboard-Widget nötig — `today_overview` hat im Tool bereits seine Sicht (#14). P5
ergänzt nur den **Push-Kanal** und dessen Einstellungen. Unsubscribe-Link in jeder Mail (One-Click).

---

## 8. Wiederverwendung (#14 Fristen-Wächter!)

**Leitprinzip: generalisieren, nicht neu erfinden.**

- **`cockpit_service.today_overview()` (#14) ist der Kern des `weekly_overview`-Jobs** — unverändert
  aufgerufen, nur mit `now` parametrisiert (Parameter existiert bereits). Der Maßnahmen-Teil von #14
  ist zugleich Job C1. Damit ist Feld 6 + halb Feld 3 quasi geschenkt.
- **Cron-Gerüst:** `scripts/run_digests.py` ist eine Kopie des Musters von `scripts/email_funnel.py`
  (SessionLocal, run, print, close, exit 0). Keine neue Scheduler-Infra — es gibt im Projekt **keinen**
  In-Process-Scheduler; die Konvention ist „ein Python-Modul je Cron-Job + OS-/Docker-Cron". P5 folgt
  dieser Konvention strikt.
- **Idempotenz-/Versand-Pattern:** „`delivered or not settings.email_enabled` → markieren, sonst beim
  nächsten Lauf erneut" aus `expiry_reminder_service._collect_reminders` und `funnel_service._send_step`.
- **Opt-out/Unsubscribe:** `make_unsubscribe_token`/`verify_unsubscribe_token` aus `funnel_service`;
  `List-Unsubscribe`-Header + Abmelde-Fuß aus `email_service.send_lifecycle`.
- **E-Mail-Layout:** `_WRAP`/`_button` aus `email_service`; neue Digest-Vorlagen sind nur neue
  `body`-Builder, kein neues CSS/Layout.
- **Schwellwerte Personal:** `_LEITUNG_MIN_UE`/`_BETREUUNG_MIN_UE` aus `staff_qualification_check`.
- **Empfänger-Ermittlung:** `_recipients`-Logik aus `expiry_reminder_service` (Inhaber+QMB, aktiv,
  nicht gelöscht) verallgemeinern zu `recipients_for(db, org_id, roles)`.
- **Audit:** `audit_service.log` als zusätzlicher Trail (`digest.sent`).

---

## 9. Akzeptanzkriterien

1. `python -m scripts.run_digests` läuft fehlerfrei mit/ohne SMTP; ohne SMTP wird nur geloggt, der
   `digest_log` wird trotzdem geschrieben (idempotent), kein Raise.
2. **Wöchentlicher Overview** geht montags genau einmal je Org raus, auch bei „alles grün"; ein
   zweiter Lauf am selben Montag versendet **nicht** erneut (UNIQUE auf period_key).
3. Der Overview-Inhalt entspricht 1:1 `today_overview` (Dokumente + Maßnahmen) plus
   Fortbildungs-/Ereignis-Zeilen, wenn die jeweiligen Jobs am selben Tag fällig sind.
4. **Fortbildungs-Wächter** meldet korrekt: (a) Jahres-UE-Defizit Betreuungskräfte, (b) Quali-Ablauf
   innerhalb 42 Tagen, (c) überfällige Pflichtbelehrung; bei 0 Treffern keine Mail, aber `digest_log`
   mit `item_count=0`.
5. **Maßnahmen-Reminder** listet überfällige + bald fällige `EventAction` (wie Cockpit) und fordert
   bei fehlendem `result_text` zur Wirksamkeitsprüfung auf.
6. **Monats-Auswertung** läuft am Monatsersten für den Vormonat, zählt je `event_type`, markiert
   `kritisch`, verlinkt die Generator-Vorlagen; einmal je `YYYY-MM` je Org.
7. **Opt-out:** Toggle in der UI bzw. One-Click-Unsubscribe stoppt genau den betroffenen `digest_kind`;
   `lifecycle_opt_out` (Funnel) bleibt davon unberührt und umgekehrt.
8. Empfänger = konfigurierte Rollen (Default Inhaber+QMB), nur aktive, nicht gelöschte Nutzer mit
   E-Mail. Org ohne passenden Empfänger → übersprungen, kein Fehler.
9. Alle Mails tragen `List-Unsubscribe`-Header und Abmelde-Fuß.
10. Org-Scoping ist überall gewahrt (kein Cross-Org-Leak in Aggregaten oder Mails).

---

## 10. Teststrategie

Pytest, deterministisch über injizierten `now` (alle Aggregate akzeptieren `now`-Param — Muster aus
`run_expiry`/`run_funnel`/`today_overview`). SMTP wird über `settings.email_enabled=False` neutralisiert.

- **Unit — Idempotenz:** zweimal `run_digests(now=montag)` → genau ein `digest_log`-Eintrag je
  (org, kind, week); zweiter Lauf versendet nicht.
- **Unit — due-Logik:** Overview nur am konfigurierten Wochentag; Monats-Job nur am 1.; falscher Tag →
  kein Versand, kein Log.
- **Unit — Leer-Logik:** leere Org → Overview-Mail „alles grün" (send_empty=True), Wächter-Jobs keine
  Mail aber Log mit count 0.
- **Unit — Fortbildungs-Regeln:** Fixtures mit `training_history`/`additional_qualifications`/
  `weiterbildung_ue` für je (a)/(b)/(c); Grenzfälle Jahreswechsel und exakt-Schwelle.
- **Unit — Ereignis-Auswertung:** Events über Monatsgrenze; Zählung je Typ; `kritisch`-Eskalation.
- **Unit — Opt-out:** deaktiviertes Abo → kein Versand; Unsubscribe-Token (gültig/ungültig/falsches kind).
- **Unit — Empfänger:** Rollen-Filter, inaktive/gelöschte Nutzer ausgeschlossen, Org ohne Empfänger.
- **Integration — API:** GET/PUT settings (RBAC: nur inhaber/qmb), preview rendert HTML, send-test
  adressiert nur den Aufrufer und schreibt **kein** Log.
- **Org-Scoping-Test:** zwei Orgs mit Daten → keine Zeile der anderen Org in Mail/Aggregat.

---

## 11. Aufwand je Job

| Baustein | Aufwand | Begründung |
|---|---|---|
| **Fundament** `digest_service` + Registry + `scripts/run_digests.py` + Migration 0019 + `digest_subscriptions`/`digest_log`-Modelle + `recipients_for` | **M** | Einmalige Infra; Muster vollständig aus funnel/expiry vorhanden |
| **Job A** Wöchentlicher Overview (Feld 6) | **S** | `today_overview` 1:1; nur Vorlage `send_weekly_digest` + due-Montag + send_empty |
| **Job B** Fortbildungs-Wächter (Feld 1) | **M** | Neue Aggregation über `training_history`-JSON (3 Regeln); Schwellwerte vorhanden |
| **Job C1** Maßnahmen-Reminder (Feld 3) | **S** | Cockpit liefert die Liste; nur Versand-Zeilen + Wirksamkeits-Hinweis |
| **Job C2** Monats-Auswertung (Feld 3) | **M** | Trend-/Zähl-Aggregat über `Event` + Report-Render + Generator-Links |
| **API + UI** settings/preview/send-test/unsubscribe + Einstellungs-Panel | **S–M** | Kleine CRUD-Endpunkte; UI ist ein Toggle-Panel |
| Optional: Sofort-Eskalation `kritisch` (anlassbezogen in `create_event`) | **S** | Eine Vorlage + ein Aufruf |
| Optional: R1-Signal-Projektion via `facts_service.set_fact` | **S** | Additiv, je Job ein/zwei `set_fact`-Aufrufe |

**Gesamt erste Ausbaustufe (Fundament + A + B + C1 + C2 + API/UI): M–L**, davon der Löwenanteil Infra,
der einmalig ist und die Felder 2/4/5/7/8 später auf **S** drückt.

---

## 12. Risiken

- **E-Mail-Zustellung:** SMTP kann ausfallen → Pattern „nur bei `delivered` markieren" verhindert,
  dass ein Lauf einen Digest „verschluckt". Aber: häufige Fehlläufe könnten den Versandtag verpassen
  (Job ist tagesgebunden). **Mitigation:** `due`-Fenster nicht auf exakt einen Tag, sondern „seit
  Versandtag noch nicht für diese Periode versendet" (period_key-basiert) → ein Nachholen am Folgetag
  ist möglich, solange die Woche/der Monat nicht abgeschlossen ist.
- **DSGVO / unerwünschte Werbung:** QM-Digests sind funktional/betriebsrelevant (Pflicht-Fristen),
  nicht Marketing — dennoch **One-Click-Opt-out je Typ + `List-Unsubscribe`-Header** verpflichtend
  (vorhandenes Muster). Empfänger nur interne Rollen der Org, keine Klientendaten in Mails (Events
  sind ohnehin pseudonymisiert, `sample_person_ref`). Keine `training_history`-Klardaten über das
  Nötige hinaus in die Mail (Name + „N UE fehlen" reicht; keine Diagnosen o. Ä.).
- **„Noch eine Doku"-Falle (zentrales Konzeptrisiko):** Der Digest darf **keine neue Pflege-/
  Dokumentationslast** erzeugen. Regeln: (a) nichts wird automatisch als Dokument angelegt; die
  Monats-Auswertung **verlinkt** nur die Generator-Vorlage. (b) Wächter-Jobs senden bei 0 Treffern
  keine Mail → kein Lärm. (c) Der Overview ist die **eine** Sammelmail, in die alles fließt — nicht
  vier separate Mails pro Woche. Sonst kippt der Bindungs-Vorteil in Genervt-Sein.
- **Über-Benachrichtigung / Abstumpfung:** ein einziger wöchentlicher Touchpoint (Montag) + ein
  monatlicher; bewusst niedrige Frequenz. Mehr Kanäle erst nach Nutzer-Feedback.
- **Fachliche Schwellwerte unscharf:** Jahres-UE-Pflicht Betreuungskräfte ist laut Feld 1 fachlich
  noch zu schärfen → als kommentierte Konstante kapseln, konservativ defaulten, leicht änderbar.
- **Cross-Org-Leak:** alle Aggregate strikt `org_id`-gefiltert; Test #10 erzwingt das.
- **Lastspitze:** ein Tageslauf über alle Orgs ist bei der aktuellen Single-Tenant-Größe unkritisch;
  bei Multi-Org (R3) ggf. Batching — out-of-scope hier.

---

## 13. Out-of-scope

- **In-Process-/Echtzeit-Scheduler** (Celery/APScheduler) — P5 bleibt bei der Projekt-Konvention
  „Python-Modul + OS/Docker-Cron".
- **In-App-Posteingang / Push-Notifications / SMS** — nur E-Mail.
- **Anlassbezogene Trigger** beim Bearbeiten von Mitarbeiter-/Dokument-Profilen (Feld 1/2 erwähnen
  sie) — gehören in die jeweiligen Module; P5 liefert nur die **wiederkehrende** Sicht. Ausnahme:
  optionale `kritisch`-Sofort-Eskalation (§6.4), bewusst klein gehalten.
- **Felder 2/4/5/7/8** (Wiedervorlage-Planer/ICS, Living-Mappe-Frische, Onboarding-Begleiter,
  Beschwerde-Workflow, Tour-Plausibilität) — bauen später auf demselben Fundament auf, sind aber
  eigene Projekte. Feld 4 (Frische-Check) liegt laut Abgrenzung beim Mappen-Team (Struktur), P5 nur
  „Verhalten/Trigger über Zeit" — hier noch nicht umgesetzt.
- **ICS-/Kalender-Export** (Feld 2) — eigener Kanal, separate Spez.
- **Voll-Reporting/BI über Ereignisse** — die Monats-Auswertung ist ein QM-Pflicht-Report, kein
  Analytics-Dashboard.
- **Mehrsprachigkeit / Leichte Sprache der Mails** — eigenes Konzept-Thema (`_konzept.md` Rang 3).
```
