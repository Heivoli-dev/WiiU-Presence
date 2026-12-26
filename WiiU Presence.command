#!/bin/zsh
cd "${0:A:h}" || exit 1
if [[ ! -x .venv/bin/python ]]; then
    python3 -m venv .venv || exit 1
fi
.venv/bin/python -c 'import pypresence' 2>/dev/null || .venv/bin/python -m pip install -r requirements.txt || exit 1
echo "WiiU Presence • Adresse du Mac à saisir dans Aroma"
for interface in en0 en1; do
    /usr/sbin/ipconfig getifaddr "$interface" 2>/dev/null
done
exec .venv/bin/python terminal.py "$@"
