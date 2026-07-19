# Network transport profile

FCP frames are unchanged over USB, SSH, TCP, and TLS. One network connection represents one FCP session and has its own request-ID namespace and capability registry.

## Development modes

### SSH stdio

```bash
ssh robot@robot.local sudo /opt/foxy/fcp-server/bin/fcp-stdio
```

SSH is the preferred initial remote transport because authentication and encryption already exist.

### Plaintext TCP

Plaintext is accepted only when `--insecure-loopback` is supplied and the listener is a loopback address. It is intended for tests and local process integration only.

## Production mode

Use mutual TLS. The server certificate identifies the robot and the client certificate identifies the remote principal. `fcp-networkd` requires all three TLS inputs:

- server certificate
- server private key
- client CA certificate

A product policy can advertise read-only capabilities to one principal and administrative capabilities to another.

## External network adapter

A separate hardware adapter should authenticate the network connection and bridge complete LF-delimited FCP frames to USB serial. It should not translate operation names or construct capability responses. Initially permit one upstream client per robot serial stream.
