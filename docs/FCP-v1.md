# Foxy Configuration Protocol — FCP/1 core

FCP/1 is a transport-neutral request/response protocol over a reliable ordered byte stream. The core defines JSON messages, discovery, session rules, dispatch, and standard errors. Robot behavior is defined by independently versioned capability profiles.

## Stream framing

Each message is one compact UTF-8 JSON object followed by LF (`0x0A`). CRLF may be accepted. The maximum frame body is 16 KiB. No banner, prompt, login console, shell output, or diagnostic logging may share the stream.

## Request

```json
{"v":1,"id":1,"op":"hello","args":{}}
```

Required fields:

- `v`: FCP major version.
- `id`: unsigned request identifier from 1 through 4294967295.
- `op`: non-empty operation name.
- `args`: operation argument object.

Unknown envelope fields are rejected. Capability profiles own argument validation.

## Success response

```json
{"v":1,"id":1,"ok":true,"data":{}}
```

## Error response

```json
{"v":1,"id":1,"ok":false,"error":{"code":"invalid_argument","message":"...","path":"args.value"}}
```

Core error codes:

```text
invalid_json
invalid_frame
unsupported_version
unknown_operation
invalid_argument
operation_failed
internal_error
```

Capability profiles may use stable domain codes including `conflict`, `timeout`, `not_found`, `not_supported`, `busy`, and `unauthorized`.

## Session and discovery

The first valid request in each transport connection must be:

```json
{"v":1,"id":1,"op":"hello","args":{}}
```

Response:

```json
{"v":1,"id":1,"ok":true,"data":{"protocol":1,"capabilities":["device/1","config/1"]}}
```

`hello` accepts no arguments and carries no client identity. Capability identifiers are opaque, versioned strings.

## Capability invariant

- `hello` is the only core operation.
- Every other registered operation must belong to exactly one advertised capability.
- Registration of a capability and its complete operation set is atomic.
- A server must advertise only capabilities installed and usable for that connection.
- An absent capability implies that its operations are not registered and return `unknown_operation`.

## Per-connection composition

A server may select capabilities using transport-established context such as a TLS principal or local socket identity. That context is not part of the FCP wire protocol. Each connection has an independent session and frozen operation registry.

## Compatibility

- New capability profiles do not require a new FCP major version.
- Breaking capability changes use a new profile identifier, such as `wifi/2`.
- Breaking framing or envelope changes require FCP/2.
- Clients ignore unknown response fields and capability identifiers.
- Servers reject unknown envelope fields.

## Transport independence

USB CDC-ACM, serial, TCP, TLS, Unix sockets, SSH stdio, and serial-to-network bridges may carry the same FCP frames. Authentication and encryption are transport concerns and must not be implemented using self-reported fields inside `hello`.
