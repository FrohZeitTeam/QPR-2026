# Untapped Use-Cases / Zielgruppen — Konsolidierung (Runde 12, Level 3)

> Multi-Agent-Discovery am 24.5.2026 (QM/UX-Team). Vier parallele Agenten haben Segmente
> erkundet, die in den Runden 1–11 NICHT systematisch betrachtet wurden (Runde 7 deckte bereits
> Tagespflege/Hospiz/Träger/Verband ab). Detail-Steckbriefe je Segment unter
> [`untapped/`](untapped/). Diese Datei = Synthese + Priorisierung für die Roadmap.

## Die zentrale Querschnitts-Erkenntnis

Drei der attraktivsten Segmente (**QM-Berater-Kanal**, **Franchise/Verbund**, der bereits
bekannte **Träger-Befund #8**) scheitern am selben strukturellen Limit: Das Produkt ist
**Single-Org pro Login** — `User.org_id` ist ein harter FK auf genau eine Organisation,
Billing/Stripe hängen pro Org, es gibt keinen Org-Switch und kein Sammel-Dashboard. Ein
**Multi-Org/Mandanten-Fundament** (`parent_org_id`, „ein Account → viele Tenants", Org-Switch,
Verbund-/Mandanten-Dashboard) ist damit der **einzelne größte Hebel**: einmal gebaut (Aufwand L),
erschließt es Berater, Franchise/Verbund und Träger gemeinsam. → Sollte als gemeinsames Fundament
geplant werden, nicht dreimal separat.

Der breiteste Quick-Win bei geringstem Risiko ist **Leichte Sprache + ausgebautes Glossar**:
nützt migrantisch geführten Diensten, Quereinsteigern UND adressiert direkt den dokumentierten
P1-Befund #4 (Sprache zu fachlich, kein Glossar).

## Segmentübersicht

| # | Segment | Marktgröße DE (Annahme gekennz.) | Zahlungs­bereitschaft | Kern-Lücke | Aufwand | Empfehlung |
|---|---|---|---|---|---|---|
| 1 | **Wiederholungs-/Nachprüfung** nach C/D-Befund | ~4.600–8.000 Dienste/Jahr (Annahme) | **hoch** (akut, § 114/§ 74 SGB XI) | Maßnahmenbescheid-/Nachprüfungs-Modus (Bescheid→QB-Mapping, Frist-Tracking, Vorher/Nachher-Mappe) | **S–M** | **Sofort priorisieren** — höchste WTP, ~80 % über Bestandsmodule abgedeckt |
| 2 | **§38a betreute Wohngemeinschaften** | ~4.781 WGs / ~1.500–3.000 versorgende Dienste | mittel (+15–25 €/Mon. Add-on) | §38a-Flag + WG-Vorlagenpaket; Heimaufsicht-Crosswalk (WTG/WTPG) | **M** (Crosswalk L) | Add-on; Heimaufsicht-Crosswalk gesondert/später |
| 3 | **Externe QM-Berater / Interim-QMB** (Reseller) | ~je Berater 5–25 Dienste; Umbruch 1.7.2026 | mittel–hoch (Partner-Tier ~45–60 €/Mandant) | **Multi-Mandanten-Verwaltung** (Account→viele Orgs, Switch, Sammel-Dashboard) | **L** (geteiltes Fundament) | Kanal-Hebel; auf Multi-Org-Fundament bauen |
| 4a | **Neugründung / Erstprüfung** | ~660–900/Jahr (belegt: pflegemarkt.com) | mittel | geführter „QM-von-Null/Tag-1"-Pfad | **M** | Onboarding-Variante |
| 4b | **Migrantisch geführt / mehrsprachig** | ~16 % Ausländeranteil Pflege (belegt); Leitungsanteil Annahme | mittel (Conversion-Enabler) | **Leichte Sprache + Glossar + Fachgespräch-Vorbereitung** | **S–M** | **Quick-Win, breiteste Wirkung** |
| 4c | **Franchise / Verbünde / Pools** | Home Instead ~171, PROMEDICA ~120 Standorte (belegt) | hoch (Mengenlizenz) | Multi-Standort-/Gruppen-Tier (`parent_org_id`, Switch, Verbund-Dashboard) | **L** | Erst Pilot-LOI, dann auf Multi-Org-Fundament |

## Priorisierte Reihenfolge (Wirkung/Aufwand/Risiko)

1. **Wiederholungs-/Nachprüfungs-Modus** (#1) — höchste Zahlungsbereitschaft, kleinster Bau, nutzt
   den ohnehin offenen Maßnahmenplan-PDF-Befund (`/plan.pdf` 404). **Bestes Verhältnis.**
2. **Leichte Sprache + Glossar** (#4b) — kleiner Bau, wirkt über mehrere Segmente + bekannten P1-Befund.
3. **Multi-Org/Mandanten-Fundament** (#3/#4c/#8) — großer Bau, aber dreifacher Markterschluss; mit
   Pilot-LOI absichern, dann Partner-Tier + Verbund-Tier obendrauf.
4. **§38a-Add-on** (#2) — solides Zusatzmodul; Heimaufsicht-Crosswalk (landesrechtlich 16-fach) separat.
5. **Neugründungs-Onboarding** (#4a) — mittlerer Bau, klar abgegrenztes Segment.

## Quellen & Methodik
Je Segment ein Steckbrief mit Marktzahlen, JTBD, fehlenden Features, Pricing-Hebeln, Aufwand,
Risiken und URL-Quellen — Annahmen sind dort explizit als `[ANNAHME]` gekennzeichnet:
- [Wiederholungs-/Nachprüfung](untapped/wiederholungspruefung.md)
- [§38a Wohngemeinschaften](untapped/wohngemeinschaften-38a.md)
- [QM-Berater / Reseller-Kanal](untapped/qm-berater-reseller.md)
- [Neugründung / migrantisch / Franchise](untapped/neugruendung-migrantisch-franchise.md)
