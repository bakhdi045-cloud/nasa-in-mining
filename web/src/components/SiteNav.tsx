/**
 * Navigation shared by every view. The planning tool comes first and stands apart; the studies behind it
 * (methods, archives and scenarios) are grouped on a second, quieter line.
 */
export type SiteSection = "resultats" | "etude" | "pilote" | "atlas" | "optique" | "volumes" | "suivi";

const STUDIES: { id: SiteSection; href: string; label: string }[] = [
  { id: "resultats", href: "/resultats", label: "Vue d’ensemble" },
  { id: "etude", href: "/etude", label: "Étude NISAR" },
  { id: "pilote", href: "/pilot", label: "Pilote public 2025" },
  { id: "atlas", href: "/historique/", label: "Cartes radar 2020–2025" },
  { id: "optique", href: "/optique", label: "Images optiques" },
  { id: "volumes", href: "/volumes", label: "Volumes (scénario)" },
];

export function SiteNav({ current }: { current: SiteSection }) {
  return (
    <nav className="sitenav" aria-label="Navigation du site">
      <p className="sitenav__brand">NASA in Mining <span>Benguerir</span></p>
      <a className="sitenav__main" href="/" aria-current={current === "suivi" ? "page" : undefined} hrefLang="fr">Suivi des travaux</a>
      <div className="sitenav__studies">
        <span className="sitenav__group" id="sitenav-etudes">Études et données</span>
        <ul aria-labelledby="sitenav-etudes">
          {STUDIES.map((l) => (
            <li key={l.id}>
              <a href={l.href} aria-current={l.id === current ? "page" : undefined} hrefLang="fr">{l.label}</a>
            </li>
          ))}
        </ul>
      </div>
    </nav>
  );
}
