#!/usr/bin/env bash
# Fail when extracting the strings again would change the English catalogue.
# The extraction date is ignored. GNU gettext is installed here when CI is
# set, where the runner lacks it, and is required everywhere else.
set -euo pipefail

if ! command -v msguniq >/dev/null; then
    if [ -n "${CI:-}" ]; then
        sudo apt-get install --yes --quiet gettext >/dev/null
    else
        echo "GNU gettext is needed to check the catalogue (msguniq not found)." >&2
        exit 1
    fi
fi

root="$(git rev-parse --show-toplevel)"
cd "$root/mvp_accounts"
uv run python ../manage.py makemessages -l en --verbosity 0
cd "$root"
if git diff -I'^"POT-Creation-Date' --exit-code --quiet -- mvp_accounts/locale; then
    git checkout --quiet -- mvp_accounts/locale
else
    echo "mvp_accounts/locale is out of date: stage the rebuilt catalogue." >&2
    exit 1
fi
