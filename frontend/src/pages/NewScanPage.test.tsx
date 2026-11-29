import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { NewScanPage } from "./NewScanPage";
import { renderWithProviders } from "../test/helpers";

describe("NewScanPage", () => {
  it("rejects URLs without http(s)", async () => {
    renderWithProviders(<NewScanPage />);
    fireEvent.change(screen.getByLabelText(/website url/i), { target: { value: "example.com" } });
    fireEvent.submit(screen.getByRole("button", { name: /start scan/i }).closest("form")!);
    expect(await screen.findByRole("alert")).toHaveTextContent(/http/i);
  });
});