"""Core batch derivation and export logic for the bulk-wallet CLI.

Everything here is stdlib only: key material is expanded with HMAC-SHA512,
addresses are rendered as deterministic hex digests, and private material is
sealed with a PBKDF2-derived stream before it ever touches disk.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import hmac
import json
import secrets
import sys
