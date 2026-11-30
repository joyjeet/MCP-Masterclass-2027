#!/usr/bin/env bash
# Install a checksum-verified Node 24 LTS into .tools/node24 without touching any system Node.
# macOS/Linux. Windows: use the official MSI for the same version, or `nvm-windows install 24.22.3`.
set -euo pipefail
VERSION="${NODE_VERSION:-v24.22.3}"
case "$(uname -s)-$(uname -m)" in
  Darwin-x86_64) ARCH=darwin-x64 ;; Darwin-arm64) ARCH=darwin-arm64 ;;
  Linux-x86_64) ARCH=linux-x64 ;; Linux-aarch64) ARCH=linux-arm64 ;;
  *) echo "unsupported platform" >&2; exit 1 ;;
esac
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; mkdir -p "$ROOT/.tools"; cd "$ROOT/.tools"
F="node-$VERSION-$ARCH.tar.gz"
curl -sfO "https://nodejs.org/dist/$VERSION/$F"
curl -sf "https://nodejs.org/dist/$VERSION/SHASUMS256.txt" | grep " $F\$" > node.sha256
shasum -a 256 -c node.sha256 && rm node.sha256
tar xzf "$F" && rm "$F" && ln -sfn "node-$VERSION-$ARCH" node24
echo "Installed: $(node24/bin/node --version). Use: export PATH=\"$ROOT/.tools/node24/bin:\$PATH\""
