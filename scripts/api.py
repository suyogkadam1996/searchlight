"""Open the door for other programs, until Ctrl+C.

    python scripts/api.py

Then look at it in the browser. In Cloud Shell: Web Preview, port 8080.
"""

import os

import uvicorn
from _start import connect_to_shop, load_model

from searchlight.api import create_app

connect_to_shop().close()  # a clear message if something is missing
# Only this computer can reach it. Online, a server with a login or a limit belongs in front of it.
print("The door is open: http://localhost:8080   (Ctrl+C closes it)", flush=True)
uvicorn.run(create_app(os.environ["DATABASE_URL"], load_model), host="127.0.0.1", port=8080, log_level="warning")
