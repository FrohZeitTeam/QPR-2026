#!/usr/bin/env bash
# Cron-Wrapper: faengt Failures von Cron-Jobs strukturiert ab und schreibt
# eine Markierungszeile in den Cron-Output, damit Monitoring (z. B. Loki/
# Promtail) Failures aggregieren kann. Erwartet wird:
#
#   cron_wrap.sh <job_name> <command> [args...]
#
# Beispiel-Crontab:
#   0 8 * * *  cd /opt/qpr/infra/prod && \
#     ./cron_wrap.sh md_funnel \
#       docker exec qpr_backend_prod python -m app.services.md_funnel_service \
#       >> /var/log/qpr-cron.log 2>&1
#
# Exit-Code des Wrappers spiegelt den Exit-Code des inneren Befehls — Cron
# kann so per MAILTO benachrichtigt werden.

set -uo pipefail

if [ "$#" -lt 2 ]; then
  echo "[cron_wrap] usage: cron_wrap.sh <job_name> <command> [args...]" >&2
  exit 64
fi

JOB="$1"
shift
START_TS="$(date -u +%FT%TZ)"
echo "[cron_wrap] start job=${JOB} ts=${START_TS}"

# Command ohne `set -e` ausfuehren, damit wir den Exit-Code selber loggen.
"$@"
RC=$?

END_TS="$(date -u +%FT%TZ)"
if [ $RC -eq 0 ]; then
  echo "[cron_wrap] ok job=${JOB} rc=0 start=${START_TS} end=${END_TS}"
else
  # Diese eindeutige Zeile sucht das Monitoring — bitte NICHT umbenennen.
  echo "[cron_wrap] FAIL job=${JOB} rc=${RC} start=${START_TS} end=${END_TS}" >&2
fi
exit $RC
