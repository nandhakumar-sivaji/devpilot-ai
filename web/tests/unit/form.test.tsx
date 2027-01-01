import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";
import { Field } from "@/components/ui/form";
import { PasswordInput } from "@/features/auth/password-input";

it("links the label and error to a password field that can be shown", async () => {
  render(
    <Field label="Password" error="Enter your password.">
      <PasswordInput />
    </Field>,
  );
  const input = screen.getByLabelText("Password");
  expect(input).toHaveAttribute("type", "password");
  expect(input).toHaveAccessibleDescription("Enter your password.");
  await userEvent.click(screen.getByRole("button", { name: "Show password" }));
  expect(input).toHaveAttribute("type", "text");
});
