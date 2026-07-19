# FCP implementation architecture

## Dependency direction

```text
entry points ──> transports ──> FCP application
     │                              │
     └────────> product composition ┤
                    │               │
                    v               v
               capabilities ──> FCP registry/errors
                    │
                    v
                 backends
```

Forbidden dependencies:

- `src/foxy_configuration_server/fcp` must not import transports, product capabilities, or backends.
- `src/foxy_configuration_server/backends` must not import FCP.
- transports must not know operation names or capability identifiers.
- backends must not validate FCP envelopes or construct FCP responses.

## Per-connection lifecycle

1. A transport accepts or opens a byte stream.
2. It creates a `SessionContext` containing transport metadata established outside FCP.
3. `FCPApplication.open_session(context)` calls the product registry factory.
4. The product installs the capabilities allowed for that context.
5. The registry is frozen.
6. `hello` advertises the frozen registry.
7. The transport forwards frames until the connection closes.

There is no global mutable FCP session or global registry.

## Capability invariant

Every non-core operation is registered atomically with one capability identifier. An operation cannot be installed without advertising its capability. This prevents hidden compatibility endpoints and keeps discovery authoritative.

## Backend boundary

Backends return typed domain models from `src/foxy_configuration_server/backends/models.py`, not dictionaries shaped like FCP responses. They report `BackendError` values such as `conflict`, `timeout`, and `not_found`. Capability providers serialize the domain models and translate failures to FCP `ProtocolError` responses. A backend can therefore be reused by a CLI, D-Bus service, HTTP service, or tests without importing the FCP package.

State-changing backends use process-level locks. Multiple TCP/TLS sessions may run concurrently, but configuration revision checks and NetworkManager mutations are serialized within the daemon.

## Network authorization

Authentication belongs to the transport. Authorization belongs to product composition. The FCP core only carries a transport-created `SessionContext` to handlers and does not trust wire-supplied identity metadata.
