# Security-Notes (QPR / QM-Cockpit)

Forensische Anmerkungen zu bekannten, akzeptierten Security-Findings.
CI laesst diese Befunde bewusst als Soft-Warnings durchlaufen.

## Akzeptierte transitive Advisories

### ecdsa — Minerva-Timing-Seitenkanal (GHSA-wj6h-64fc-37mp)

- **Status:** transitive Abhaengigkeit (kein direkter Import in `apps/backend`).
- **Quelle:** kommt via `python-jose[cryptography]` -> `ecdsa` rein.
- **Risiko:** Timing-Seitenkanal bei ECDSA-Signaturen auf NIST-Kurven.
- **Mitigation:**
  - Wir nutzen JWT/JOSE ausschliesslich mit symmetrischen HMAC-Verfahren
    (HS256), nicht ECDSA. Der angreifbare Codepfad ist im Betrieb nicht
    aktiviert.
  - Ein Upstream-Fix ist seitens `pyca/ecdsa` derzeit nicht verfuegbar
    (Empfehlung der Maintainer: Migration auf `cryptography`).
- **Aktion:** akzeptiert; Re-Eval, sobald `python-jose` auf `cryptography`
  umzieht oder eine Alternative (`PyJWT`) angesetzt wird.
- **Tracking:** in `pip-audit`-CI-Run sichtbar (Soft-Warn).

---

Letzte Aktualisierung: Issue #295 (Low-Severity-Backlog).
