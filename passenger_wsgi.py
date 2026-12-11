"""Entry point for cPanel "Setup Python App" (Phusion Passenger) on GoDaddy shared hosting."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lost_and_found_project.wsgi import application  # noqa: E402,F401
