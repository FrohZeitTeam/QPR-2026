FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# build-essential/libpq-dev: psycopg2 · WeasyPrint-Laufzeit: pango/cairo/gdk-pixbuf/ffi + Schriften
RUN apt-get update && apt-get install -y \
    build-essential libpq-dev curl \
    libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf-2.0-0 libffi-dev libcairo2 \
    shared-mime-info fonts-dejavu \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chmod +x /app/docker-entrypoint.sh

EXPOSE 8000

# Standard-CMD = Produktions-Entrypoint (Migrationen/Seed + uvicorn).
# --forwarded-allow-ips kommt aus QPR_FORWARDED_ALLOW_IPS (Default 127.0.0.1),
# NICHT mehr hartkodiert "*" (das erlaubte X-Forwarded-For-Spoofing im Audit-Log).
# Das Dev-Compose überschreibt `command:` und nutzt diesen Entrypoint nicht.
CMD ["sh", "/app/docker-entrypoint.sh"]
