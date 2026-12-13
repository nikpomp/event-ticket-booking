import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { errorMessage } from "../api";
import BookDialog from "../components/BookDialog.jsx";
import { unavailableReason } from "../components/Ticket.jsx";
import { hasStarted, isoToLocalInput, localInputToIso } from "../format";
import { toSearchParams } from "../pages/EventsPage.jsx";

const event = { id: 1, name: "Rock Night", price: "50.00", seats_available: 5, starts_at: "2099-01-01T10:00:00Z" };

describe("unavailableReason", () => {
  it("allows booking an upcoming event with seats", () => {
    expect(unavailableReason(event)).toBeNull();
  });
  it("flags sold out events", () => {
    expect(unavailableReason({ ...event, seats_available: 0 })).toBe("Sold out");
  });
  it("flags events that have started, even if seats remain", () => {
    expect(unavailableReason({ ...event, starts_at: "2000-01-01T10:00:00Z" })).toBe("Already started");
  });
});

describe("BookDialog", () => {
  it("books the chosen number of tickets and shows the running total", async () => {
    const onConfirm = vi.fn().mockResolvedValue();
    render(<BookDialog event={event} onClose={() => {}} onConfirm={onConfirm} />);
    const input = screen.getByLabelText(/number of tickets/i);
    await userEvent.clear(input);
    await userEvent.type(input, "3");
    expect(screen.getByText("$150.00")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /confirm booking/i }));
    expect(onConfirm).toHaveBeenCalledWith(3);
  });

  it("blocks more tickets than seats left", async () => {
    const onConfirm = vi.fn();
    render(<BookDialog event={event} onClose={() => {}} onConfirm={onConfirm} />);
    const input = screen.getByLabelText(/number of tickets/i);
    await userEvent.clear(input);
    await userEvent.type(input, "6");
    expect(screen.getByRole("alert")).toHaveTextContent("1 to 5");
    expect(screen.getByRole("button", { name: /confirm booking/i })).toBeDisabled();
    expect(onConfirm).not.toHaveBeenCalled();
  });

  it("blocks zero tickets", async () => {
    render(<BookDialog event={event} onClose={() => {}} onConfirm={vi.fn()} />);
    const input = screen.getByLabelText(/number of tickets/i);
    await userEvent.clear(input);
    await userEvent.type(input, "0");
    expect(screen.getByRole("button", { name: /confirm booking/i })).toBeDisabled();
  });

  it("shows the server's error and lets the user retry", async () => {
    const onConfirm = vi.fn().mockRejectedValue(new Error("Only 2 seats available"));
    render(<BookDialog event={event} onClose={() => {}} onConfirm={onConfirm} />);
    await userEvent.click(screen.getByRole("button", { name: /confirm booking/i }));
    expect(await screen.findByText("Only 2 seats available")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /confirm booking/i })).toBeEnabled();
  });
});

describe("helpers", () => {
  it("formats FastAPI validation errors into one readable line", () => {
    const detail = [{ loc: ["body", "tickets"], msg: "Input should be greater than or equal to 1" }];
    expect(errorMessage(detail)).toBe("tickets: Input should be greater than or equal to 1");
    expect(errorMessage("Event not found")).toBe("Event not found");
    expect(errorMessage(undefined)).toMatch(/something went wrong/i);
  });

  it("knows when an event has started", () => {
    expect(hasStarted("2000-01-01T00:00:00Z")).toBe(true);
    expect(hasStarted("2999-01-01T00:00:00Z")).toBe(false);
  });

  it("round-trips local datetime input through UTC ISO", () => {
    const local = "2030-05-06T19:30";
    expect(isoToLocalInput(localInputToIso(local))).toBe(local);
  });

  it("converts search dates to UTC and leaves blanks empty", () => {
    const params = toSearchParams({ name: "rock", date_from: "2030-05-06T19:30", date_to: "" });
    expect(params.date_from).toMatch(/Z$/);
    expect(params.date_to).toBe("");
    expect(params.name).toBe("rock");
  });
});
