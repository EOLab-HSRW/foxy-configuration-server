# Foxy Configuration Server

Python 3.10+ implementation of the transport-neutral Foxy Configuration Protocol (FCP/1).

The Python package contains the protocol core, capability providers, Linux backends, and thin USB, stdio, and TCP/TLS transports. It intentionally contains no web portal assets.

## Install the latest GitHub release

Releases are published as wheel and source-distribution assets on the repository's GitHub Releases page. Nothing is uploaded to PyPI.

Create a dedicated virtual environment, then install the stable `latest` release asset. Set `REPOSITORY` to this repository's `owner/name` value once; the command does not contain a package version and continues to follow the newest GitHub release:

```bash
REPOSITORY="YOUR-GITHUB-OWNER/foxy-configuration-server"

sudo python3.10 -m venv /opt/foxy/fcp-server
sudo /opt/foxy/fcp-server/bin/python -m pip install --upgrade pip
sudo /opt/foxy/fcp-server/bin/python -m pip install --upgrade \
  "https://github.com/${REPOSITORY}/releases/latest/download/foxy-configuration-server-latest.tar.gz"
sudo /opt/foxy/fcp-server/bin/fcp-install-systemd
```

Run the same install command later to upgrade to the newest release, then restart the service:

```bash
REPOSITORY="YOUR-GITHUB-OWNER/foxy-configuration-server"

sudo /opt/foxy/fcp-server/bin/python -m pip install --upgrade \
  "https://github.com/${REPOSITORY}/releases/latest/download/foxy-configuration-server-latest.tar.gz"
sudo systemctl restart fcp-usbd
```

The stable asset is a source distribution, so installation requires the normal Python build tooling available through `pip`. Versioned wheel and source-distribution files are also attached to every release for pinned or offline installations.

## Install for development

```bash
python3.10 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
pytest
```

## Build a wheel and source distribution

```bash
python -m build
```

The artifacts are written to `dist/`. The release workflow attaches them to GitHub Releases; it does not publish them to PyPI.

## Create a release

The `.github/workflows/release.yml` workflow runs for tags in the form `vX.Y.Z`. Before tagging, update the version in both `pyproject.toml` and `src/foxy_configuration_server/__init__.py`, commit the change, then push the matching tag:

```bash
git tag v0.5.0
git push origin v0.5.0
```

The workflow verifies that the tag and both package version declarations match, runs the tests, builds the distributions, smoke-tests the wheel, and creates the GitHub release with:

- the versioned wheel;
- the versioned source distribution; and
- `foxy-configuration-server-latest.tar.gz`, a stable asset name used by the versionless install command above.

The workflow can also be started manually to validate and build the package, but only a pushed version tag publishes a release.

## Install from a local checkout

A dedicated virtual environment keeps updates predictable:

```bash
sudo python3.10 -m venv /opt/foxy/fcp-server
sudo /opt/foxy/fcp-server/bin/python -m pip install --upgrade .
sudo /opt/foxy/fcp-server/bin/fcp-install-systemd
```

## Console commands

```text
fcp-usbd       FCP over a serial or CDC-ACM character device
fcp-stdio      one FCP session over stdin/stdout, suitable for SSH
fcp-networkd   FCP over TCP with mutual TLS or loopback-only test mode
```

Examples:

```bash
fcp-usbd --device /dev/ttyGS0
fcp-stdio --mock
fcp-networkd --mock --listen 127.0.0.1:7443 --insecure-loopback
```

The network service is not enabled by the systemd installer. Configure mutual TLS first; do not expose plaintext FCP on a LAN.

## Configuration

Systemd reads `/etc/foxy/fcp-server.env` when installed. Supported environment variables include:

```text
FCP_ROBOT_MODEL
FCP_ROS_ENV
FCP_REVISION_FILE
FCP_ROS_SERVICES
FCP_PRINCIPAL
FCP_USB_DEVICE
FCP_CAPABILITIES
FCP_NETWORK_LISTEN
FCP_TLS_CERT
FCP_TLS_KEY
FCP_CLIENT_CA
```

Built-in Linux capabilities are installed only when their required host tools are present (`hostnamectl`/`systemctl`, `nmcli`, and `systemd-run`). Capability selection is then performed per connection by the product composition layer. The FCP core contains no hostname, ROS, Wi-Fi, reboot, Jetson, USB, or NetworkManager behavior.

See `docs/ARCHITECTURE.md`, `docs/FCP-v1.md`, and `docs/CAPABILITIES.md`.
