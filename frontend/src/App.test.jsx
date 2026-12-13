import { render, screen } from "@testing-library/react";

import App from "./App.jsx";

describe("App", () => {
  it("renders the root application shell without crashing", () => {
    render(<App />);

    expect(
      screen.getByRole("heading", { name: /event ticket booking system/i })
    ).toBeInTheDocument();
  });
});
