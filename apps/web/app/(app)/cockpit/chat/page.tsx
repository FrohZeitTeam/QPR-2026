/**
 * Cockpit-Chat-Seite (Issue #255).
 *
 * Conversational Q&A: User stellt eine Frage zur Compliance ("Was muss ich
 * fuer Brandschutz tun?"), Anthropic Claude greift via Tool-Use auf den
 * Atlas zu (relevante Pflichten der Org, Detail, Profil, Status) und gibt
 * eine fakten-basierte Antwort mit Pflicht-IDs + Quellen.
 *
 * Eigene Route /cockpit/chat (statt Tab im Atlas-Cockpit): Chat-Sessions
 * sind verlinkbar (z.B. „Conversation #42 hat das Brandschutz-Thema geklaert")
 * und behalten ihren eigenen Verlauf links als Sidebar.
 */
import { Suspense } from "react";
import { ChatWindow } from "@/components/cockpit/ChatWindow";

export const metadata = {
  title: "QM-Chat",
};

export default function CockpitChatPage() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-6">
      <Suspense fallback={null}>
        <ChatWindow />
      </Suspense>
    </div>
  );
}
