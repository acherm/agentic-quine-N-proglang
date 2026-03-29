#!/usr/bin/env python3
"""Generate a direct 3-language quine relay."""

from __future__ import annotations

import json
from pathlib import Path
import re
import textwrap


ROOT = Path(__file__).resolve().parent
TOKENS = {
    "__P__": "python",
    "__R__": "ruby",
    "__J__": "javascript",
}


raw_templates = {
    "python": textwrap.dedent(
        """\
        # Python stage of the Prism relay.
        # Run: python3 relay.py > relay.rb
        import json
        import re

        P = @P@
        R = @R@
        J = @J@

        def emit(template):
            values = {
                "@" + "P@": json.dumps(P),
                "@" + "R@": json.dumps(R),
                "@" + "J@": json.dumps(J),
            }
            pattern = re.compile("|".join(re.escape(key) for key in values))
            return pattern.sub(lambda match: values[match.group(0)], template)

        print(emit(R), end="")
        """
    ),
    "ruby": textwrap.dedent(
        """\
        # Ruby stage of the Prism relay.
        # Run: ruby relay.rb > relay.js
        require "json"

        P = @P@
        R = @R@
        J = @J@

        def emit(template, p, r, j)
          values = {
            "@" + "P@" => JSON.generate(p),
            "@" + "R@" => JSON.generate(r),
            "@" + "J@" => JSON.generate(j),
          }
          pattern = Regexp.union(values.keys)
          template.gsub(pattern) { |key| values[key] }
        end

        print emit(J, P, R, J)
        """
    ),
    "javascript": textwrap.dedent(
        """\
        // JavaScript stage of the Prism relay.
        // Run: node relay.js > relay.py
        const P = @P@;
        const R = @R@;
        const J = @J@;

        const emit = (template) => {
          const values = {
            ["@" + "P@"]: JSON.stringify(P),
            ["@" + "R@"]: JSON.stringify(R),
            ["@" + "J@"]: JSON.stringify(J),
          };
          const pattern = new RegExp(Object.keys(values).join("|"), "g");
          return template.replace(pattern, (key) => values[key]);
        };

        process.stdout.write(emit(P));
        """
    ),
}


def prepare(template: str) -> str:
    return (
        template.replace("@P@", "__P__")
        .replace("@R@", "__R__")
        .replace("@J@", "__J__")
    )


source_templates = {
    language: prepare(template) for language, template in raw_templates.items()
}


def fill(template: str) -> str:
    pattern = re.compile("|".join(re.escape(token) for token in TOKENS))
    return pattern.sub(
        lambda match: json.dumps(raw_templates[TOKENS[match.group(0)]]),
        template,
    )


def main() -> None:
    outputs = {
        "relay.py": "python",
        "relay.rb": "ruby",
        "relay.js": "javascript",
    }
    for filename, language in outputs.items():
        (ROOT / filename).write_text(
            fill(source_templates[language]),
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
