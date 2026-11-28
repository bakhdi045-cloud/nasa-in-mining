import { useCallback, useEffect, useId, useMemo, useRef, useState, type KeyboardEvent, type ReactNode } from "react";

/**
 * Date timeline replacing the date drop-downs: every acquisition, window or pair is placed on a real time axis.
 * Mouse: click a mark (the marks are drawn inside the one slider control, clicks are delegated to it). Keyboard (the track is one slider): ←/→ previous/next, ↑/↓ other orbit or series,
 * Début/Fin first/last, Espace starts or pauses the automatic reading. Automatic reading moves one step at a time
 * and stops at the last date; any manual choice pauses it. Disabled items (rejected pairs) are shown but skipped.
 */
export interface TimelineItem {
  id: string;
  /** ISO date (YYYY-MM-DD); `end` turns the mark into a span (window, pair of dates or summers). */
  start: string;
  end?: string;
  lane: string;
  /** Full text read aloud and shown as "date affichée". */
  label: string;
  /** Short text on the mark when there is room (a year, for instance). */
  short?: string;
  disabled?: boolean;
  tone?: "warn" | "muted" | "reference" | "terminal";
}
export interface TimelineLane { id: string; label: string }

interface Props {
  label: string;
  lanes: TimelineLane[];
  items: TimelineItem[];
  value: string;
  onChange: (id: string) => void;
  /** Delay between two steps of the automatic reading. */
  stepMs?: number;
  /** Extra line under the current date (status, reason of a rejection…). */
  detail?: ReactNode;
  /** Axis graduation: months for a season, years for a multi-year archive. */
  unit?: "month" | "year";
}

const DAY = 86_400_000;
const time = (iso: string) => Date.parse(iso.length === 4 ? `${iso}-07-01` : iso);
const monthFmt = new Intl.DateTimeFormat("fr-FR", { month: "short", timeZone: "UTC" });
const monthYearFmt = new Intl.DateTimeFormat("fr-FR", { month: "short", year: "numeric", timeZone: "UTC" });

function ticks(t0: number, t1: number, unit: "month" | "year") {
  const out: { t: number; text: string }[] = [];
  const d = new Date(t0);
  if (unit === "year") {
    // a year is labelled at mid-year, where summer acquisitions and summer-to-summer pairs sit
    for (let y = d.getUTCFullYear(); Date.UTC(y, 6, 1) <= t1; y++) if (Date.UTC(y, 6, 1) >= t0) out.push({ t: Date.UTC(y, 6, 1), text: String(y) });
    return out;
  }
  let first = true;
  for (let m = Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 1); m <= t1; m = Date.UTC(new Date(m).getUTCFullYear(), new Date(m).getUTCMonth() + 1, 1)) {
    const jan = new Date(m).getUTCMonth() === 0;
    out.push({ t: m, text: (first || jan ? monthYearFmt : monthFmt).format(m) });
    first = false;
  }
  return out;
}

export function DateTimeline({ label, lanes, items, value, onChange, stepMs = 2000, detail, unit = "month" }: Props) {
  const [playing, setPlaying] = useState(false);
  const track = useRef<HTMLDivElement>(null);
  const helpId = useId();
  const current = items.find((i) => i.id === value) ?? items[0];
  const byLane = useMemo(() => {
    const m = new Map<string, TimelineItem[]>();
    for (const l of lanes) m.set(l.id, items.filter((i) => i.lane === l.id).sort((a, b) => time(a.start) - time(b.start) || a.id.localeCompare(b.id)));
    return m;
  }, [lanes, items]);
  const [t0, t1] = useMemo(() => {
    const starts = items.map((i) => time(i.start));
    const ends = items.map((i) => time(i.end ?? i.start));
    const lo = Math.min(...starts), hi = Math.max(...ends);
    const pad = Math.max((hi - lo) * 0.03, unit === "year" ? 120 * DAY : 4 * DAY);
    return [lo - pad, hi + pad];
  }, [items, unit]);
  const x = (iso: string) => ((time(iso) - t0) / (t1 - t0)) * 100;

  const laneItems = byLane.get(current?.lane ?? "") ?? [];
  const usable = laneItems.filter((i) => !i.disabled);
  const pos = usable.findIndex((i) => i.id === current?.id);

  const step = useCallback((delta: number) => {
    const next = usable[Math.min(usable.length - 1, Math.max(0, pos + delta))];
    if (next && next.id !== current?.id) onChange(next.id);
  }, [usable, pos, current?.id, onChange]);

  const otherLane = (delta: number) => {
    const li = lanes.findIndex((l) => l.id === current?.lane);
    for (let k = li + delta; k >= 0 && k < lanes.length; k += delta) {
      const cand = (byLane.get(lanes[k].id) ?? []).filter((i) => !i.disabled);
      if (!cand.length) continue;
      const here = time(current.start);
      const nearest = cand.reduce((a, b) => (Math.abs(time(b.start) - here) < Math.abs(time(a.start) - here) ? b : a));
      onChange(nearest.id);
      return;
    }
  };

  // automatic reading: one step per tick, stop at the end of the series
  useEffect(() => {
    if (!playing) return;
    if (pos >= usable.length - 1) { setPlaying(false); return; }
    const timer = window.setTimeout(() => step(1), stepMs);
    return () => window.clearTimeout(timer);
  }, [playing, pos, usable.length, step, stepMs]);
  useEffect(() => {
    const stop = () => { if (document.hidden) setPlaying(false); };
    document.addEventListener("visibilitychange", stop);
    return () => document.removeEventListener("visibilitychange", stop);
  }, []);

  const manual = (fn: () => void) => { setPlaying(false); fn(); };
  const togglePlay = () => {
    if (playing) { setPlaying(false); return; }
    if (pos >= usable.length - 1 && usable[0]) onChange(usable[0].id);   // replay from the first date
    setPlaying(true);
  };
  const onKey = (e: KeyboardEvent<HTMLDivElement>) => {
    const keys: Record<string, () => void> = {
      ArrowRight: () => step(1), ArrowLeft: () => step(-1), PageDown: () => step(3), PageUp: () => step(-3),
      ArrowDown: () => otherLane(1), ArrowUp: () => otherLane(-1),
      Home: () => usable[0] && onChange(usable[0].id), End: () => usable.at(-1) && onChange(usable.at(-1)!.id),
    };
    if (e.key === " ") { e.preventDefault(); togglePlay(); return; }
    const fn = keys[e.key];
    if (fn) { e.preventDefault(); manual(fn); }
  };

  if (!current) return null;
  const n = usable.length;
  return (
    <div className="dtl" data-playing={playing || undefined}>
      <div className="dtl__head">
        <div className="dtl__now">
          <span className="dtl__caption">{label}</span>
          <output className="dtl__value" aria-live={playing ? "off" : "polite"} data-testid="dtl-value">{current.label}</output>
          {detail ? <span className="dtl__detail">{detail}</span> : null}
        </div>
        <div className="dtl__buttons" role="group" aria-label={`Parcourir : ${label.toLowerCase()}`}>
          <button type="button" className="btn btn--quiet" onClick={() => manual(() => step(-1))} disabled={pos <= 0}>Précédente</button>
          <button type="button" className="btn dtl__play" onClick={togglePlay} aria-pressed={playing} disabled={n < 2}>
            {playing ? "Pause" : "Lecture automatique"}
          </button>
          <button type="button" className="btn btn--quiet" onClick={() => manual(() => step(1))} disabled={pos >= n - 1}>Suivante</button>
        </div>
      </div>
      <div
        ref={track}
        className="dtl__track"
        role="slider"
        tabIndex={0}
        data-value={current.id}
        aria-label={label}
        aria-valuemin={1}
        aria-valuemax={Math.max(1, n)}
        aria-valuenow={pos + 1}
        aria-valuetext={`${current.label}${lanes.length > 1 ? ` · ${lanes.find((l) => l.id === current.lane)?.label ?? ""}` : ""} (${pos + 1} sur ${n})`}
        aria-describedby={helpId}
        onKeyDown={onKey}
        onClick={(e) => {
          // marks are not separate controls (the slider is the single control): the click is read from the mark under the pointer
          const mark = (e.target as HTMLElement).closest<HTMLElement>("[data-id]");
          if (!mark || mark.dataset.disabled) return;
          manual(() => onChange(mark.dataset.id!));
          track.current?.focus();
        }}
      >
        {lanes.map((lane) => (
          <div key={lane.id} className="dtl__lane">
            {lanes.length > 1 ? <span className="dtl__lane-label">{lane.label}</span> : null}
            <div className="dtl__rail">
              {(byLane.get(lane.id) ?? []).map((it) => {
                const left = x(it.start);
                const width = it.end ? Math.max(x(it.end) - left, 0) : 0;
                const active = it.id === current.id;
                return (
                  <span
                    key={it.id}
                    data-id={it.id}
                    data-disabled={it.disabled || undefined}
                    title={it.label + (it.disabled ? " (non disponible)" : "")}
                    className={`dtl__mark${it.end ? " dtl__mark--span" : ""}${active ? " is-active" : ""}${it.disabled ? " is-disabled" : ""}${it.tone ? ` dtl__mark--${it.tone}` : ""}`}
                    style={{ left: `${left}%`, width: it.end ? `${width}%` : undefined }}
                  >
                    {it.short && width > 7 ? <span>{it.short}</span> : null}
                  </span>
                );
              })}
            </div>
          </div>
        ))}
        <div className="dtl__axis" aria-hidden="true">
          {lanes.length > 1 ? <span className="dtl__lane-label" /> : null}
          <div className="dtl__rail dtl__rail--axis">
            {ticks(t0, t1, unit).map((tk) => <span key={tk.t} style={{ left: `${((tk.t - t0) / (t1 - t0)) * 100}%` }}>{tk.text}</span>)}
          </div>
        </div>
      </div>
      <p id={helpId} className="dtl__help">
        Cliquer une date, ou utiliser les flèches ← → {lanes.length > 1 ? "(↑ ↓ pour changer de série) " : ""}; Espace lance ou arrête la lecture.
      </p>
    </div>
  );
}
