from __future__ import annotations

from pydantic import BaseModel


class GeneratorVariantInfo(BaseModel):
    key: str
    label: str
    fillable: bool = False
    docx: bool = True


class GeneratorTemplateResponse(BaseModel):
    id: str
    title: str
    doc_type: str
    qb_key: str | None
    classification: str
    description: str
    extra_fields: list[dict]
    variants: list[GeneratorVariantInfo] = []


class GenerateRequest(BaseModel):
    template_id: str
    context: dict | None = None
    assessment_id: int | None = None
    answer_id: int | None = None
    # Schutz vor stillem Datenverlust (#39): existiert bereits ein FREIGEGEBENES
    # (oder in Prüfung/abgelaufenes) Dokument derselben Vorlage, wird es NICHT
    # still ersetzt. Mit overwrite=True wird stattdessen eine neue Version in
    # derselben Dokumentgruppe erzeugt (Versionskette bleibt erhalten).
    overwrite: bool = False
