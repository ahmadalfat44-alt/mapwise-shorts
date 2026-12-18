"""Login Google sekali (membuat/memperbarui config\\token.json). Mencetak URL login lalu menunggu."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mapwise.google_auth import SCOPES, credentials  # noqa: E402

c = credentials()
print("LOGIN OK | scopes:", sorted(c.scopes or SCOPES), "| refresh_token:", bool(c.refresh_token), flush=True)
