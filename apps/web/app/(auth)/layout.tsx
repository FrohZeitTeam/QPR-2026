/**
 * Auth-Layout: reiner Pass-Through. Die Auth-Seiten bringen ihr eigenes
 * Vollbild-Layout mit (AuthSplitLayout — Split-Screen mit animierter Landschaft).
 */
export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return <div className="min-h-screen bg-white">{children}</div>;
}
