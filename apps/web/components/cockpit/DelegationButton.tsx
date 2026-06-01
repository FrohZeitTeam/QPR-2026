"use client";

/**
 * DelegationButton (Issue #260) — kleiner Button + steuert das DelegationModal.
 *
 * Bewusst eigene Komponente (statt inline in PflichtDetail), damit der
 * Modal-State (offen/zu) nicht im Detail-Drawer-State haengt — der Drawer
 * laedt sonst bei jedem onSwitchPflicht den Modal-State neu, was Race
 * Conditions im Submit-Flow erzeugt.
 */

import { useState } from "react";
import { Button } from "@/components/ui";
import { DelegationModal } from "./DelegationModal";

interface DelegationButtonProps {
  pflichtId: string;
  pflichtTitel: string;
  onCreated?: () => void;
}

export function DelegationButton({
  pflichtId,
  pflichtTitel,
  onCreated,
}: DelegationButtonProps) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <Button
        type="button"
        variant="secondary"
        size="sm"
        onClick={() => setOpen(true)}
      >
        An Mitarbeiter:in delegieren
      </Button>
      {open && (
        <DelegationModal
          pflichtId={pflichtId}
          pflichtTitel={pflichtTitel}
          onClose={() => setOpen(false)}
          onCreated={onCreated}
        />
      )}
    </>
  );
}
