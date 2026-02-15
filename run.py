#!/usr/bin/env python3
"""Startup script for Stock Report Application."""

import sys
import os

# Add user local bin to PATH for uvicorn
os.environ["PATH"] = os.path.expanduser("~/.local/bin") + ":" + os.environ.get("PATH", "")

import uvicorn

if __name__ == "__main__":
    print("Starting Stock Report Application...")
    print("Access at: http://localhost:8000")
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
