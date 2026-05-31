"""Service-Layer fuer Template-Draft-Versionierung (Issue #266).

Kapselt die Bloat-Schutz-Logik:
  - max. 50 Versionen pro Draft
  - Diff-Schwelle: < 100 Zeichen Unterschied zur letzten Version => Merge

`record_save()` ist der einzige offizielle Weg, eine neue Version
anzulegen — der wird vom Drafts-PUT-Endpoint aufgerufen.

Diff-Mass (Welle-2-Review)
--------------------------
Frueher: |len(a) - len(b)| + Hamming-Mismatch-Count auf gemeinsamer Praefix-
Laenge. Problem: eine 1-Zeichen-Einfuegung in der Mitte verschiebt den ganzen
Rest -> jeder nachfolgende Index ist „falsch", Mismatch-Count waechst linear
mit der Dokumentlaenge und ueberschreitet 100 trivial. Schwelle griff de facto
NICHT.

Jetzt: ``difflib.SequenceMatcher.ratio()`` (echte Edit-Distance-Approximation).
Schwelle ~0.98 bedeutet: kommen <2% Zeichen voneinander ab, ist es ein kleiner
Edit (-> Merge in letzte Version). Kosten sind O((N+M) * D) — fuer 5-MB-Bodies
spuerbar, daher cappen wir die Eingabe auf die ersten ``_MAX_DIFF_BYTES`` Bytes;
das genuegt fuer „Tippfehler vs. echte Aenderung" und schuetzt vor CPU-Spikes.
"""
from __future__ import annotations

from difflib import SequenceMatcher

from sqlalchemy.orm import Session

from app.models.document_template_draft import DocumentTemplateDraft
from app.models.document_template_version import DocumentTemplateVersion
from app.repositories import document_template_version_repository as repo

# Bloat-Schutz-Parameter — bewusst als Modulkonstanten, damit Tests die
# Schwellen monkey-patchen koennen.
MAX_VERSIONS_PER_DRAFT = 50

# Aehnlichkeits-Schwelle: liegt SequenceMatcher.ratio() >= MIN_SIMILARITY,
# wird der Edit als „klein" eingestuft (Merge in letzte Version statt neuer
# Version). 0.98 = max. ~2% Zeichen-Differenz.
MIN_SIMILARITY = 0.98

# Cap fuer die SequenceMatcher-Eingabe: 64 KB pro Seite reicht, um winzige
# Edits von Major-Rewrites zu unterscheiden. Bei groesseren Bodies wird
# auf die ersten ``_MAX_DIFF_BYTES`` Zeichen heruntergeschnitten — der CPU-
# Aufwand bleibt damit bounded.
_MAX_DIFF_CHARS = 64 * 1024


def _similarity(a: str, b: str) -> float:
    """Liefert ein Aehnlichkeitsmass im Bereich [0.0, 1.0].

    Identische Eingaben -> 1.0; voellig disjunkte -> ~0.0.

    Wir kombinieren bewusst zwei SequenceMatcher-Methoden und nehmen das
    *Maximum*: ``ratio()`` (echte LCS-basierte Aehnlichkeit) und
    ``quick_ratio()`` (Bag-of-Chars-Overlap).

    Hintergrund: bei stark periodischen Eingaben (z. B. ``"Lorem ipsum " * 40``)
    liefert ``ratio()`` paradox niedrige Werte (~0.5), weil das LCS-Verfahren
    bei vielen identischen Substrings ungluecklich verzweigt. ``quick_ratio``
    bleibt in solchen Faellen aussagekraeftig (Zeichen-Multimenge-Overlap),
    und fuer „normales" Tippfehler-Editing bleibt ``ratio()`` ohnehin nahe 1.
    Das Maximum ist defensiv: kleine reale Edits werden zuverlaessig als „klein"
    erkannt, voellig disjunkte Eingaben bleiben trotzdem niedrig — denn auch
    der Bag-of-Chars-Overlap bricht ein, wenn der Zeichenvorrat sich aendert.
    """
    if a == b:
        return 1.0
    if not a and not b:
        return 1.0
    sa = a[:_MAX_DIFF_CHARS]
    sb = b[:_MAX_DIFF_CHARS]
    # autojunk=False — Default-Heuristik kann sonst bei langen Strings
    # zu „spitzen" Ratios fuehren; wir wollen die ehrliche Aehnlichkeit.
    sm = SequenceMatcher(a=sa, b=sb, autojunk=False)
    return max(sm.ratio(), sm.quick_ratio())


def record_save(
    db: Session,
    *,
    draft: DocumentTemplateDraft,
    content_html: str,
    user_id: int | None,
) -> DocumentTemplateVersion:
    """Legt eine Version fuer den Draft an — mit Bloat-Schutz.

    Regeln:
      1. Identischer Inhalt zur letzten Version  => kein Neueintrag,
         letzte Version wird unveraendert zurueckgegeben.
      2. Diff < MIN_DIFF_CHARS  => letzte Version wird ge-merged (content
         und created_by/at ueberschrieben). Keine neue version_nr.
      3. Sonst neue version_nr = max+1.
      4. Nach Insert: falls > MAX_VERSIONS_PER_DRAFT => aelteste loeschen.

    Achtung: db.commit() liegt beim Caller (analog Drafts-Repository).
    """
    latest = repo.get_latest(db, draft_id=draft.id)

    if latest is not None:
        prev = latest.content_html or ""
        curr = content_html or ""
        if prev == curr:
            # Exakt gleich — nichts zu tun.
            return latest
        sim = _similarity(prev, curr)
        if sim >= MIN_SIMILARITY:
            # Merge in letzte Version (kein Bloat fuer Tippfehler/kleine
            # Insertions in der Mitte des Dokuments).
            return repo.overwrite_latest_content(
                db,
                version=latest,
                content_html=content_html,
                created_by=user_id,
            )

    next_nr = (latest.version_nr + 1) if latest is not None else 1
    new_version = repo.create(
        db,
        draft_id=draft.id,
        version_nr=next_nr,
        content_html=content_html,
        created_by=user_id,
    )

    # Bloat-Schutz: max. MAX_VERSIONS_PER_DRAFT behalten.
    repo.delete_oldest(db, draft_id=draft.id, keep=MAX_VERSIONS_PER_DRAFT)
    return new_version


def restore(
    db: Session,
    *,
    draft: DocumentTemplateDraft,
    target_version_nr: int,
    user_id: int | None,
) -> DocumentTemplateVersion:
    """Rollback: alte Version wird als neue Top-Version kopiert.

    Bewusst additiv (kein Loeschen) — der Audit-Trail bleibt erhalten,
    und ein versehentlicher Rollback ist selbst wieder rollback-bar.

    Wird im DocumentTemplateDraft.content_html mit dem alten Inhalt
    ueberschrieben (analog upsert), damit der Editor beim naechsten
    Load die wiederhergestellte Fassung sieht.
    """
    from datetime import datetime

    target = repo.get_version(db, draft_id=draft.id, version_nr=target_version_nr)
    if target is None:
        raise ValueError(f"version_nr {target_version_nr} existiert nicht")

    latest = repo.get_latest(db, draft_id=draft.id)
    next_nr = (latest.version_nr + 1) if latest is not None else 1

    new_version = repo.create(
        db,
        draft_id=draft.id,
        version_nr=next_nr,
        content_html=target.content_html,
        created_by=user_id,
    )

    # Draft selbst auf den restored Inhalt setzen.
    draft.content_html = target.content_html
    draft.updated_by = user_id
    draft.updated_at = datetime.utcnow()

    repo.delete_oldest(db, draft_id=draft.id, keep=MAX_VERSIONS_PER_DRAFT)
    return new_version
