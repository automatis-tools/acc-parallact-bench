#!/bin/bash
# Pack an ACC checkout and install it in a new isolated home. One home per build: the managed
# runtime keeps its generation while the version number is unchanged.
# usage: make_home.sh <checkout> <home name>
set -euo pipefail
H=~/.acc-parallact-bench/homes/$2; [ ! -e "$H" ] || { echo "$H exists" >&2; exit 1; }
mkdir -p "$H"/{home/Library,data,prefix,pack}; ln -s ~/Library/Keychains "$H/home/Library/Keychains"
(cd "$1" && git rev-parse HEAD > "$H/commit" && [ -z "$(git status --porcelain)" ] && npm pack --silent --pack-destination "$H/pack")
shasum -a 256 "$H"/pack/*.tgz
HOME=$H/home npm_config_cache=$H/npm-cache npm i -g --silent --prefix "$H/prefix" "$H"/pack/*.tgz
env -i PATH="$H/prefix/bin:$(dirname "$(which node)"):$HOME/.local/bin:/usr/bin:/bin" HOME="$H/home" USER="$USER" \
  ACC_DATA_HOME="$H/data" ACC_NO_UPDATE_CHECK=1 "$H/prefix/bin/acc" install --adapter claude_code --delivery actionable
