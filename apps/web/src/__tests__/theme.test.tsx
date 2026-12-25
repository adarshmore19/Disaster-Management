import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ThemeProvider } from "@/components/ThemeProvider";
import { ThemeSwitcher } from "@/components/ThemeSwitcher";

function mockMatchMedia(initialDark: boolean) {
  let listener: ((ev: MediaQueryListEvent) => void) | null = null;
  let matches = initialDark;
  vi.stubGlobal("matchMedia", (query: string) => ({
    get matches() {
      return matches;
    },
    media: query,
    onchange: null,
    addEventListener: (_: string, cb: (ev: MediaQueryListEvent) => void) => {
      listener = cb;
    },
    removeEventListener: () => {
      listener = null;
    },
    dispatchEvent: () => true,
  }));
  return {
    triggerChange(nextDark: boolean) {
      matches = nextDark;
      listener?.({ matches: nextDark } as MediaQueryListEvent);
    },
  };
}

describe("ThemeProvider & ThemeSwitcher", () => {
  afterEach(() => {
    document.documentElement.classList.remove("dark");
    vi.restoreAllMocks();
  });

  it("follows system preference by default, persists manual Light/Dark, and resumes System", () => {
    const store = new Map<string, string>();
    vi.stubGlobal("localStorage", {
      getItem: (key: string) => store.get(key) ?? null,
      setItem: (key: string, value: string) => {
        store.set(key, value);
      },
      removeItem: (key: string) => {
        store.delete(key);
      },
      clear: () => {
        store.clear();
      },
    });
    const mq = mockMatchMedia(true);

    render(
      <ThemeProvider>
        <ThemeSwitcher />
      </ThemeProvider>
    );

    expect(document.documentElement).toHaveClass("dark");
    expect(screen.getByRole("button", { name: "System" })).toHaveAttribute("aria-pressed", "true");

    fireEvent.click(screen.getByRole("button", { name: "Light" }));
    expect(document.documentElement).not.toHaveClass("dark");
    expect(store.get("flood-console-theme")).toBe("light");

    fireEvent.click(screen.getByRole("button", { name: "Dark" }));
    expect(document.documentElement).toHaveClass("dark");
    expect(store.get("flood-console-theme")).toBe("dark");

    fireEvent.click(screen.getByRole("button", { name: "System" }));
    expect(store.get("flood-console-theme")).toBe("system");
    expect(document.documentElement).toHaveClass("dark");

    mq.triggerChange(false);
    expect(document.documentElement).not.toHaveClass("dark");
  });
});
