# Changelog

## 0.5.0

- Split the Python server from the Foxy Robot Setup web application.
- Adopt a Python 3.10+ `pyproject.toml` and `src/` package layout.
- Add pip console commands for USB, stdio, and TCP/TLS transports.
- Add explicit systemd installation and removal commands.
- Derive the advertised software version from installed package metadata.
- Remove web assets and GitHub Pages assumptions from the server package.
- Keep capability registration and registry creation per connection.
- Advertise built-in Linux capabilities only when their required host tools are available.
