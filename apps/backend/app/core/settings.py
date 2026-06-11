from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    database_url: str = "sqlite:///./qpr_local.db"

    # JWT
    secret_key: str = "change-me"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 30
    jwt_algorithm: str = "HS256"

    # Cookies
    access_cookie_name: str = "qpr_access"
    refresh_cookie_name: str = "qpr_refresh"
    # Secure-by-default: Cookies nur über HTTPS. Lokale Dev-Umgebung (HTTP)
    # setzt COOKIE_SECURE=false explizit (siehe infra/dev/docker-compose.yml).
    cookie_secure: bool = True
    # "strict" blockt Cross-Site-Requests komplett (sicherer Default). Wenn
    # die Web-App auf einem anderen eTLD+1 als die API läuft, per ENV auf
    # "lax" stellen. "none" braucht zwingend cookie_secure=True.
    cookie_samesite: str = "strict"
    cookie_domain: str = ""

    # CORS
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Frontend-Basis-URL (für Links in E-Mails, z. B. Passwort-Reset).
    # Prod: https://qpr.froehlichdienste.de
    frontend_base_url: str = ""

    # E-Mail-Versand (SMTP). Leer = deaktiviert → Tokens/Reminder werden nur
    # geloggt (Dev-Verhalten). Prod (Google Workspace): smtp.gmail.com:587 +
    # App-Passwort. send_email() schluckt Fehler (kein Request-Abbruch).
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""  # leer → smtp_user
    smtp_from_name: str = "QM-Cockpit"
    smtp_starttls: bool = True

    @property
    def email_enabled(self) -> bool:
        return bool(self.smtp_host and self.smtp_user and self.smtp_password)

    # Google-Login (Sign in with Google / Identity Services). Nur die OAuth-
    # Client-ID nötig (reiner ID-Token-Flow, kein Client-Secret). Leer =
    # deaktiviert → Backend lehnt /auth/google mit 503 ab, Frontend zeigt keinen
    # Google-Button. Die Client-ID ist öffentlich (steht ohnehin im Browser-Code).
    google_oauth_client_id: str = ""

    @property
    def google_oauth_enabled(self) -> bool:
        return bool(self.google_oauth_client_id)

    # Billing (Stripe). Ein Tarif: 80 €/Monat, 24 Monate Mindestlaufzeit.
    # Leer = Billing deaktiviert (UI zeigt „Kontakt aufnehmen", keine Checkout-Calls).
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_price_id: str = ""  # Einzel-Monatspreis (80 €) — von scripts.stripe_setup
    # Multi-Zugang (199 €, Träger-Bündel #100) — separater Preis, eigener Tier 'multi'.
    stripe_price_id_multi: str = ""
    # Flex-Plan (Issue #13): 199 €/Monat, monatlich kündbar — kein 24-Monats-Commitment.
    # Adressiert Kunden, die das 24-Monats-Bindungsrisiko scheuen und bereit sind,
    # dafür den höheren Monatspreis zu zahlen. Tier identisch zum Einzel-Tarif.
    stripe_price_id_flex: str = ""
    # subscription_tier, der bei aktivem Abo gesetzt wird (= voller Funktionsumfang).
    stripe_plan_tier: str = "pro"
    billing_commitment_months: int = 24
    billing_price_eur: int = 80         # nur Anzeige (Einzel)
    billing_price_eur_multi: int = 199  # nur Anzeige (Multi-Zugang)
    billing_price_eur_flex: int = 199   # nur Anzeige (Flex, monatlich kündbar)
    billing_commitment_months_flex: int = 0  # Flex hat keine Mindestlaufzeit

    @property
    def billing_enabled(self) -> bool:
        return bool(self.stripe_secret_key and self.stripe_price_id)

    @property
    def multi_billing_enabled(self) -> bool:
        return bool(self.stripe_secret_key and self.stripe_price_id_multi)

    @property
    def flex_billing_enabled(self) -> bool:
        return bool(self.stripe_secret_key and self.stripe_price_id_flex)

    # Observability
    log_level: str = "INFO"
    log_format: str = "console"  # "json" oder "console"
    sql_echo: bool = False
    slow_query_threshold_ms: int = 1000
    sentry_dsn: str = ""
    sentry_environment: str = "dev"
    sentry_traces_sample_rate: float = 0.0
    # Release-Tag fuer Sentry. Wird primaer aus GIT_SHA-Env befuellt (gesetzt
    # via docker-compose.prod.yml-Label). Erlaubt Sentry-Alerts pro Commit zu
    # gruppieren und Regressionen klar dem Restart-/Crash-Bauteil zuzuordnen.
    sentry_release: str = ""

    # Rate-Limiting
    login_rate_limit: str = "5/minute"
    global_rate_limit_per_minute: int = 240
    global_rate_limit_enabled: bool = True
    # slowapi-Storage. "memory://" = Per-Prozess (Dev/Tests, korrekt nur bei
    # genau einem Worker). Mit mehreren uvicorn-Workern MUSS hier ein
    # zentraler Storage stehen (Redis empfohlen), sonst hält jeder Worker
    # einen eigenen Counter → effektives Limit wird ver-N-facht.
    # Prod: "redis://redis:6379/0" (siehe infra/prod/docker-compose.prod.yml).
    # Eine Startup-Assertion in app/main.py refused den Start, wenn
    # workers>1 (UVICORN_WORKERS oder QPR_WORKERS) und der Storage hier
    # leer/memory:// bleibt.
    limiter_storage_uri: str = "memory://"

    # Account-Lockout (zusätzlich zum IP-basierten Limiter).
    # Greift pro Account, deshalb wirksam auch gegen Brute-Force über
    # rotierende Proxies. Schwelle bewusst niedrig, damit normale Tipper
    # noch unter den Radar bleiben (manuell sind 5 Fehlversuche viel).
    login_max_failed_attempts: int = 5
    login_lockout_minutes: int = 15

    # Readiness-Ampel-Schwellwerte (QPR-Prüfbereitschaft)
    # grün: >= readiness_green_threshold
    # gelb: >= readiness_yellow_threshold
    # rot: < readiness_yellow_threshold
    readiness_green_threshold: float = 0.85
    readiness_yellow_threshold: float = 0.6

    # Aufbewahrungsfristen (Art. 5 Abs. 1 lit. e DSGVO / Datensparsamkeit).
    # Refresh-Tokens: Tokens, deren revoked_at älter als dieser Wert ist,
    # werden hard-gelöscht (zusätzlich zu abgelaufenen Tokens).
    refresh_token_retention_days: int = 90
    # Soft-gelöschte Dokumente werden nach dieser Frist physisch entfernt.
    soft_delete_retention_days: int = 365

    # Dokument-Storage (lokales FS; S3-Key für spätere Migration)
    storage_dir: str = "./storage"

    # Verschlüsselung at-rest (Art. 32 DSGVO / §75e SGB X).
    # Fernet-Key (base64-urlsafe, 32 Bytes nach decode).
    # Leer = Klartext (abwärtskompatibel). Setzen via ENV: STORAGE_ENCRYPTION_KEY.
    storage_encryption_key: str = ""

    # Rechtliche Vereinbarungen — aktuelle Versionen
    current_avv_version: str = "2026.1"
    current_agb_version: str = "2026.1"
    current_privacy_version: str = "2026.1"

    # Trial / Demo (Pricing Phase 5: 14-Tage-Trial statt 7)
    trial_days: int = 14

    # MD-Stichtag (1. Juli 2026, neuer QPR-Richtlinie). Steuert den
    # Stichtag-E-Mail-Funnel (T-30/T-14/T-7/T-1). Im ISO-Format hier, damit
    # ENV-Override (MD_STICHTAG=2026-07-01) trivial bleibt.
    md_stichtag: str = "2026-07-01"

    # Per-Org-Speicherquota
    max_documents_per_org: int = 500
    max_storage_bytes_per_org: int = 524288000  # 500 MB

    # Upload-Größenlimit (greift auch bei Transfer-Encoding: chunked)
    max_upload_bytes: int = 25 * 1024 * 1024  # 25 MB

    # KI-gestützte Dokument-Generierung (Phase 2)
    # Key kommt aus ENV ANTHROPIC_API_KEY; leer = KI deaktiviert (HYBRID-Dokumente
    # erhalten Platzhalter, KI-Dokumente liefern 503).
    anthropic_api_key: str = ""
    ki_model: str = "claude-opus-4-7"
    ki_max_tokens: int = 4000

    # SSE-Streaming-Chat (Issue: Streaming-Antworten an Web-Cockpit).
    # Wenn Anthropic-Stream so lange nichts schickt → abbrechen, partielle
    # Antwort persistieren. Schuetzt vor Frontend-Hangs bei API-Stillstand.
    chat_stream_idle_timeout_seconds: int = 60

    # Voice-Memo-Transkription (Issue #274)
    # Primaer: OpenAI Whisper (audio/webm + audio/ogg). Wenn der Key fehlt,
    # faellt der Service auf eine Anthropic-Beschreibung des Audio-Inhalts
    # zurueck (kein echtes Speech-to-Text, aber ausreichend fuer den MVP-
    # Fallback). Sind BEIDE Keys leer, liefert der Endpoint 503.
    openai_api_key: str = ""
    voice_memo_max_bytes: int = 5 * 1024 * 1024  # 5 MB
    voice_memo_rate_per_hour: int = 20

    # R&D-Admin-Whitelist (Issue: Trennung von org-Rolle "inhaber" und
    # globaler Plattform-Admin-Berechtigung). Kommasepariert, leer = niemand
    # ist admin. Beim App-Start ruft main.py admin_bootstrap.ensure_admin_users()
    # auf und setzt User.is_admin=True fuer jede gematchte Mail.
    admin_emails: str = ""

    # Atlas-Reifegrad-Filter (ADR 0005).
    # 'live' (Default): AtlasRepository.master_pflichten liefert NUR Pflichten
    #   mit atlas_reife in [review, freigegeben]. 'entwurf'-Pflichten sind
    #   juristisch ungepruefte KI-Recherche und werden im Live-Cockpit
    #   ausgeblendet — sie waeren ein Haftungsrisiko gegenueber Kunden.
    # 'all': Override fuer R&D / Dev / Admin-Tooling — alle Pflichten inkl.
    #   entwurf werden zurueckgeliefert. NIE im Produkt-UI verwenden.
    atlas_reife_filter: str = "live"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


settings = Settings()
