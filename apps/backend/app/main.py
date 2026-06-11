import os

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.api.auth import router as auth_router
from app.api.auto_pilot import router as auto_pilot_router
from app.api.digest import router as digest_router
from app.api.billing import router as billing_router
from app.api.cases import router as cases_router
from app.api.catalog import router as catalog_router
from app.api.cockpit import router as cockpit_router
from app.api.atlas_public import router as atlas_public_router
from app.api.branding import router as branding_router
from app.api.cockpit_atlas import router as cockpit_atlas_router
from app.api.cockpit_chat import router as cockpit_chat_router
from app.api.config import router as config_router
from app.api.cockpit_document_drafts import router as cockpit_document_drafts_router
from app.api.delegations import router as delegations_router
from app.api.document_drafts import router as document_drafts_router
from app.api.document_template_slots import router as document_template_slots_router
from app.api.document_template_versions import router as document_template_versions_router
from app.api.documents import router as documents_router
from app.api.email_prefs import (
    router as email_prefs_router,
    me_router as me_email_prefs_router,
)
from app.api.bestellungen import router as bestellungen_router
from app.api.protokolle import router as protokolle_router
from app.api.pruefung import router as pruefung_router
from app.api.staff import router as staff_router
from app.api.stripe_webhook import router as stripe_webhook_router
from app.api.weiterbildungen import router as weiterbildungen_router
from app.api.events import router as events_router
from app.api.fachgespraech import router as fachgespraech_router
from app.api.facts import router as facts_router
from app.api.generator import router as generator_router
from app.api.health_backup import router as health_backup_router
from app.api.import_dokumente import router as import_dokumente_router
from app.api.intake import router as intake_router
from app.api.mappe import router as mappe_router
from app.api.mappe_custom_sections import router as mappe_custom_sections_router
from app.api.mappe_items import router as mappe_items_router
from app.api.mappe_snapshots import router as mappe_snapshots_router
from app.api.me import router as me_router
from app.api.org import router as org_router
from app.api.portfolio import router as portfolio_router
from app.api.readiness import router as readiness_router
from app.api.atlas_admin import router as atlas_admin_router
from app.api.atlas_reife_audit import router as atlas_reife_audit_router
from app.api.research_questions import router as research_questions_router
from app.api.seal import router as seal_router
from app.api.updates import router as updates_router
from app.api.voice_memo import router as voice_memo_router
from app.core.logging import configure_logging, get_logger
from app.core.middleware import BodySizeLimitMiddleware, SecurityHeadersMiddleware
from app.core.rate_limit import limiter
from app.core.settings import settings

configure_logging()
logger = get_logger("app")

if settings.sentry_dsn:
    import re as _re

    import sentry_sdk
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

    # PII-Scrubbing: SqlalchemyIntegration kann SQL-Bindings ins Event packen.
    # Wir filtern solche Keys vor dem Versand an Sentry.
    _PII_KEYS = _re.compile(
        r"(password|secret|token|cookie|authorization|"
        r"app[-_ ]?password|api[-_ ]?key)",
        _re.IGNORECASE,
    )

    def _scrub(value):
        if isinstance(value, dict):
            return {
                k: ("[scrubbed]" if _PII_KEYS.search(k) else _scrub(v))
                for k, v in value.items()
            }
        if isinstance(value, list):
            return [_scrub(v) for v in value]
        return value

    def _before_send(event, hint):
        return _scrub(event)

    # Release-Tag: settings.sentry_release > GIT_SHA-Env > "unknown".
    # GIT_SHA wird von docker-compose.prod.yml als Build-/Container-Label
    # injiziert; ohne Tag waeren Crash-Issues nicht eindeutig einer Version
    # zuzuordnen, was die Diagnose von Restart-Loops massiv erschwert.
    _release_tag = (
        settings.sentry_release
        or os.environ.get("GIT_SHA")
        or "unknown"
    )

    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.sentry_environment,
        release=_release_tag,
        traces_sample_rate=settings.sentry_traces_sample_rate,
        send_default_pii=False,
        before_send=_before_send,
        integrations=[FastApiIntegration(), SqlalchemyIntegration()],
    )
    # Tags global setzen, damit jedes Event (auch capture_message) den
    # Release-Bezug haelt — Alert-Regel "neuer release X taucht > N-mal in
    # 10 min auf" wird damit zuverlaessig ausgeloest.
    sentry_sdk.set_tag("release", _release_tag)
    sentry_sdk.set_tag("git_sha", os.environ.get("GIT_SHA", "unknown"))

app = FastAPI(
    title="QM-Cockpit API",
    description="QM-Cockpit für Pflege- und Betreuungsdienste — Backend",
    version="0.1.0",
)
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def _rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"detail": "Zu viele Anfragen — bitte gleich nochmal versuchen"},
    )


@app.exception_handler(RecursionError)
async def _recursion_error_handler(request: Request, exc: RecursionError):
    return JSONResponse(
        status_code=422,
        content={"detail": "Anfrage konnte nicht verarbeitet werden (zu tief verschachtelt)"},
    )


@app.exception_handler(Exception)
async def _unhandled_exception_handler(request: Request, exc: Exception):
    """Globaler Fallback: meldet *jede* unerwartete Exception an Sentry,
    bevor FastAPI das 500-Default zurueckgibt.

    Hintergrund: ohne explizites capture verschluckte die FastAPI-Default-
    Behandlung manche Exceptions, die nicht durch die SentryAsgiMiddleware
    propagierten (z. B. innerhalb der StreamingResponse-Iteration). Das war
    der Grund, warum der 7h-Restart-Loop in Sentry unsichtbar war.
    """
    if settings.sentry_dsn:
        try:
            import sentry_sdk

            with sentry_sdk.push_scope() as scope:
                scope.set_tag("where", "global_handler")
                scope.set_tag("path", request.url.path)
                scope.set_tag("method", request.method)
                sentry_sdk.capture_exception(exc)
        except Exception:
            # Sentry-Versand darf den Response-Pfad nie killen.
            logger.exception("sentry_capture_failed")
    logger.error(
        "unhandled_exception",
        exc_type=type(exc).__name__,
        path=request.url.path,
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Interner Serverfehler"},
    )


_cors_origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(BodySizeLimitMiddleware, max_bytes=25 * 1024 * 1024)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(SlowAPIMiddleware)

app.include_router(auth_router)
app.include_router(auto_pilot_router)
app.include_router(digest_router)
app.include_router(billing_router)
app.include_router(cases_router)
app.include_router(catalog_router)
app.include_router(cockpit_router)
app.include_router(cockpit_atlas_router)
app.include_router(cockpit_chat_router)
app.include_router(atlas_public_router)
app.include_router(config_router)
app.include_router(documents_router)
app.include_router(document_drafts_router)
app.include_router(document_template_slots_router)
app.include_router(document_template_versions_router)
app.include_router(cockpit_document_drafts_router)
app.include_router(delegations_router)
app.include_router(email_prefs_router)
app.include_router(me_email_prefs_router)
app.include_router(staff_router)
app.include_router(bestellungen_router)
app.include_router(protokolle_router)
app.include_router(pruefung_router)
app.include_router(stripe_webhook_router)
app.include_router(weiterbildungen_router)
app.include_router(events_router)
app.include_router(fachgespraech_router)
app.include_router(facts_router)
app.include_router(generator_router)
app.include_router(health_backup_router)
app.include_router(import_dokumente_router)
app.include_router(intake_router)
app.include_router(mappe_router)
app.include_router(mappe_items_router)
app.include_router(mappe_custom_sections_router)
app.include_router(mappe_snapshots_router)
app.include_router(me_router)
app.include_router(org_router)
app.include_router(portfolio_router)
app.include_router(readiness_router)
app.include_router(research_questions_router)
app.include_router(atlas_admin_router)
app.include_router(atlas_reife_audit_router)
app.include_router(seal_router)
app.include_router(branding_router)
app.include_router(updates_router)
app.include_router(voice_memo_router)


@app.get("/", include_in_schema=False)
def root() -> dict:
    return {"service": "qpr-2026"}


@app.get("/health")
def health(response: Response) -> dict:
    """Strenger Healthcheck (Issue: 7h-Restart-Loop blieb unbemerkt).

    Prüft aktiv DB-Connectivity UND Atlas-Geladen-Status. Liefert HTTP 503,
    wenn eines der beiden fehlt — Docker-Healthcheck und externe Uptime-
    Monitore können daran automatisch erkennen, dass der Container kaputt
    ist. Vorher gab dieselbe Route immer 200 zurück, solange der Prozess
    irgendwie lief — Crash-Loops blieben dadurch lokal.
    """
    # 1) DB-Roundtrip — billig, aber catcht Connection-Pool/DSN-/Migrationen-
    # Probleme zuverlässig.
    db_ok = False
    db_error: str | None = None
    try:
        from app.db.session import SessionLocal

        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
        db_ok = True
    except Exception as exc:
        db_error = type(exc).__name__

    # 2) Atlas — wird beim Startup geladen. Ohne ihn ist die App funktional
    # leer; sichtbar machen statt verstecken.
    atlas_info: dict = {"loaded": False}
    repo = getattr(app.state, "atlas_repo", None)
    if repo is not None:
        atlas_info = {
            "loaded": True,
            "version": repo.version,
            "pflichten_count": len(repo.pflichten),
            "master_pflichten": len(repo.master_pflichten),  # ADR 0005: live-gefiltert
            "master_pflichten_inkl_entwurf": len(repo.get_all_including_entwurf()),
            "reife_filter_mode": repo.reife_filter_mode,
            "reife_stats": repo.reife_stats(),
            "snapshot_date": repo.version_meta.get("date", "unknown"),
            "schema_version": repo.version_meta.get("schema_version", "unknown"),
        }

    healthy = db_ok and atlas_info["loaded"]
    if not healthy:
        response.status_code = 503
        # Crash-Detector: jeder fehlgeschlagene Healthcheck ist ein
        # error-Level-Sentry-Event (kein info), damit die Alert-Regel
        # "neue error-Issues in 5 min" sofort eine Mail ausloest.
        if settings.sentry_dsn:
            try:
                import sentry_sdk

                with sentry_sdk.push_scope() as scope:
                    scope.set_tag("where", "health_check")
                    scope.set_tag("db_ok", str(db_ok).lower())
                    scope.set_tag("atlas_loaded", str(atlas_info["loaded"]).lower())
                    scope.set_extra("db_error", db_error)
                    scope.set_extra("atlas_info", atlas_info)
                    sentry_sdk.capture_message(
                        "health_check_failed",
                        level="error",
                    )
            except Exception:
                logger.exception("sentry_capture_failed")

    payload: dict = {
        "status": "ok" if healthy else "degraded",
        "version": "0.1.0",
        "db": {"ok": db_ok, **({"error": db_error} if db_error else {})},
        "atlas": atlas_info,
    }
    return payload


@app.on_event("startup")
def _load_atlas_on_boot() -> None:
    """Lädt den Atlas (Issue #245) in app.state.atlas_repo.

    Bei Schema-Fehlern: NICHT abbrechen (sonst startet die App nicht), aber
    in app.state.atlas_repo=None markieren. /health zeigt loaded=False.
    """
    from app.atlas import load_atlas
    try:
        repo = load_atlas(strict=False)
        app.state.atlas_repo = repo
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(
            "Atlas-Boot fehlgeschlagen — App läuft ohne Atlas: %s", e,
        )
        app.state.atlas_repo = None
        return

    # Issue #276 — Diff gegen letzten gespeicherten Atlas-Snapshot, ggf.
    # broadcast() fuer alle Orgs. Service ist tolerant: ohne Version-Pin
    # passiert nichts; DB-Fehler werden geschluckt, damit das Booten nie
    # an einem Push-Detail haengen bleibt.
    try:
        from app.db.session import SessionLocal
        from app.services import atlas_reife_audit as _reife_audit
        from app.services import atlas_update_service
        db = SessionLocal()
        try:
            atlas_update_service.detect_and_broadcast(db, atlas_repo=repo)
            # Sprint-3 Reife-Audit-Hook: nach jedem Atlas-Reload pruefen wir,
            # ob sich ein Reifegrad gegenueber dem Audit-Stand veraendert
            # hat. Aenderungen werden mit user_id=None + grund='atlas-sync'
            # festgehalten, damit der Trail vollstaendig bleibt — auch wenn
            # der Wechsel von der YAML-Pipeline und nicht vom Admin kam.
            _reife_audit.sync_reife_changes(db, atlas_repo=repo)
        finally:
            db.close()
    except Exception as e:
        # Bewusst error, NICHT warning: bei Multi-Worker-Boot kann ein Race
        # auf uq_atlas_updates_version auftreten. Die UNIQUE-Constraint
        # schuetzt die Datenintegritaet, aber wir wollen lautstark sehen,
        # wenn die erste-Boot-Baseline doppelt geschrieben werden wollte.
        import logging
        logging.getLogger(__name__).error(
            "Atlas-Update-Broadcast fehlgeschlagen — wird beim naechsten "
            "Boot erneut versucht: %s", e, exc_info=True,
        )


_INSECURE_SECRETS = frozenset({"", "change-me", "changeme", "secret", "dev", "test"})

# slowapi-Storage-URIs, die NICHT prozess-übergreifend sind.
# (memory:// = Per-Prozess, leer = Default → memory://)
_LOCAL_LIMITER_STORAGES = frozenset({"", "memory://", "memory:"})


def _detect_worker_count() -> int:
    """Liest die uvicorn-Worker-Zahl aus der Umgebung.

    Erkennt die Standard-uvicorn-Variable UVICORN_WORKERS sowie das im
    Prod-Entrypoint genutzte QPR_WORKERS. Gibt 1 zurück, wenn weder
    gesetzt noch parsebar.
    """
    for name in ("UVICORN_WORKERS", "QPR_WORKERS"):
        raw = os.environ.get(name)
        if not raw:
            continue
        try:
            value = int(raw)
        except ValueError:
            continue
        if value > 0:
            return value
    return 1


def _require_central_limiter_storage_for_workers() -> None:
    """Fail-fast, wenn workers>1 ohne zentralen slowapi-Storage starten.

    Hintergrund (Issue #217): Mit dem Default-Storage "memory://" hält jeder
    uvicorn-Worker einen eigenen Counter — das eingestellte Login-Limit
    von z. B. 5/Minute wird so effektiv zu N×5/Minute. In Prod (mehrere
    Worker hinter dem Reverse-Proxy) MUSS daher ein gemeinsamer Storage
    (Redis o. Ä.) konfiguriert sein.
    """
    workers = _detect_worker_count()
    if workers <= 1:
        return
    storage_uri = (settings.limiter_storage_uri or "").strip().lower()
    if storage_uri in _LOCAL_LIMITER_STORAGES:
        raise RuntimeError(
            "Rate-Limit-Storage ist 'memory://' (per-Prozess), aber es laufen "
            f"{workers} uvicorn-Worker (UVICORN_WORKERS/QPR_WORKERS). "
            "Damit hält jeder Worker eigene Counter und das konfigurierte "
            "Limit wird effektiv ver-N-facht. Bitte LIMITER_STORAGE_URI auf "
            "einen zentralen Storage setzen (z. B. redis://redis:6379/0) — "
            "siehe infra/prod/docker-compose.prod.yml."
        )


def _require_production_hardening() -> None:
    """Refuse to boot a production environment with insecure defaults."""
    env = (settings.sentry_environment or "").lower()
    is_prod = env in {"prod", "production", "live"}

    if settings.secret_key in _INSECURE_SECRETS or len(settings.secret_key) < 32:
        msg = (
            "SECRET_KEY ist nicht (sicher) gesetzt. Mindestens 32 zufällige "
            "Zeichen, niemals einen der Defaults verwenden."
        )
        if is_prod:
            raise RuntimeError(msg)
        logger.warning("insecure_secret_key", detail=msg)

    if is_prod and not settings.cookie_secure:
        raise RuntimeError(
            "cookie_secure=False in production — Cookies würden über HTTP "
            "fliegen. Bitte QPR_COOKIE_SECURE=true setzen."
        )

    if is_prod and settings.sql_echo:
        raise RuntimeError(
            "sql_echo=True in production — SQL-Werte landen im Log. Deaktivieren."
        )

    # CORS-Wildcard mit Credentials ist im Browser zwar bereits geblockt,
    # aber wir wollen den Defekt nicht überhaupt schippen.
    if "*" in _cors_origins:
        raise RuntimeError(
            "cors_origins enthält '*' — inkompatibel mit credentialed Cookies. "
            "Explizite Origins angeben (CSV in QPR_CORS_ORIGINS)."
        )


@app.on_event("startup")
def on_startup() -> None:
    _require_production_hardening()
    _require_central_limiter_storage_for_workers()
    logger.info("qpr_backend_started", env=settings.sentry_environment)
    # Lifecycle-Breadcrumb (Issue: 7h-Restart-Loop blieb unbemerkt).
    # info-Level reicht hier — die Alert-Regel zaehlt Starts in 10 min,
    # ein Restart-Loop wird also auch ohne error-Level sichtbar.
    if settings.sentry_dsn:
        try:
            import sentry_sdk

            sentry_sdk.capture_message(
                "backend_startup_complete",
                level="info",
            )
        except Exception:
            logger.exception("sentry_capture_failed")


@app.on_event("startup")
def _bootstrap_admin_users() -> None:
    """Setzt ``users.is_admin=True`` fuer alle Mails aus ``ADMIN_EMAILS``.

    Laeuft NACH Atlas-Load + Hardening-Checks. Idempotent — wiederholte Starts
    bumpen nichts. Fehler werden geschluckt, damit der Bootstrap die App nicht
    am Start hindert (Fehlende ENV ist explizit erlaubt und liefert 0).
    """
    if not settings.admin_emails:
        return
    try:
        from app.db.session import SessionLocal
        from app.services import admin_bootstrap

        with SessionLocal() as db:
            promoted = admin_bootstrap.ensure_admin_users(db)
        if promoted:
            logger.info("admin_bootstrap_complete", promoted=promoted)
    except Exception as e:
        logger.error(
            "admin_bootstrap_failed",
            error=type(e).__name__,
            detail=str(e),
        )


@app.on_event("shutdown")
def on_shutdown() -> None:
    """Sauberer Shutdown-Marker. warning-Level, weil ein Shutdown im
    Steady-State nicht passieren sollte — Restart-Loop wird so eindeutig
    in Sentry sichtbar (alle 60 s ein warning-Event)."""
    logger.warning("qpr_backend_shutdown", env=settings.sentry_environment)
    if settings.sentry_dsn:
        try:
            import sentry_sdk

            sentry_sdk.capture_message(
                "backend_shutdown",
                level="warning",
            )
            # Flush blockiert max 2 s — verhindert, dass das Event beim
            # SIGTERM verloren geht.
            sentry_sdk.flush(timeout=2.0)
        except Exception:
            logger.exception("sentry_capture_failed")
