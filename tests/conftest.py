"""Point the app's store at a throwaway DB before roundup.app is imported."""

import os
import tempfile

os.environ.setdefault("ROUNDUP_DB", os.path.join(tempfile.gettempdir(), "roundup-apitest.db"))
