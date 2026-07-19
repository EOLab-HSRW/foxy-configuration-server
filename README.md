# Foxy Configuration Server

Python 3.10+ implementation of the transport-neutral Foxy Configuration Protocol (FCP/1).

The Python package contains the protocol core, capability providers, Linux backends, and thin USB, stdio, and TCP/TLS transports. It intentionally contains no web portal assets.

## Install the latest GitHub release on Ubuntu

Releases are published only on the repository's GitHub Releases page. Nothing is uploaded to PyPI.

The production installation uses Ubuntu's stock `python3` interpreter directly. It does not create a virtual environment. The commands below install the small set of tools that may be missing from a bare Ubuntu image, download the prebuilt wheel bundle from the latest GitHub release, and install it system-wide.

Set `REPOSITORY` to this repository's `owner/name` value:

```bash
REPOSITORY="YOUR-GITHUB-OWNER/foxy-configuration-server"
INSTALL_DIR="$(mktemp -d)"

sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
  ca-certificates \
  curl \
  python3 \
  python3-pip \
  tar

curl -fsSL \
  "https://github.com/${REPOSITORY}/releases/latest/download/foxy-configuration-server-latest-wheel.tar.gz" \
  | tar -xz -C "${INSTALL_DIR}"

PIP_SYSTEM_FLAG=""
if python3 -m pip install --help | grep -q -- '--break-system-packages'; then
  PIP_SYSTEM_FLAG="--break-system-packages"
fi

sudo python3 -m pip install \
  --no-cache-dir \
  --upgrade \
  ${PIP_SYSTEM_FLAG} \
  "${INSTALL_DIR}"/*.whl

rm -rf "${INSTALL_DIR}"
```

`--break-system-packages` is selected automatically on Ubuntu releases that enforce PEP 668. This is intentional for a controlled machine image where the application is baked into the operating-system Python environment. The project has no third-party runtime Python dependencies.

After the machine has booted with systemd, install and start the service:

```bash
sudo fcp-install-systemd
```

Do not run `fcp-install-systemd` inside a normal Docker build or a chroot where systemd is not running. It writes systemd units and calls `systemctl`. For an offline machine-image build, install the Python package during the build and invoke `fcp-install-systemd` from first-boot provisioning.

### Bake it into a Dockerfile or Ubuntu image build

The following example uses the stock Ubuntu Python installation and no virtual environment:

```dockerfile
FROM ubuntu:24.04

ARG REPOSITORY="YOUR-GITHUB-OWNER/foxy-configuration-server"
# Change this argument for each image build when the builder uses layer caching.
ARG FOXY_RELEASE_REFRESH="0"

RUN set -eux; \
    echo "Release refresh: ${FOXY_RELEASE_REFRESH}"; \
    apt-get update; \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        python3 \
        python3-pip \
        tar; \
    rm -rf /var/lib/apt/lists/*; \
    install -d -m 0755 /tmp/foxy-install; \
    curl -fsSL \
        "https://github.com/${REPOSITORY}/releases/latest/download/foxy-configuration-server-latest-wheel.tar.gz" \
        | tar -xz -C /tmp/foxy-install; \
    PIP_SYSTEM_FLAG=""; \
    if python3 -m pip install --help | grep -q -- '--break-system-packages'; then \
        PIP_SYSTEM_FLAG="--break-system-packages"; \
    fi; \
    python3 -m pip install \
        --no-cache-dir \
        --upgrade \
        ${PIP_SYSTEM_FLAG} \
        /tmp/foxy-install/*.whl; \
    rm -rf /tmp/foxy-install
```

The release URL contains no version. It always resolves to the release currently marked `latest` on GitHub. Docker and other image builders can still reuse an old cached layer, so either build with cache disabled or change `FOXY_RELEASE_REFRESH` for each build, for example:

```bash
docker build \
  --build-arg FOXY_RELEASE_REFRESH="$(date -u +%Y%m%d%H%M%S)" \
  -t foxy-ubuntu:latest .
```

### Upgrade an existing machine

Run the same versionless download and install sequence again, then restart the service:

```bash
REPOSITORY="YOUR-GITHUB-OWNER/foxy-configuration-server"
INSTALL_DIR="$(mktemp -d)"

curl -fsSL \
  "https://github.com/${REPOSITORY}/releases/latest/download/foxy-configuration-server-latest-wheel.tar.gz" \
  | tar -xz -C "${INSTALL_DIR}"

PIP_SYSTEM_FLAG=""
if python3 -m pip install --help | grep -q -- '--break-system-packages'; then
  PIP_SYSTEM_FLAG="--break-system-packages"
fi

sudo python3 -m pip install \
  --no-cache-dir \
  --upgrade \
  ${PIP_SYSTEM_FLAG} \
  "${INSTALL_DIR}"/*.whl
rm -rf "${INSTALL_DIR}"

sudo systemctl restart fcp-usbd
```

Versioned wheel and source-distribution files remain attached to every release for pinned or offline installations.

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
- the versioned source distribution;
- `foxy-configuration-server-latest-wheel.tar.gz`, a stable bundle containing the prebuilt wheel for bare Ubuntu installations; and
- `foxy-configuration-server-latest.tar.gz`, a stable source-distribution asset.

The workflow can also be started manually to validate and build the package, but only a pushed version tag publishes a release.

## Install from a local checkout

To bake a local checkout into the stock Ubuntu Python environment:

```bash
sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
  python3 \
  python3-pip

PIP_SYSTEM_FLAG=""
if python3 -m pip install --help | grep -q -- '--break-system-packages'; then
  PIP_SYSTEM_FLAG="--break-system-packages"
fi

sudo python3 -m pip install \
  --no-cache-dir \
  --upgrade \
  ${PIP_SYSTEM_FLAG} \
  .
```

Run `sudo fcp-install-systemd` after boot, when systemd is active.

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
