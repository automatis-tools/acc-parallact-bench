#!/bin/bash
# A home for Claude Code and Codex in one pair. With an ACC archive, ACC is installed for both clients.
# Codex signs in with a copy of ~/.codex/auth.json: delete the home after the run.
# usage: make_mix_home.sh <home name> [<acc archive>]
set -euo pipefail
RT=~/.acc-parallact-bench; H=$RT/homes/$1; [ ! -e "$H" ] || { echo "$H exists" >&2; exit 1; }
mkdir -p "$H"/{home/Library,home/.codex,data}; ln -s ~/Library/Keychains "$H/home/Library/Keychains"
install -m 600 ~/.codex/auth.json "$H/home/.codex/auth.json"
printf 'model = "gpt-6.2-sol"\nmodel_reasoning_effort = "high"\n' > "$H/home/.codex/config.toml"
[ $# -ge 2 ] || exit 0
mkdir -p "$H/pack"; cp "$2" "$H/pack/"; shasum -a 256 "$H"/pack/*.tgz
HOME=$H/home npm_config_cache=$H/npm-cache npm i -g --silent --prefix "$H/prefix" "$H"/pack/*.tgz
for a in claude_code codex; do
  (cd "$RT/tmp" && env -i PATH="$H/prefix/bin:$RT/client/codexbin:$(dirname "$(which node)"):$HOME/.local/bin:/usr/bin:/bin" HOME="$H/home" \
    CODEX_HOME="$H/home/.codex" USER="$USER" ACC_DATA_HOME="$H/data" ACC_NO_UPDATE_CHECK=1 \
    "$H/prefix/bin/acc" install --adapter $a --delivery actionable </dev/null)
done
