// Zentrale Importe aller Produkt-Screens.
// Vorteil: jeder Aufrufer (Pages, ProductGallery) nutzt denselben Asset-Pfad —
// Astro optimiert die Bilder einmal (AVIF/WebP/srcset) und der Hash bleibt
// über Komponenten hinweg stabil. Wenn ein neuer Screen dazukommt, hier
// ergänzen und in der Komponente importieren.
export { default as dashboard } from "./dashboard.png";
export { default as luecken } from "./luecken.png";
export { default as bestand } from "./bestand.png";
export { default as portfolio } from "./portfolio.png";
