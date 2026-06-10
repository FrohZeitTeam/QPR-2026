"""SQLAlchemy-Models. Import side-effects registrieren alle Tabellen am Base.metadata."""

from app.models.organization import Organization
from app.models.user import User
from app.models.refresh_token import RefreshToken
from app.models.audit_log import AuditLog
from app.models.document import Document
from app.models.event import Event, EventAction
from app.models.checklist import ChecklistVersion, ChecklistAspect, ChecklistItem
from app.models.readiness import ReadinessAssessment, ReadinessAnswer, ReadinessAnswerEvidence
from app.models.org_readiness_summary import OrgReadinessSummary
from app.models.org_agreement import OrgAgreement
from app.models.password_reset_token import PasswordResetToken
from app.models.email_verification_token import EmailVerificationToken
from app.models.email_funnel import EmailFunnelSent
from app.models.md_funnel_send import MdFunnelSend
from app.models.staff_member import StaffMember
from app.models.mitarbeiter_weiterbildung import MitarbeiterWeiterbildung
from app.models.user_org_membership import UserOrgMembership
from app.models.intake import (
    IntakeQuestion,
    IntakeOption,
    IntakeOptionAction,
    IntakeResponse,
    OrgFact,
)
from app.models.digest import DigestSubscription, DigestLog
from app.models.case_plausibility import (
    CareCase,
    CaseChainLink,
    CasePlausibilityFinding,
)
from app.models.fachgespraech import FachgespraechSession, FachgespraechTurn
from app.models.ki_action_suggestion import KiActionSuggestion
from app.models.mappe_item import MappeItem
from app.models.mappe_share import MappeShare
from app.models.mappe_snapshot import MappeSnapshot
from app.models.org_pflicht_status import OrgPflichtStatus, OrgPflichtStatusHistory
from app.models.document_template_draft import DocumentTemplateDraft
from app.models.document_template_slot import DocumentTemplateSlot
from app.models.document_template_version import DocumentTemplateVersion
from app.models.stripe_webhook_event import StripeWebhookEvent
from app.models.stripe_plan import StripePlan
from app.models.auto_pilot_job import AutoPilotJob
from app.models.atlas_update import AtlasUpdate, OrgUpdateNotification
from app.models.chat_conversation import ChatConversation, ChatMessage
from app.models.import_batch import ImportBatch, ImportItem
from app.models.pflicht_delegation import PflichtDelegation
from app.models.refund_request import RefundRequest
from app.models.research_question import ResearchQuestion, ResearchUpload
from app.models.atlas_reife_override import AtlasReifeOverride
from app.models.atlas_reife_audit import AtlasReifeAudit

__all__ = [
    "Organization",
    "User",
    "RefreshToken",
    "AuditLog",
    "Document",
    "Event",
    "EventAction",
    "ChecklistVersion",
    "ChecklistAspect",
    "ChecklistItem",
    "ReadinessAssessment",
    "ReadinessAnswer",
    "ReadinessAnswerEvidence",
    "OrgReadinessSummary",
    "OrgAgreement",
    "PasswordResetToken",
    "EmailFunnelSent",
    "MdFunnelSend",
    "StaffMember",
    "MitarbeiterWeiterbildung",
    "UserOrgMembership",
    "IntakeQuestion",
    "IntakeOption",
    "IntakeOptionAction",
    "IntakeResponse",
    "OrgFact",
    "DigestSubscription",
    "DigestLog",
    "CareCase",
    "CaseChainLink",
    "CasePlausibilityFinding",
    "FachgespraechSession",
    "FachgespraechTurn",
    "KiActionSuggestion",
    "EmailVerificationToken",
    "MappeItem",
    "MappeShare",
    "MappeSnapshot",
    "OrgPflichtStatus",
    "OrgPflichtStatusHistory",
    "DocumentTemplateDraft",
    "DocumentTemplateSlot",
    "DocumentTemplateVersion",
    "StripeWebhookEvent",
    "StripePlan",
    "AutoPilotJob",
    "AtlasUpdate",
    "OrgUpdateNotification",
    "ChatConversation",
    "ChatMessage",
    "ImportBatch",
    "ImportItem",
    "PflichtDelegation",
    "RefundRequest",
    "ResearchQuestion",
    "ResearchUpload",
    "AtlasReifeOverride",
    "AtlasReifeAudit",
]
from app.models.pruefung_termin import PruefungTermin  # noqa: F401
