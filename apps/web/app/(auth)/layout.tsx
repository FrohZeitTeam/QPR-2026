export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-gradient-to-br from-petrol-50 via-white to-petrol-50 flex items-center justify-center p-4">
      <div className="w-full flex flex-col items-center">
        {children}
        <p className="mt-6 text-center text-xs text-gray-500">
          QPR-2026 · Vorbereitung auf die MD-Qualitätsprüfung
        </p>
      </div>
    </div>
  );
}
