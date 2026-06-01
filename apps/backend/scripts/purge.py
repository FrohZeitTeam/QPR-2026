"""Aufbewahrungsbereinigung (Purge-Cron).

WICHTIG — Abgrenzung „Einfrieren" vs. „Löschen":
    Dieser Cron ist NUR die routinemäßige Aufbewahrungs-Bereinigung. Er löscht
    ausschließlich (a) abgelaufene/lang-widerrufene Refresh-Tokens und (b) bereits
    soft-deletete Dokumente nach Ablauf der Frist.

    • Abo läuft aus / Konto wird eingefroren (is_active=False, subscription_status):
      Die Dokumente bleiben UNANGETASTET — sie sind revisionssicher verwahrt und
      jederzeit wieder zugänglich/exportierbar. Dieser Cron rührt sie NICHT an.
    • Konto-Löschung (Art. 17 DSGVO): SEPARATER, ausdrücklich bestätigter Vorgang
      in `org_service.purge_organization` (Bestätigung „LÖSCHEN"). Dort werden die
      Dokumentdateien physisch gelöscht — auch die sonst revisionssicher verwahrten —
      und Personendaten anonymisiert. Erst dadurch werden Dokumente soft-deleted
      und von diesem Cron später endgültig aus der DB entfernt.

    Kurz: Einfrieren ≠ Löschen. Nur eine echte Konto-Löschung entfernt die
    revisionssicher verwahrten Dokumente.

Ausführung:
    python -m scripts.purge

Empfohlene Cron-Einrichtung (täglich um 02:00 Uhr):
    0 2 * * * /path/to/venv/bin/python -m scripts.purge >> /var/log/qpr_purge.log 2>&1

KEIN Live-Scheduler nötig — dieses Skript wird einmalig aufgerufen und beendet sich.

Rechtsgrundlage: Art. 5 Abs. 1 lit. e DSGVO (Speicherbegrenzung).
Details zur Löschlogik: app/services/purge_service.py
"""

from __future__ import annotations

import sys
from datetime import datetime

from app.db.session import SessionLocal
from app.services.purge_service import purge


def main() -> None:
    db = SessionLocal()
    try:
        started = datetime.utcnow()
        result = purge(db)
        elapsed_ms = int((datetime.utcnow() - started).total_seconds() * 1000)
        print(
            f"[QPR purge] {started.strftime('%Y-%m-%dT%H:%M:%SZ')} "
            f"refresh_tokens={result['refresh_tokens']} "
            f"documents={result['documents']} "
            f"chat_conversations={result.get('chat_conversations', 0)} "
            f"elapsed_ms={elapsed_ms}"
        )
    except Exception as exc:  # noqa: BLE001
        print(f"[QPR purge] FEHLER: {exc}", file=sys.stderr)
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
