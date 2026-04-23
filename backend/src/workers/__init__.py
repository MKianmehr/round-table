"""ARQ async worker.

Run via:

    arq src.workers.settings.WorkerSettings

The worker constructs its own ``Resources`` instance on startup (separate
from the FastAPI app's resources, since they live in different processes).
"""
