"use client";

/**
 * ResearchQuestionList — 2-Spalten-Grid aus ResearchCards.
 *
 * Trennt sich bewusst von der alten Card-Liste (List-Layout, eingebetteter
 * Upload-Button), weil das neue Design folgendes verlangt:
 *
 *   * 2-Spalten-Grid auf Desktop, 1 Spalte auf Mobile.
 *   * Expanded-Karte spannt 2 Spalten (col-span-2) und enthaelt die volle
 *     Akzeptanz-Checklist, Drop-Zone, Upload-Liste und Status-Toggle.
 *   * Empty-State mit grosser Petrol-Grafik, wenn alle Fragen abgeschlossen
 *     sind (separat ausgeloest vom Eltern-Container — diese Komponente zeigt
 *     nur den "keine Treffer im Filter"-Hinweis).
 *
 * Reine Praesentation: Daten + Filter macht der Eltern-Container.
 */

import { Card, CardBody } from "@/components/ui";
import { ResearchCard } from "./ResearchCard";
import type { ResearchQuestionListItem } from "@/lib/types";

interface ListProps {
  items: ResearchQuestionListItem[];
  userLookup?: Record<number, string>;
  onStatusChange: (id: string, newStatus: string) => void;
}

export function ResearchQuestionList({ items, userLookup, onStatusChange }: ListProps) {
  if (items.length === 0) {
    return (
      <Card>
        <CardBody>
          <p className="text-sm text-gray-500">
            Keine Fragen im aktiven Filter. Filter loesen, um alle zu sehen.
          </p>
        </CardBody>
      </Card>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
      {items.map((item) => (
        <ResearchCard
          key={item.id}
          item={item}
          onStatusChange={onStatusChange}
          userLookup={userLookup}
        />
      ))}
    </div>
  );
}
