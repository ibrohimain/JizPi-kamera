"""EduVision web ilovasini ishga tushirish."""

from __future__ import annotations

import logging
import os

import uvicorn


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    host = os.getenv("JIZPI_HOST", "0.0.0.0")
    port = int(os.getenv("JIZPI_PORT", "8045"))
    uvicorn.run(
        "app.web_server:app",
        host=host,
        port=port,
        reload=False,
        workers=1,
    )


if __name__ == "__main__":
    main()
