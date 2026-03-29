#!/usr/bin/env python3
"""Cross-interpreter test for the Whitespace -> FALSE -> FRACTRAN chain.

This script compares:
  1. direct FRACTRAN execution in Python,
  2. the external Rfractran package,
  3. the fixed MiniFALSE interpreter,
  4. the full MiniWhitespace -> MiniFALSE -> FRACTRAN chain.
"""

from __future__ import annotations

from chain import (
    decode_exact_power,
    encode_multiply_input,
    powers_of_two_exponents,
    verify_against_rfractran,
    verify_trace_against_rfractran,
)
from register_machine import verify_machine


def main() -> int:
    samples = [
        ("strip_twos", 40),
        ("halve_then_triple", 14),
        ("quarter_then_five", 28),
        ("multiply", encode_multiply_input(3, 2)),
        ("multiply", encode_multiply_input(4, 3)),
    ]

    for name, n in samples:
        info = verify_against_rfractran(name, n)
        final_value = info["chained_final"][0]
        summary = f"[PASS] {name}({n}) -> {final_value} after {len(info['python_trace']) - 1} steps"
        if name == "multiply":
            power = decode_exact_power(final_value, 5)
            summary += f" = 5^{power}"
        print(summary)

    prime_info = verify_trace_against_rfractran("prime_generator", 2, 4000)
    exponents = powers_of_two_exponents(prime_info["chained_trace"], skip_first=True)[:5]
    print(
        "[PASS] prime_generator(2) trace prefix matches Rfractran for 4000 steps; "
        f"first primes = {exponents}"
    )

    for n in (5, 6):
        info = verify_machine("power_of_two", [n, 0, 0])
        print(
            f"[PASS] compiled power_of_two({n}) -> registers {info['direct_regs']}"
        )

    for n in (7, 8):
        info = verify_machine("fibonacci", [n, 0, 0, 0, 0, 0])
        print(
            f"[PASS] compiled fibonacci({n}) -> registers {info['direct_regs']}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
