import { afterEach, expect, it, vi } from "vitest";

afterEach(() => {
  vi.unstubAllEnvs();
  vi.resetModules();
});

it("prefixes landing assets with the GitHub Pages base path, and with nothing elsewhere", async () => {
  expect((await import("@/components/landing/assets")).landingAsset("a.webp")).toMatch(/^\/landing\/a\.webp\?v=/);
  vi.resetModules();
  vi.stubEnv("NEXT_PUBLIC_BASE_PATH", "/EIOS");
  expect((await import("@/components/landing/assets")).landingAsset("a.webp")).toMatch(/^\/EIOS\/landing\/a\.webp\?v=/);
});
