"""Intake-Schema (Redesign AP1): intake_questions/options/option_actions/responses + org_facts

Additiv — keine Bestandstabelle wird verändert. Items ohne intake_questions
bleiben Legacy. Siehe docs/redesign-plan/01-architektur.md §1–§2.

Revision ID: 0017
Revises: 0016
Create Date: 2026-05-24 16:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0017'
down_revision: Union[str, None] = '0016'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── intake_questions ────────────────────────────────────────────────────
    op.create_table(
        'intake_questions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('item_id', sa.Integer(), sa.ForeignKey('checklist_items.id', ondelete='CASCADE'), nullable=False),
        sa.Column('question_key', sa.String(length=32), nullable=False),
        sa.Column('prompt', sa.Text(), nullable=False),
        sa.Column('help_text', sa.Text(), nullable=True),
        sa.Column('input_kind', sa.String(length=16), nullable=False, server_default='single'),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('fact_key', sa.String(length=64), nullable=True),
        sa.Column('required', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.CheckConstraint("input_kind IN ('single','multi','scale','freetext_struct')", name='ck_intake_question_input_kind'),
        sa.UniqueConstraint('item_id', 'question_key', name='uq_intake_question_item_key'),
    )
    op.create_index('ix_intake_questions_item_id', 'intake_questions', ['item_id'])

    # ── intake_options ──────────────────────────────────────────────────────
    op.create_table(
        'intake_options',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('question_id', sa.Integer(), sa.ForeignKey('intake_questions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('option_key', sa.String(length=40), nullable=False),
        sa.Column('label', sa.Text(), nullable=False),
        sa.Column('signal', sa.String(length=8), nullable=False),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('is_default_nz', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('helptext', sa.Text(), nullable=True),
        sa.CheckConstraint("signal IN ('stark','teil','offen','nz')", name='ck_intake_option_signal'),
        sa.UniqueConstraint('question_id', 'option_key', name='uq_intake_option_question_key'),
    )
    op.create_index('ix_intake_options_question_id', 'intake_options', ['question_id'])

    # ── intake_option_actions ───────────────────────────────────────────────
    op.create_table(
        'intake_option_actions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('option_id', sa.Integer(), sa.ForeignKey('intake_options.id', ondelete='CASCADE'), nullable=False),
        sa.Column('action_kind', sa.String(length=12), nullable=False),
        sa.Column('target', sa.String(length=120), nullable=False),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default='0'),
        sa.CheckConstraint("action_kind IN ('dokument','prozess','nachweis')", name='ck_intake_option_action_kind'),
    )
    op.create_index('ix_intake_option_actions_option_id', 'intake_option_actions', ['option_id'])

    # ── intake_responses (tenant-scoped) ──────────────────────────────────────
    op.create_table(
        'intake_responses',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('org_id', sa.Integer(), sa.ForeignKey('organizations.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('assessment_id', sa.Integer(), sa.ForeignKey('readiness_assessments.id', ondelete='CASCADE'), nullable=False),
        sa.Column('question_id', sa.Integer(), sa.ForeignKey('intake_questions.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('selected_option_ids', sa.JSON(), nullable=False),
        sa.Column('scale_value', sa.Integer(), nullable=True),
        sa.Column('freetext', sa.Text(), nullable=True),
        sa.Column('derived_signal', sa.String(length=8), nullable=True),
        sa.Column('answered_by_user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('answered_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('assessment_id', 'question_id', name='uq_intake_response_assessment_question'),
    )
    op.create_index('ix_intake_responses_org_id', 'intake_responses', ['org_id'])
    op.create_index('ix_intake_responses_assessment_id', 'intake_responses', ['assessment_id'])
    op.create_index('ix_intake_responses_question_id', 'intake_responses', ['question_id'])

    # ── org_facts (Profil-Speicher) ───────────────────────────────────────────
    op.create_table(
        'org_facts',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('org_id', sa.Integer(), sa.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('fact_key', sa.String(length=64), nullable=False),
        sa.Column('value_json', sa.JSON(), nullable=True),
        sa.Column('source', sa.String(length=16), nullable=False),
        sa.Column('source_ref_id', sa.Integer(), nullable=True),
        sa.Column('confidence', sa.String(length=8), nullable=False, server_default='explizit'),
        sa.Column('valid_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint("source IN ('intake','stammdaten','staff','event','doc','manuell','inferiert')", name='ck_org_fact_source'),
        sa.CheckConstraint("confidence IN ('explizit','abgeleitet')", name='ck_org_fact_confidence'),
        sa.UniqueConstraint('org_id', 'fact_key', name='uq_org_fact_org_key'),
    )
    op.create_index('ix_org_facts_org_id', 'org_facts', ['org_id'])


def downgrade() -> None:
    op.drop_index('ix_org_facts_org_id', table_name='org_facts')
    op.drop_table('org_facts')
    op.drop_index('ix_intake_responses_question_id', table_name='intake_responses')
    op.drop_index('ix_intake_responses_assessment_id', table_name='intake_responses')
    op.drop_index('ix_intake_responses_org_id', table_name='intake_responses')
    op.drop_table('intake_responses')
    op.drop_index('ix_intake_option_actions_option_id', table_name='intake_option_actions')
    op.drop_table('intake_option_actions')
    op.drop_index('ix_intake_options_question_id', table_name='intake_options')
    op.drop_table('intake_options')
    op.drop_index('ix_intake_questions_item_id', table_name='intake_questions')
    op.drop_table('intake_questions')
