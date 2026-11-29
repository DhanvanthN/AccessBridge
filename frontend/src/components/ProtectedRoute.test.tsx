import { screen } from "@testing-library/react";
import { Route, Routes } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { ProtectedRoute } from "./ProtectedRoute";
import { renderWithProviders } from "../test/helpers";

describe("ProtectedRoute", () => {
  it("redirects unauthenticated users to login", async () => {
    window.localStorage.removeItem("accessbridge.access_token");
    renderWithProviders(
      <Routes>
        <Route
          path="/app"
          element={
            <ProtectedRoute>
              <div>Secret dashboard</div>
            </ProtectedRoute>
          }
        />
        <Route path="/login" element={<div>Login page</div>} />
      </Routes>,
      { route: "/app" },
    );
    expect(await screen.findByText("Login page")).toBeInTheDocument();
    expect(screen.queryByText("Secret dashboard")).not.toBeInTheDocument();
  });
});