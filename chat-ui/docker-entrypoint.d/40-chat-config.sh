#!/bin/sh
set -e
esc=$(printf '%s' "${CHAT_MODEL}" | sed 's/\\/\\\\/g; s/"/\\"/g')
printf 'window.CHAT_CONFIG = { model: "%s" };\n' "$esc" > /usr/share/nginx/html/config.js
