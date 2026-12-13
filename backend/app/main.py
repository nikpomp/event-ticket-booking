"""FastAPI application entrypoint."""
from fastapi import FastAPI

app = FastAPI(title="Event Ticket Booking API")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
