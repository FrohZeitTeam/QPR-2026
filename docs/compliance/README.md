# QPR-2026 — Compliance-/DSGVO-Unterlagen (Entwürfe)

> ⚠️ **WICHTIG — keine Rechtsberatung.** Die Dokumente in diesem Ordner sind
> **technisch erstellte Entwürfe/Gerüste**. Sie wurden **nicht** anwaltlich geprüft
> und sind **nicht rechtsverbindlich**. Vor produktivem Einsatz (insbesondere bevor
> ein Pflegedienst echte Patienten-/Sozialdaten einstellt) **müssen** sie von einer
> Datenschutzjurist:in / Fachanwält:in finalisiert werden.

## Hintergrund

QPR-2026 verarbeitet im Auftrag der angebundenen Dienste **Gesundheits- und
Sozialdaten** (Art. 9 DSGVO, §§ 35 SGB I / 67 ff. SGB X) — über hochgeladene
QM-/Nachweisdokumente und das Ereignislog. Der **Pflege-/Betreuungsdienst** ist
**Verantwortlicher**, der **Betreiber von QPR-2026** ist **Auftragsverarbeiter**.
Daraus folgen u. a. die Pflichten aus Art. 28, 30, 32 DSGVO.

## Inhalt

| Datei | Zweck | Reifegrad |
|---|---|---|
| [AVV-Entwurf.md](AVV-Entwurf.md) | Auftragsverarbeitungsvertrag (Art. 28) — Vertragsgerüst | Entwurf → anwaltlich prüfen |
| [TOMs.md](TOMs.md) | Technisch-organisatorische Maßnahmen (Art. 32) — beschreibt den Ist-Stand des Systems | Weitgehend faktisch, Lücken markiert |
| [Verarbeitungsverzeichnis-AV.md](Verarbeitungsverzeichnis-AV.md) | Verzeichnis von Verarbeitungstätigkeiten als Auftragsverarbeiter (Art. 30 Abs. 2) | Entwurf |
| [Datenschutzerklaerung-Geruest.md](Datenschutzerklaerung-Geruest.md) | Datenschutzerklärung für Website/App-Nutzer | Gerüst → anwaltlich finalisieren |

## Offene Punkte vor Echtbetrieb (organisatorisch)

- [ ] AVV + TOMs + VVT anwaltlich finalisieren; Betreiber-Rechtsträger eintragen.
- [ ] **Unter-Auftragsverarbeiter-Verträge** einholen/ablegen: Hetzner (Hosting, AVV),
      Google Workspace (E-Mail, DPA), Anthropic (KI-Dokumente, DPA — nur falls aktiviert).
- [ ] Datenschutzerklärung (Website) durch Jurist:in fertigstellen; ggf. **DSB benennen**.
- [ ] Schlüssel-Management für `SECRET_KEY` / `STORAGE_ENCRYPTION_KEY` dokumentieren
      (Aufbewahrung, Rotation, Notfallzugriff).
- [ ] Den finalen AVV-Text in der App hinterlegen (Versionsfeld `current_avv_version`,
      Annahme-Flow im Konto ist bereits implementiert).
