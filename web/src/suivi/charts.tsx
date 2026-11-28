/** Small SVG charts for the monitoring tool: one axis per chart, thin marks, direct labels, legend, hover titles. */
const nf0 = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 });
const nf1 = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 1 });

export interface Series {
  id: string;
  label: string;
  /** CSS colour (a token such as var(--c-residus)). */
  color: string;
  values: (number | null)[];
  dashed?: boolean;
  /** Draw points (raw yearly values); a smoothed or trend line has none. */
  points?: boolean;
}

function niceStep(max: number) {
  const raw = max / 5;
  const p = Math.pow(10, Math.floor(Math.log10(raw)));
  const m = raw / p;
  return (m > 5 ? 10 : m > 2 ? 5 : m > 1 ? 2 : 1) * p;
}

interface Frame { years: number[]; unit: string; selected?: number; minZero?: boolean }

function axis(values: number[], minZero: boolean) {
  const hi = Math.max(...values);
  const lo = minZero ? 0 : Math.min(...values);
  const step = niceStep(Math.max(hi - lo, hi * 0.05, 1));
  const y0 = minZero ? 0 : Math.floor(lo / step) * step;
  const y1 = Math.ceil(hi / step) * step;
  return { y0, y1: y1 === y0 ? y0 + step : y1, step };
}

export function LineChart({ title, series, years, unit, selected, minZero = true, note }: Frame & { title: string; series: Series[]; note?: string }) {
  const W = 680, H = 250, L = 56, R = 168, T = 14, B = 28;
  const all = series.flatMap((s) => s.values.filter((v): v is number => v !== null));
  const { y0, y1, step } = axis(all, minZero);
  const x = (i: number) => L + (W - L - R) * (years.length === 1 ? 0.5 : i / (years.length - 1));
  const y = (v: number) => T + (H - T - B) * (1 - (v - y0) / (y1 - y0));
  const sel = selected === undefined ? -1 : years.indexOf(selected);
  // direct labels at the right end, pushed apart when they collide
  const ends = series.map((s) => {
    const last = [...s.values].reverse().find((v) => v !== null) ?? null;
    return { s, y: last === null ? null : y(last) };
  }).filter((e): e is { s: Series; y: number } => e.y !== null).sort((a, b) => a.y - b.y);
  for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 13) ends[i].y = ends[i - 1].y + 13;
  return (
    <figure className="sc">
      <figcaption className="sc__title">{title}</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${title} ; valeurs détaillées dans l’onglet Données`}>
        {Array.from({ length: Math.round((y1 - y0) / step) + 1 }, (_, i) => y0 + i * step).map((t) => (
          <g key={t}><line x1={L} x2={W - R} y1={y(t)} y2={y(t)} className="sc__grid" />
            <text x={L - 6} y={y(t) + 4} textAnchor="end" className="sc__tick">{nf0.format(t)}</text></g>
        ))}
        {sel >= 0 ? <line x1={x(sel)} x2={x(sel)} y1={T} y2={H - B} className="sc__now" /> : null}
        {years.map((yr, i) => <text key={yr} x={x(i)} y={H - 8} textAnchor="middle" className="sc__tick">{yr}</text>)}
        {series.map((s) => {
          const d = s.values.map((v, i) => (v === null ? null : `${x(i).toFixed(1)},${y(v).toFixed(1)}`))
            .reduce<string>((acc, p, i, arr) => (p === null ? acc : acc + (i === 0 || arr[i - 1] === null ? "M" : "L") + p), "");
          return (
            <g key={s.id}>
              <path d={d} fill="none" stroke={s.color} strokeWidth={2} strokeDasharray={s.dashed ? "5 4" : undefined} />
              {s.points !== false && !s.dashed ? s.values.map((v, i) => (v === null ? null : (
                <circle key={i} cx={x(i)} cy={y(v)} r={i === sel ? 5 : 3.5} fill="var(--paper)" stroke={s.color} strokeWidth={2} />
              ))) : null}
            </g>
          );
        })}
        {years.map((yr, i) => (
          <rect key={yr} x={x(i) - 20} y={T} width={40} height={H - T - B} className="sc__hit">
            <title>{`${yr} · ${series.map((s) => `${s.label} : ${s.values[i] === null ? "—" : nf1.format(s.values[i]!)} ${unit}`).join(" · ")}`}</title>
          </rect>
        ))}
        {ends.map((e) => <text key={e.s.id} x={W - R + 8} y={e.y + 4} className="sc__label">{e.s.label}</text>)}
      </svg>
      <ul className="sc__legend">
        {series.map((s) => <li key={s.id}><span className={`sc__swatch${s.dashed ? " sc__swatch--dashed" : ""}`} style={{ color: s.color }} />{s.label}</li>)}
        <li className="sc__unit">en {unit}</li>
      </ul>
      {note ? <p className="sc__note">{note}</p> : null}
    </figure>
  );
}

export function BarChart({ title, values, years, unit, color, selected, mean, note }: Frame & {
  title: string; values: (number | null)[]; color: string; mean?: number; note?: string;
}) {
  const W = 680, H = 230, L = 56, R = 168, T = 18, B = 28;
  const { y1, step } = axis([...values.filter((v): v is number => v !== null), mean ?? 0], true);
  const bw = (W - L - R) / years.length;
  const y = (v: number) => T + (H - T - B) * (1 - v / y1);
  return (
    <figure className="sc">
      <figcaption className="sc__title">{title}</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${title} ; valeurs détaillées dans l’onglet Données`}>
        {Array.from({ length: Math.round(y1 / step) + 1 }, (_, i) => i * step).map((t) => (
          <g key={t}><line x1={L} x2={W - R} y1={y(t)} y2={y(t)} className="sc__grid" />
            <text x={L - 6} y={y(t) + 4} textAnchor="end" className="sc__tick">{nf0.format(t)}</text></g>
        ))}
        {values.map((v, i) => {
          const x = L + i * bw + bw * 0.2, w = bw * 0.6;
          const top = v === null ? y(0) : y(v), h = y(0) - top, r = Math.min(4, h);
          return (
            <g key={years[i]}>
              <rect x={L + i * bw} y={T} width={bw} height={H - T - B} className="sc__hit">
                <title>{`${years[i]} : ${v === null ? "sans valeur" : `${nf1.format(v)} ${unit}`}`}</title>
              </rect>
              {v !== null && h > 0 ? <path d={`M${x},${y(0)} V${top + r} Q${x},${top} ${x + r},${top} H${x + w - r} Q${x + w},${top} ${x + w},${top + r} V${y(0)} Z`}
                fill={color} opacity={selected === undefined || selected === years[i] ? 1 : 0.55} /> : null}
              <text x={x + w / 2} y={top - 5} textAnchor="middle" className="sc__value">{v === null ? "—" : nf0.format(v)}</text>
              <text x={x + w / 2} y={H - 8} textAnchor="middle" className="sc__tick">{years[i]}</text>
            </g>
          );
        })}
        <line x1={L} x2={W - R} y1={y(0)} y2={y(0)} className="sc__axis" />
        {mean !== undefined ? <>
          <line x1={L} x2={W - R} y1={y(mean)} y2={y(mean)} className="sc__mean" />
          <text x={W - R + 8} y={y(mean) + 4} className="sc__label">Moyenne {nf0.format(mean)} {unit}</text>
        </> : null}
      </svg>
      {note ? <p className="sc__note">{note}</p> : null}
    </figure>
  );
}

/** Least-squares slope and intercept over the years (unit per year). */
export function linearTrend(years: number[], values: number[]) {
  const n = years.length;
  const mx = years.reduce((a, b) => a + b, 0) / n, my = values.reduce((a, b) => a + b, 0) / n;
  const sxy = years.reduce((a, x, i) => a + (x - mx) * (values[i] - my), 0);
  const sxx = years.reduce((a, x) => a + (x - mx) ** 2, 0);
  const slope = sxx ? sxy / sxx : 0;
  return { slope, at: (x: number) => my + slope * (x - mx) };
}

/** Centred moving average over `w` years (shorter at both ends). */
export function movingAverage(values: number[], w = 3) {
  const h = Math.floor(w / 2);
  return values.map((_, i) => {
    const part = values.slice(Math.max(0, i - h), Math.min(values.length, i + h + 1));
    return part.reduce((a, b) => a + b, 0) / part.length;
  });
}
