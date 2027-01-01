#!/bin/sh
# SPDX-License-Identifier: MIT
# Atlas at the direction of Drake Stapleton
# Build the program for this project's chip into out/blood.
set -eu
cd "$(dirname "$0")"
sh engine/build.sh x86 out/blood
