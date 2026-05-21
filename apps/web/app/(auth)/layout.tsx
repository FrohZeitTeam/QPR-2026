export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-gradient-to-br from-[#1A5276] to-[#144060] flex items-center justify-center p-4">
      {children}
    </div>
  );
}
