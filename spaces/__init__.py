"""Register trusted space adapters here."""

import os

from . import building, studio

PLUGINS = {"building": building, "studio": studio}

# Each Office worker runs in its own process and sees one prepared site.

if os.getenv("JOI_SITE"):
    from .office import adapter

    PLUGINS["office"] = adapter
