#!/usr/bin/env bash
# Copyright 2026, Pulumi Corporation.
set -euo pipefail

if [[ ! -x /usr/lib/wine/wine64 ]]; then
    apt-get update -qq
    apt-get install --no-install-recommends -y wine64
fi

work=$(mktemp -d)
unzip -q windows-amd64-release.zip -d "$work"
cd "$work"
export WINEPREFIX="$work/prefix" PULUMI_SKIP_UPDATE_CHECK=true PULUMI_CONFIG_PASSPHRASE=''
cli() {
    /usr/lib/wine/wine64 pulumi/bin/pulumi.exe "$@"
}

cli version
cli login --local
printf 'name: wincheck\nruntime: go\n' > Pulumi.yaml
cli stack init smoke --non-interactive
cli config set greeting hello
value=$(cli config get greeting)
[[ ${value%$'\r'} == hello ]]
cli stack rm smoke --yes
