import { act, fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { DateTimeline, type TimelineItem } from "../components/DateTimeline";

const lanes = [{ id: "asc", label: "Montante" }, { id: "desc", label: "Descendante" }];
const items: TimelineItem[] = [
  { id: "a1", start: "2026-06-17", end: "2026-06-29", lane: "asc", label: "17 juin → 29 juin" },
  { id: "a2", start: "2026-06-29", end: "2026-07-11", lane: "asc", label: "29 juin → 11 juil.", disabled: true },
  { id: "a3", start: "2026-07-11", end: "2026-07-23", lane: "asc", label: "11 juil. → 23 juil." },
  { id: "d1", start: "2026-07-09", end: "2026-07-21", lane: "desc", label: "9 juil. → 21 juil." },
  { id: "d2", start: "2026-07-21", end: "2026-08-02", lane: "desc", label: "21 juil. → 2 août" },
];

function Harness({ initial = "a1", onChange }: { initial?: string; onChange?: (id: string) => void }) {
  const [v, setV] = useState(initial);
  return <DateTimeline label="Fenêtre" lanes={lanes} items={items} value={v} onChange={(id) => { setV(id); onChange?.(id); }} />;
}

const slider = () => screen.getByRole("slider", { name: "Fenêtre" });

afterEach(() => vi.useRealTimers());

describe("frise des dates", () => {
  it("annonce la date affichée et sa série", () => {
    render(<Harness />);
    expect(slider()).toHaveAttribute("aria-valuetext", "17 juin → 29 juin · Montante (1 sur 2)");
    expect(slider()).toHaveAttribute("data-value", "a1");
    expect(screen.getByTestId("dtl-value")).toHaveTextContent("17 juin → 29 juin");
  });

  it("au clavier, saute les dates écartées et change de série vers la date la plus proche", () => {
    render(<Harness />);
    fireEvent.keyDown(slider(), { key: "ArrowRight" });
    expect(slider()).toHaveAttribute("data-value", "a3");            // a2 is disabled
    fireEvent.keyDown(slider(), { key: "ArrowDown" });
    expect(slider()).toHaveAttribute("data-value", "d1");            // 9 juil. is the closest descending date
    fireEvent.keyDown(slider(), { key: "End" });
    expect(slider()).toHaveAttribute("data-value", "d2");
    fireEvent.keyDown(slider(), { key: "Home" });
    expect(slider()).toHaveAttribute("data-value", "d1");
    fireEvent.keyDown(slider(), { key: "ArrowLeft" });
    expect(slider()).toHaveAttribute("data-value", "d1");            // stays at the first date
  });

  it("à la souris, un clic sur un repère choisit la date, sauf si elle est écartée", () => {
    const onChange = vi.fn();
    const { container } = render(<Harness onChange={onChange} />);
    fireEvent.click(container.querySelector('[data-id="d2"]')!);
    expect(onChange).toHaveBeenLastCalledWith("d2");
    onChange.mockClear();
    fireEvent.click(container.querySelector('[data-id="a2"]')!);
    expect(onChange).not.toHaveBeenCalled();
    expect(container.querySelector('[data-id="a2"]')).toHaveClass("is-disabled");
  });

  it("la lecture automatique avance d’une date par pas et s’arrête à la dernière", () => {
    vi.useFakeTimers();
    render(<Harness initial="d1" />);
    const play = screen.getByRole("button", { name: "Lecture automatique" });
    fireEvent.click(play);
    expect(screen.getByRole("button", { name: "Pause" })).toHaveAttribute("aria-pressed", "true");
    act(() => { vi.advanceTimersByTime(2000); });
    expect(slider()).toHaveAttribute("data-value", "d2");
    act(() => { vi.advanceTimersByTime(4000); });
    expect(slider()).toHaveAttribute("data-value", "d2");
    expect(screen.getByRole("button", { name: "Lecture automatique" })).toHaveAttribute("aria-pressed", "false");
  });

  it("une action manuelle met la lecture en pause ; Espace la relance depuis le début en fin de série", () => {
    vi.useFakeTimers();
    render(<Harness initial="a1" />);
    fireEvent.click(screen.getByRole("button", { name: "Lecture automatique" }));
    fireEvent.keyDown(slider(), { key: "ArrowRight" });
    expect(screen.getByRole("button", { name: "Lecture automatique" })).toBeInTheDocument();
    act(() => { vi.advanceTimersByTime(5000); });
    expect(slider()).toHaveAttribute("data-value", "a3");
    fireEvent.keyDown(slider(), { key: " " });                       // at the end: restart from the first date
    expect(slider()).toHaveAttribute("data-value", "a1");
    act(() => { vi.advanceTimersByTime(2000); });
    expect(slider()).toHaveAttribute("data-value", "a3");
  });
});
