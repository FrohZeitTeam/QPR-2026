"""Org-Readiness-Summary + Composite-Indexes (Portfolio-N+1-Fix, Issue #223 part 2).

Revision ID: 0029
Revises: 0028
Create Date: 2026-05-30 12:00:00.000000

Hintergrund
-----------
Das Portfolio-Endpoint (`GET /api/portfolio`) ruft für JEDE Mitgliedschaft
`build_assessment_detail()` auf — pro Org min. 1 Katalog-Tree- + 1 Antworten-
Query plus interne Subqueries. Bei einem Träger mit vielen Standorten skaliert
das linear und reißt die p99-Latenz nach oben (klassisches N+1).

Diese Migration legt die denormalisierte Lese-Sicht `org_readiness_summary` an
(1:1 zur Org). Sie wird vom Schreibpfad (`upsert_answer`, `complete_assessment`)
inkrementell aktuell gehalten und im Portfolio direkt gelesen — kein Tree-Build
mehr pro Listenzeile.

Zusätzlich werden Composite-Indexes auf den heißen (org_id, assessment_id)-
Pfaden ergänzt, damit auch der Fallback-Pfad (Legacy-Orgs ohne Summary-Zeile)
und der Schreibpfad selbst (Summary-Recompute) schnell bleiben.

WICHTIG — Backfill
------------------
Schema-only. Bestehende Orgs erhalten ihre Summary-Zeile NICHT durch diese
Migration, sondern durch einen idempotenten Service-Lauf nach Deploy:

    python -m scripts.backfill_readiness_summary

Das hält Migrationen reproduzierbar/schnell, lässt den Backfill außerhalb der
Migrations-Transaktion laufen (große Mandanten würden sonst Locks halten) und
ist beliebig wiederholbar (UPSERT je Org). Das Portfolio funktioniert auch
ohne Summary-Eintrag — der Fallback ruft weiterhin `build_assessment_detail`.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0029'
down_revision: Union[str, None] = '0028'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Denormalisierte Lese-Sicht für Portfolio (1 Zeile je Org).
    op.create_table(
        'org_readiness_summary',
        sa.Column(
            'org_id', sa.Integer(),
            sa.ForeignKey('organizations.id', ondelete='CASCADE'),
            primary_key=True, nullable=False,
        ),
        sa.Column('overall_ampel', sa.String(length=8), nullable=True),
        sa.Column('overall_score', sa.Float(), nullable=True),
        sa.Column('bereiche_rot', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_items', sa.Integer(), nullable=True),
        sa.Column('total_answered', sa.Integer(), nullable=True),
        sa.Column('last_updated', sa.DateTime(), nullable=True),
    )

    # Composite-Indexes auf den heißen Lesepfaden (Summary-Recompute + Fallback).
    # Die existierenden Single-Column-Indexes auf org_id bleiben — der Composite
    # ist ein zusätzlicher Suchpfad, kein Ersatz.
    op.create_index(
        'ix_readiness_answers_org_assessment',
        'readiness_answers', ['org_id', 'assessment_id'],
    )
    op.create_index(
        'ix_intake_responses_org_assessment',
        'intake_responses', ['org_id', 'assessment_id'],
    )


def downgrade() -> None:
    op.drop_index('ix_intake_responses_org_assessment', table_name='intake_responses')
    op.drop_index('ix_readiness_answers_org_assessment', table_name='readiness_answers')
    op.drop_table('org_readiness_summary')
