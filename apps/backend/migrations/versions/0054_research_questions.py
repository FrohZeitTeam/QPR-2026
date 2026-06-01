"""research_questions + research_uploads — R&D-Research-Page Backend.

Revision ID: 0054
Revises: 0053
Create Date: 2026-06-01 23:30:00.000000

Hintergrund
-----------
Im Atlas-Pivot tauchen Wissensluecken auf, die externe Researcher
(Fachexperten, R&D-Team) tief recherchieren sollen — z.B.
"Schmerzassessment-Frequenz nach DNQP" oder "MD-Sanktionsbetrag bei
fehlendem Hygieneplan". Diese Fragen leben in einem GESCHUETZTEN
Admin-Bereich (NICHT fuer Endkunden) und werden mit 0..N PDFs/DOCX
beliefert (Research-Reports, Quellen, Expertenstandard-Excerpts).

Zwei Tabellen
-------------
1) ``research_questions``
   - id ist ein Slug (z.B. "schmerzassessment-dnqp") — bewusst KEINE
     auto-increment-Integer, damit IDs in Atlas-Code/Frontend stabil
     referenzierbar sind und nicht beim Neu-Seeden wandern.
   - ``atlas_pflicht_ids`` ist ein TEXT-Feld mit JSON-Array — wir
     halten es bewusst denormalisiert, weil Atlas-Pflicht-IDs Strings
     ohne DB-Foreign-Key sind (Atlas liegt nicht in der DB).
   - ``status`` defaultet auf ``offen`` und durchlaeuft den Lifecycle
     ``offen`` -> ``in-research`` -> ``abgeschlossen``.

2) ``research_uploads``
   - 1:N zu ``research_questions``, Cascade-Delete: wird eine Frage
     entsorgt, gehen ihre Uploads mit.
   - ``stored_path`` ist der opake Storage-Key (z.B.
     ``research/{q_id}/{ulid}.pdf``) — keine Path-Traversal-Surface,
     weil Pfade ausschliesslich Server-seitig konstruiert werden.
   - ``uploaded_by_user_id`` ist ON DELETE SET NULL, damit ein
     geloeschter User die Upload-Historie nicht zerstoert.

Auth-Hinweis (siehe CLAUDE.md)
------------------------------
Aktuell schuetzen wir die Endpoints pragmatisch mit
``require_role("inhaber","qmb")``. Eine echte User-Whitelist (z.B.
``is_admin``-Flag oder dedizierte Role ``rnd-researcher``) wird in einer
Folge-Migration nachgereicht — Datenmodell und API-Layer sind dafuer
schon vorbereitet (Audit-Spuren ``uploaded_by_user_id``).
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = '0054'
down_revision: Union[str, None] = '0053'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'research_questions',
        # Slug-PK — stabil, sprechend, in Atlas-Code referenzierbar.
        sa.Column('id', sa.String(length=120), primary_key=True),
        sa.Column('titel', sa.String(length=200), nullable=False),
        sa.Column('kategorie', sa.String(length=50), nullable=False),
        sa.Column('frage', sa.Text(), nullable=False),
        sa.Column('erwartete_quellen', sa.Text(), nullable=True),
        sa.Column('akzeptanzkriterien', sa.Text(), nullable=True),
        # JSON-Array der Atlas-Pflicht-IDs, die von der Antwort profitieren.
        sa.Column('atlas_pflicht_ids', sa.Text(), nullable=True),
        sa.Column('prioritaet', sa.String(length=10), nullable=False, server_default='p2'),
        sa.Column(
            'status',
            sa.String(length=20),
            nullable=False,
            server_default='offen',
        ),
        sa.Column(
            'created_at',
            sa.DateTime(),
            nullable=False,
            server_default=sa.text('CURRENT_TIMESTAMP'),
        ),
        sa.Column(
            'updated_at',
            sa.DateTime(),
            nullable=False,
            server_default=sa.text('CURRENT_TIMESTAMP'),
        ),
        sa.CheckConstraint(
            "status IN ('offen','in-research','abgeschlossen')",
            name='ck_research_questions_status',
        ),
        sa.CheckConstraint(
            "prioritaet IN ('p0','p1','p2')",
            name='ck_research_questions_prioritaet',
        ),
        sa.CheckConstraint(
            "kategorie IN ('klinisch','regulatorisch','technisch','atlas-coverage','fachlich')",
            name='ck_research_questions_kategorie',
        ),
    )
    op.create_index(
        'ix_research_questions_status',
        'research_questions',
        ['status'],
    )
    op.create_index(
        'ix_research_questions_prioritaet',
        'research_questions',
        ['prioritaet'],
    )

    op.create_table(
        'research_uploads',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column(
            'question_id',
            sa.String(length=120),
            sa.ForeignKey('research_questions.id', ondelete='CASCADE'),
            nullable=False,
        ),
        sa.Column('filename', sa.String(length=255), nullable=False),
        # Opaker Storage-Key — vom Server konstruiert, niemals aus Request.
        sa.Column('stored_path', sa.Text(), nullable=False),
        sa.Column('size_bytes', sa.Integer(), nullable=False),
        sa.Column('content_type', sa.String(length=100), nullable=False),
        sa.Column(
            'uploaded_by_user_id',
            sa.Integer(),
            sa.ForeignKey('users.id', ondelete='SET NULL'),
            nullable=True,
        ),
        sa.Column(
            'uploaded_at',
            sa.DateTime(),
            nullable=False,
            server_default=sa.text('CURRENT_TIMESTAMP'),
        ),
        sa.Column('notiz', sa.Text(), nullable=True),
    )
    op.create_index(
        'ix_research_uploads_question_id',
        'research_uploads',
        ['question_id'],
    )


def downgrade() -> None:
    op.drop_index('ix_research_uploads_question_id', table_name='research_uploads')
    op.drop_table('research_uploads')
    op.drop_index('ix_research_questions_prioritaet', table_name='research_questions')
    op.drop_index('ix_research_questions_status', table_name='research_questions')
    op.drop_table('research_questions')
