# Prism Relay

`Prism Relay` is a direct 3-language quine relay:

```text
Python -> Ruby -> JavaScript -> Python
```

## Construction

Each stage stores the three raw relay templates directly as string literals. Those raw templates contain live relay markers:

```text
@P@  @R@  @J@
```

At runtime, a stage emits the next one by replacing those markers in a single pass with quoted copies of the raw Python, Ruby, and JavaScript templates. The quoting is done with native JSON-string emitters:

- Python: `json.dumps`
- Ruby: `JSON.generate`
- JavaScript: `JSON.stringify`

There is no shared archive, no base64 payload, and no decode step in the relay itself.

## Files

- `generate_chain.py`: materializes the concrete relay files from the raw templates.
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
