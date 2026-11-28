import type { CSSProperties, ReactNode } from "react";

/** Map pieces shared by the tabs of the monitoring tool. */
const API = "/api/suivi/";
const OPT = "/historique/optique/";
/** background image of a summer: the optical atlas, or the composite published with the classification */
export function fondUrl(s: { fonds?: Record<string, string> }, y: number) {
  const f = s.fonds?.[String(y)];
  return f ? API + f : `${OPT}ete-${y}.png`;
}

export function MapFrame({ children, label, zoom }: { children: ReactNode; label: string; zoom: number }) {
  return (
    <div className="tool-map__viewport" tabIndex={0} role="region" aria-label={`${label} ; flèches pour défiler après agrandissement`}>
      <div className="tool-map__plane" style={{ height: `${zoom * 100}%` }}>{children}</div>
    </div>
  );
}
export const Layer = ({ src, alt = "", className, style }: { src: string; alt?: string; className?: string; style?: CSSProperties }) =>
  <img src={src} alt={alt} aria-hidden={alt ? undefined : true} width={1632} height={2032} className={className} style={style} />;

export function Swatch({ color, line = false }: { color: string; line?: boolean }) {
  return <span className={line ? "tool-swatch tool-swatch--line" : "tool-swatch"} style={{ background: color }} />;
}
