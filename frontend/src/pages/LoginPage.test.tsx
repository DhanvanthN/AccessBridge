import { fireEvent, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { LoginPage } from "./LoginPage";
import { renderWithProviders } from "../test/helpers";

describe("LoginPage", () => {
  it("validates empty credentials", async () => {
    renderWithProviders(<LoginPage />, { route: "/login" });
    fireEvent.submit(screen.getByRole("button", { name: /sign in/i }).closest("form")!);
    expect(await screen.findByRole("alert")).toHaveTextContent(/email and password/i);
  });

  it("shows API errors from login", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: "Incorrect email or password" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      }),
    );
    renderWithProviders(<LoginPage />, { route: "/login" });
    await user.type(screen.getByLabelText(/email/i), "dev@example.com");
    await user.type(screen.getByLabelText(/password/i), "wrongpass");
    await user.click(screen.getByRole("button", { name: /sign in/i }));
    expect(await screen.findByRole("alert")).toBeInTheDocument();
  });
});