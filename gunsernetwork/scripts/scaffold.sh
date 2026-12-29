#!/usr/bin/env bash
# Butuh Go dan Ignite CLI. Membuat chain di ./gsrchain
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
ignite cosmos scaffold chain gsrchain --address-prefix gsr --no-module
cd gsrchain
ignite cosmos scaffold module gsr --dep bank
ignite cosmos scaffold message register referrer --module gsr
ignite cosmos scaffold message start-mining --module gsr
ignite cosmos scaffold message claim-reward --module gsr
ignite cosmos scaffold message validate-referral referee --module gsr
cp "$ROOT/chain/config.yml" config.yml
ignite cosmos chain serve
