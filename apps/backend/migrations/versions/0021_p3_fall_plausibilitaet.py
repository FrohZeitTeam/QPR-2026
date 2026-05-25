"""P3 Fall-/Plausibilitäts-Modul (R2): care_cases + case_chain_links + findings

Drei neue Tabellen für das Fall-/Plausibilitäts-Modul (Projekt P3). Strikt
additiv — keine Bestandstabelle wird verändert, kein Datenrückbau. Downgrade
dropt nur die neuen Tabellen.

  care_cases                  — versorgte Person (pseudonym), Fall-Ebene
  case_chain_links            — Wirksamkeits-Kette je Fall × QB-Aspekt × Glied
  case_plausibility_findings  — abgeleitete Plausibilitäts-Befunde (Cache)

Datenschutz: keine Klardaten-Felder — nur Pseudonyme (person_ref) + pseudonym-
sichere Freitexte (note, begruendung). Validierung server-seitig in den Schemas.

Revision ID: 0021
Revises: 0020
Create Date: 2026-05-25 09:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0021'
down_revision: Union[str, None] = '0020'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── care_cases ──────────────────────────────────────────────────────────────
    op.create_table(
        'care_cases',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('public_token', sa.String(length=32), nullable=False),
        sa.Column(
            'org_id',
            sa.Integer(),
            sa.ForeignKey('organizations.id', ondelete='RESTRICT'),
            nullable=False,
        ),
        sa.Column('pruefteil', sa.String(length=4), nullable=False, server_default='1a'),
        # PSEUDONYM — niemals Klardaten.
        sa.Column('person_ref', sa.String(length=40), nullable=False),
        sa.Column('mobilitaet', sa.String(length=20), nullable=True),
        sa.Column('kognition', sa.String(length=20), nullable=True),
        sa.Column('hkp_aufwand', sa.String(length=20), nullable=True),
        sa.Column(
            'in_musterstichprobe', sa.Boolean(), nullable=False, server_default=sa.false()
        ),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='aktiv'),
        sa.Column(
            'created_by_user_id',
            sa.Integer(),
            sa.ForeignKey('users.id'),
            nullable=True,
        ),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("pruefteil IN ('1a','1b')", name='ck_care_case_pruefteil'),
        sa.CheckConstraint("status IN ('aktiv','archiviert')", name='ck_care_case_status'),
        sa.CheckConstraint(
            "mobilitaet IS NULL OR mobilitaet IN ('mobil','eingeschr','immobil')",
            name='ck_care_case_mobilitaet',
        ),
        sa.CheckConstraint(
            "kognition IS NULL OR kognition IN ('unauffaellig','leicht_mittel','schwer')",
            name='ck_care_case_kognition',
        ),
        sa.CheckConstraint(
            "hkp_aufwand IS NULL OR hkp_aufwand IN ('keiner','gering','hoch')",
            name='ck_care_case_hkp_aufwand',
        ),
        sa.UniqueConstraint('public_token', name='uq_care_cases_public_token'),
    )
    op.create_index('ix_care_cases_org_id', 'care_cases', ['org_id'])
    op.create_index('ix_care_cases_public_token', 'care_cases', ['public_token'], unique=True)
    op.create_index('ix_care_cases_org_status', 'care_cases', ['org_id', 'status'])

    # ── case_chain_links ────────────────────────────────────────────────────────
    op.create_table(
        'case_chain_links',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column(
            'org_id',
            sa.Integer(),
            sa.ForeignKey('organizations.id', ondelete='RESTRICT'),
            nullable=False,
        ),
        sa.Column(
            'case_id',
            sa.Integer(),
            sa.ForeignKey('care_cases.id', ondelete='CASCADE'),
            nullable=False,
        ),
        sa.Column('qb_key', sa.String(length=8), nullable=False),
        sa.Column('aspect_code', sa.String(length=20), nullable=False),
        sa.Column('item_code', sa.String(length=20), nullable=True),
        sa.Column('glied', sa.String(length=20), nullable=False),
        sa.Column('signal', sa.String(length=10), nullable=False, server_default='offen'),
        sa.Column(
            'signal_strang',
            sa.String(length=20),
            nullable=False,
            server_default='ergebnisqualitaet',
        ),
        sa.Column(
            'belegt_durch_event_id',
            sa.Integer(),
            sa.ForeignKey('events.id', ondelete='SET NULL'),
            nullable=True,
        ),
        sa.Column('note', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "qb_key IN ('QB1','QB2','QB3','QB4','QB5')", name='ck_chain_qb_key'
        ),
        sa.CheckConstraint(
            "glied IN ('bedarf','planung','durchfuehrung','wirksamkeit','nachsteuerung')",
            name='ck_chain_glied',
        ),
        sa.CheckConstraint(
            "signal IN ('stark','teil','offen','nz')", name='ck_chain_signal'
        ),
        sa.CheckConstraint(
            "signal_strang IN ('ergebnisqualitaet','schutz','info')",
            name='ck_chain_signal_strang',
        ),
        sa.UniqueConstraint(
            'case_id', 'aspect_code', 'glied', name='uq_chain_case_aspect_glied'
        ),
    )
    op.create_index('ix_case_chain_links_org_id', 'case_chain_links', ['org_id'])
    op.create_index('ix_case_chain_links_case_id', 'case_chain_links', ['case_id'])
    op.create_index('ix_chain_case_qb', 'case_chain_links', ['case_id', 'qb_key'])
    op.create_index('ix_chain_org', 'case_chain_links', ['org_id'])

    # ── case_plausibility_findings ────────────────────────────────────────────────
    op.create_table(
        'case_plausibility_findings',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column(
            'org_id',
            sa.Integer(),
            sa.ForeignKey('organizations.id', ondelete='RESTRICT'),
            nullable=False,
        ),
        sa.Column(
            'case_id',
            sa.Integer(),
            sa.ForeignKey('care_cases.id', ondelete='CASCADE'),
            nullable=False,
        ),
        sa.Column('regel_code', sa.String(length=40), nullable=False),
        sa.Column('qb_key', sa.String(length=8), nullable=False),
        sa.Column('aspect_code', sa.String(length=20), nullable=False),
        sa.Column('item_code', sa.String(length=20), nullable=True),
        sa.Column('schwere', sa.String(length=10), nullable=False),
        sa.Column('signal_strang', sa.String(length=20), nullable=False),
        sa.Column('begruendung', sa.Text(), nullable=False),
        sa.Column('vertretbar', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "qb_key IN ('QB1','QB2','QB3','QB4','QB5')", name='ck_finding_qb_key'
        ),
        sa.CheckConstraint(
            "schwere IN ('hinweis','risiko','schwer')", name='ck_finding_schwere'
        ),
        sa.CheckConstraint(
            "signal_strang IN ('ergebnisqualitaet','schutz','info')",
            name='ck_finding_signal_strang',
        ),
    )
    op.create_index(
        'ix_case_plausibility_findings_org_id', 'case_plausibility_findings', ['org_id']
    )
    op.create_index(
        'ix_case_plausibility_findings_case_id', 'case_plausibility_findings', ['case_id']
    )
    op.create_index('ix_finding_case', 'case_plausibility_findings', ['case_id'])


def downgrade() -> None:
    op.drop_index('ix_finding_case', table_name='case_plausibility_findings')
    op.drop_index(
        'ix_case_plausibility_findings_case_id', table_name='case_plausibility_findings'
    )
    op.drop_index(
        'ix_case_plausibility_findings_org_id', table_name='case_plausibility_findings'
    )
    op.drop_table('case_plausibility_findings')

    op.drop_index('ix_chain_org', table_name='case_chain_links')
    op.drop_index('ix_chain_case_qb', table_name='case_chain_links')
    op.drop_index('ix_case_chain_links_case_id', table_name='case_chain_links')
    op.drop_index('ix_case_chain_links_org_id', table_name='case_chain_links')
    op.drop_table('case_chain_links')

    op.drop_index('ix_care_cases_org_status', table_name='care_cases')
    op.drop_index('ix_care_cases_public_token', table_name='care_cases')
    op.drop_index('ix_care_cases_org_id', table_name='care_cases')
    op.drop_table('care_cases')
