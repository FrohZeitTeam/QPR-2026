"""chat_conversations + chat_messages — Conversational Q&A (Issue #255).

Revision ID: 0049
Revises: 0048
Create Date: 2026-06-01 17:00:00.000000

Hintergrund
-----------
Issue #255: Inhaber/QMB sollen den QM-Atlas konversational befragen koennen
(„Was muss ich fuer Brandschutz tun?"). Anthropic Claude bekommt Tool-Use-
Zugriff auf vier Atlas-Funktionen (Pflichten-Liste, Detail, Org-Profil,
Org-Status) und antwortet faktisch begruendet, statt zu spekulieren.

Tabellen
--------
* ``chat_conversations`` — eine Session pro „Thema". ``titel`` wird aus der
  ersten User-Nachricht abgeleitet (UI-Helfer); ``org_id`` ist nicht-null und
  immer aus ``ctx.org_id`` (NIE Body/Path) — kein Cross-Tenant-Leak.
* ``chat_messages`` — Append-only-Log: ``role`` in {user, assistant},
  optionales JSON ``tool_calls`` (Liste von {tool, input, result-Summary})
  fuer die Transparenz-Anzeige „KI prueft: get_pflicht_detail(P-051)".
  ``content`` wird vor dem Schreiben durch ``html_sanitizer`` gefiltert,
  damit boeswillige Anthropic-Antworten (theoretisch) keine
  ``<script>``-Tags in spaeteren Renderpfaden auslosen koennen.

Tenant-Isolation
----------------
Beide Tabellen tragen ``org_id`` als FK mit CASCADE. Die API liest die Org
NUR aus ``ctx.org_id`` (Cookie-Session) — Conversation-/Message-Lookup
filtert IMMER zusaetzlich gegen ``org_id``. Eine fremde conversation_id
liefert 404 (existenz-verbergend, wie der uebrige Tenant-Schutz).

Revisions-Kette
---------------
Linear: 0046 → 0047 → 0048 → 0049. Wie bei Welle 4 wird die Kette ggf.
nachtraeglich linearisiert, falls die Parallel-Issues #253/#254 anders
nummeriert mergen.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0049'
down_revision: Union[str, None] = '0048'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'chat_conversations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('org_id', sa.Integer(), nullable=False),
        # Wer hat die Conversation gestartet — fuer Audit/Filterung.
        sa.Column('user_id', sa.Integer(), nullable=True),
        # Kurz-Titel (max 200) — aus erster User-Message abgeleitet.
        sa.Column('titel', sa.String(length=200), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ['org_id'], ['organizations.id'], ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(
            ['user_id'], ['users.id'], ondelete='SET NULL',
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_chat_conversations_id', 'chat_conversations', ['id'],
    )
    op.create_index(
        'ix_chat_conversations_org_id', 'chat_conversations', ['org_id'],
    )
    op.create_index(
        'ix_chat_conversations_updated_at',
        'chat_conversations', ['updated_at'],
    )

    op.create_table(
        'chat_messages',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('conversation_id', sa.Integer(), nullable=False),
        # Org-Denormalisierung — vereinfacht Tenant-Filter im Repo (1 JOIN gespart)
        # und macht versehentliche Cross-Tenant-Selects im SQL sofort sichtbar.
        sa.Column('org_id', sa.Integer(), nullable=False),
        sa.Column('role', sa.String(length=16), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        # Liste von {tool, input, summary} — zeigt das Frontend als
        # „KI prueft: get_pflicht_detail(P-051)" an. Optional.
        sa.Column('tool_calls', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ['conversation_id'], ['chat_conversations.id'], ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(
            ['org_id'], ['organizations.id'], ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_chat_messages_id', 'chat_messages', ['id'],
    )
    op.create_index(
        'ix_chat_messages_conversation_id',
        'chat_messages', ['conversation_id'],
    )
    op.create_index(
        'ix_chat_messages_org_id', 'chat_messages', ['org_id'],
    )


def downgrade() -> None:
    op.drop_index('ix_chat_messages_org_id', table_name='chat_messages')
    op.drop_index(
        'ix_chat_messages_conversation_id', table_name='chat_messages',
    )
    op.drop_index('ix_chat_messages_id', table_name='chat_messages')
    op.drop_table('chat_messages')

    op.drop_index(
        'ix_chat_conversations_updated_at', table_name='chat_conversations',
    )
    op.drop_index(
        'ix_chat_conversations_org_id', table_name='chat_conversations',
    )
    op.drop_index(
        'ix_chat_conversations_id', table_name='chat_conversations',
    )
    op.drop_table('chat_conversations')
