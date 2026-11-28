/** Navigation shared by every view of the interface: the overview first, then each place where results are read. */
export type SiteSection = "resultats" | "etude" | "pilote" | "atlas" | "optique" | "volumes" | "suivi";

const LINKS: { id: SiteSection; href: string; label: string }[] = [
  { id: "resultats", href: "/resultats", label: "Vue d’ensemble" },
  { id: "suivi", href: "/suivi", label: "Suivi des surfaces" },
  { id: "etude", href: "/", label: "Étude NISAR" },
  { id: "pilote", href: "/pilot", label: "Pilote public 2025" },
  { id: "atlas", href: "/historique/", label: "Cartes radar 2020–2025" },
  { id: "optique", href: "/optique", label: "Images optiques" },
  { id: "volumes", href: "/volumes", label: "Volumes (scénario)" },
];

export function SiteNav({ current }: { current: SiteSection }) {
  return (
    <nav className="sitenav" aria-label="Navigation du site">
      <p className="sitenav__brand">NASA in Mining <span>Benguerir</span></p>
      <ul>
        {LINKS.map((l) => (
          <li key={l.id}>
            <a href={l.href} aria-current={l.id === current ? "page" : undefined} hrefLang="fr">{l.label}</a>
          </li>
        ))}
      </ul>
    </nav>
  );
}
