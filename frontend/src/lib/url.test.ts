import { describe, expect, it } from "vitest";
import { hostnameOf, isHttpUrl } from "./url";

describe("isHttpUrl", () => {
  it("accepts http and https", () => {
    expect(isHttpUrl("https://example.com/path")).toBe(true);
    expect(isHttpUrl("http://example.com")).toBe(true);
  });

  it("rejects missing scheme and other protocols", () => {
    expect(isHttpUrl("example.com")).toBe(false);
    expect(isHttpUrl("ftp://example.com")).toBe(false);
    expect(isHttpUrl("javascript:alert(1)")).toBe(false);
  });
});

describe("hostnameOf", () => {
  it("extracts host", () => {
    expect(hostnameOf("https://deque.com/axe")).toBe("deque.com");
  });
});