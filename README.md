# Prism Relay

`Prism Relay` is a new 3-language quine relay:

```text
Python -> Ruby -> JavaScript -> Python
```

Each stage carries the same base64-encoded JSON payload of language templates. Running a stage decodes the payload, picks the next template, and replaces only the first `__PAYLOAD_B64__` slot so the emitted source gets the concrete payload without destroying the marker needed for the following hop.

## Files

- `generate_chain.py`: regenerates the three relay stages from the shared templates.
- `relay.py`: Python stage, emits `relay.rb`.
- `relay.rb`: Ruby stage, emits `relay.js`.
- `relay.js`: Node.js stage, emits `relay.py`.
- `verify.sh`: runs the full cycle and checks byte-for-byte equality.

## Regenerate

```sh
python3 generate_chain.py
```

## Verify

```sh
./verify.sh
```

If verification succeeds, the script prints:

```text
verified: Python -> Ruby -> JavaScript -> Python
```
