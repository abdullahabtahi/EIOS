import { render, screen, within } from "@testing-library/react";
import { existsSync } from "node:fs";
import { describe, expect, it, vi } from "vitest";
import { metadata } from "@/app/page";
import { FIELD_NOTES, LAYERS, RED_LINES, RESULTS } from "@/components/landing/content";
import { Demo } from "@/components/landing/Demo";
import { FieldNotes } from "@/components/landing/FieldNotes";
import { LandingPage } from "@/components/landing/LandingPage";
import { RedLines } from "@/components/landing/RedLines";
import { ResultsLedger } from "@/components/landing/ResultsLedger";
import { StackHero } from "@/components/landing/StackHero";

// next/font runs only inside the Next compiler.
vi.mock("@/components/landing/fonts", () => ({ landingSans: { variable: "" } }));

describe("landing content", () => {
  it("keeps the five layers in data order with at most four legend lines each", () => {
    expect(LAYERS.map((l) => l.n)).toEqual([1, 2, 3, 4, 5]);
    for (const layer of LAYERS) expect(layer.legend.length).toBeLessThanOrEqual(4);
  });

  it("states the two red lines that are not measured live instead of hiding them", () => {
    const open = RED_LINES.filter((r) => r.status !== "MEASURED").map((r) => r.id);
    expect(open).toEqual(["RL-2", "RL-7"]);
    expect(RED_LINES).toHaveLength(7);
  });

  it("keeps at least one missed result in the ledger", () => {
    expect(RESULTS.some((r) => r.kind === "miss")).toBe(true);
    expect(FIELD_NOTES.length).toBeGreaterThan(0);
  });
});

describe("landing sections", () => {
  it("sends visitors to the demo and the code, never to the retired deployment", () => {
    const { container } = render(<LandingPage />);
    const hrefs = [...container.querySelectorAll("a")].map((a) => a.getAttribute("href") ?? "");
    expect(hrefs.filter((h) => /cockpit|login|run\.app/.test(h))).toEqual([]);
    expect(hrefs.filter((h) => h === "https://github.com/abdullahabtahi/EIOS")).toHaveLength(2);
    for (const h of hrefs.filter((h) => h.startsWith("#"))) {
      expect(container.querySelector(h), h).not.toBeNull();
    }
  });

  it("gives link previews an absolute image URL that points at a shipped file", () => {
    const [image] = metadata.openGraph?.images as { url: string }[];
    expect(image.url).toMatch(/^https:\/\/abdullahabtahi\.github\.io\/EIOS\/landing\//);
    expect(existsSync(`public/landing/${image.url.split("/landing/")[1]}`)).toBe(true);
  });

  it("says the engagement was a hackathon brief, not a paying client", () => {
    render(<LandingPage />);
    expect(screen.getByText("Hackathon brief, financial services")).toBeInTheDocument();
    expect(screen.queryByText("Client")).not.toBeInTheDocument();
  });

  it("plays the demo with captions and loads nothing until asked", () => {
    const { container } = render(<Demo />);
    const video = container.querySelector("video");
    expect(video).toHaveAttribute("preload", "none");
    expect(video).toHaveAttribute("controls");
    expect(container.querySelector("track[kind=captions]")).toHaveAttribute("src", expect.stringContaining(".vtt"));
  });

  it("renders the hero with one legend band per layer and an accessible diagram", () => {
    render(<StackHero />);
    expect(screen.getByRole("heading", { level: 1 })).toBeInTheDocument();
    const legend = screen.getByRole("list", { name: /five layers/i });
    expect(within(legend).getAllByText(/^(Worlds|Ingestion|Ontology|Assistant|Workstations)$/)).toHaveLength(5);
    expect(screen.getByRole("img", { name: /exploded isometric diagram/i })).toBeInTheDocument();
  });

  it("tags every ledger row as measured and labels how each one held", () => {
    render(<ResultsLedger />);
    expect(screen.getAllByText("MEASURED")).toHaveLength(RESULTS.length);
    expect(screen.getByText("Missed")).toBeInTheDocument();
  });

  it("lists all seven red lines and every field note", () => {
    render(
      <>
        <RedLines />
        <FieldNotes />
      </>,
    );
    expect(screen.getAllByText(/^RL-\d$/)).toHaveLength(7);
    expect(screen.getAllByText(/^Before$/)).toHaveLength(FIELD_NOTES.length);
  });
});
