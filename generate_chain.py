#!/usr/bin/env python3
"""Generate a 3-language quine relay."""

from __future__ import annotations

import base64
import json
from pathlib import Path
import textwrap


ROOT = Path(__file__).resolve().parent
SLOT = "__PAYLOAD_B64__"


templates = {
    "python": textwrap.dedent(
        f"""\
        # Python stage of the Prism relay.
        # Run: python3 relay.py > relay.rb
        import base64
        import json

        B64 = "{SLOT}"
        templates = json.loads(base64.b64decode(B64).decode("utf-8"))
        print(templates["ruby"].replace("{SLOT}", B64, 1), end="")
        """
    ),
    "ruby": textwrap.dedent(
        f"""\
        # Ruby stage of the Prism relay.
        # Run: ruby relay.rb > relay.js
        require "base64"
        require "json"

        b64 = "{SLOT}"
        templates = JSON.parse(Base64.decode64(b64))
        print templates["javascript"].sub("{SLOT}", b64)
        """
    ),
    "javascript": textwrap.dedent(
        f"""\
        // JavaScript stage of the Prism relay.
        // Run: node relay.js > relay.py
        const B64 = "{SLOT}";
        const templates = JSON.parse(Buffer.from(B64, "base64").toString("utf8"));
        process.stdout.write(templates["python"].replace("{SLOT}", B64));
        """
    ),
}


def main() -> None:
    payload = base64.b64encode(
        json.dumps(templates, sort_keys=True).encode("utf-8")
    ).decode("ascii")
    outputs = {
        "relay.py": "python",
        "relay.rb": "ruby",
        "relay.js": "javascript",
    }
    for filename, key in outputs.items():
        source = templates[key].replace(SLOT, payload, 1)
        (ROOT / filename).write_text(source, encoding="utf-8")


if __name__ == "__main__":
    main()
