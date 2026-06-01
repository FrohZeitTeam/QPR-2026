/**
 * Dezenter Frontend-Logger.
 * Loggt nur ausserhalb von production (NODE_ENV !== 'production').
 * In production ist der Logger ein No-Op, damit keine Devtools-Spam-Logs
 * an Endnutzer ausgespielt werden. Fuer Fehler-Telemetrie spaeter ggf.
 * an Sentry o.ae. weiterreichen.
 */

type LogArgs = unknown[];

const isDev =
  typeof process !== "undefined" &&
  process.env &&
  process.env.NODE_ENV !== "production";

function noop(..._args: LogArgs): void {
  // intentional no-op in production
}

export const logger = {
  debug: isDev ? (...args: LogArgs) => console.debug(...args) : noop,
  info: isDev ? (...args: LogArgs) => console.info(...args) : noop,
  warn: isDev ? (...args: LogArgs) => console.warn(...args) : noop,
  // Fehler immer loggen, auch in production -- aber ueber console.error,
  // damit Sentry/Browser-DevTools sie aufgreifen koennen.
  error: (...args: LogArgs) => console.error(...args),
};

export default logger;
