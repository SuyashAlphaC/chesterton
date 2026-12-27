#!/usr/bin/env bash
# Prepare the local Django experiment on Linux with dynamically linked CPython.
set -euo pipefail
root=${1:?supply a scratch directory}
mkdir -p "$root"
cd "$root"
uv venv --allow-existing --python "${PYTHON:-/usr/bin/python3}" py
uv pip install --python py/bin/python asgiref==3.14.0 sqlparse==0.6.1 tblib==3.2.2 tzdata==2026.6

checkout() {
    local dir=$1 sha=$2
    if [[ ! -e $dir ]]; then
        git init -q "$dir"
        git -C "$dir" fetch --depth=1 https://github.com/django/django.git "$sha"
        git -C "$dir" checkout -q --detach FETCH_HEAD
    fi
    test "$(git -C "$dir" rev-parse HEAD)" = "$sha"
}
checkout prior 0c487aa3a7b2417481bf48c1e5355c855873e210
checkout django bb4be85f88aa6535bcebf2cf2f7ea5661d8b45b5

sqlite() {
    local year=$1 id=$2 digest=$3 version=$4 dir="v${2:0:3}"
    mkdir -p "$dir"
    if [[ ! -f $dir/source.zip ]]; then
        curl -fsSL "https://www.sqlite.org/$year/sqlite-amalgamation-$id.zip" -o "$dir/source.zip"
    fi
    echo "$digest  $dir/source.zip" | sha256sum --check -
    unzip -qo "$dir/source.zip" "sqlite-amalgamation-$id/sqlite3.c"
    gcc -O0 -fPIC -shared -DSQLITE_ENABLE_DESERIALIZE -DSQLITE_ENABLE_JSON1 \
        -DSQLITE_ENABLE_COLUMN_METADATA -DSQLITE_ENABLE_FTS5 -DSQLITE_ENABLE_RTREE \
        -DSQLITE_ENABLE_MATH_FUNCTIONS -Wl,-soname,libsqlite3.so.0 \
        "sqlite-amalgamation-$id/sqlite3.c" -lm -o "$dir/libsqlite3.so.0"
    test "$(LD_LIBRARY_PATH="$PWD/$dir" py/bin/python -c 'import sqlite3; print(sqlite3.sqlite_version)')" = "$version"
}
sqlite 2020 3310100 f3c79bc9f4162d0b06fa9fe09ee6ccd23bb99ce310b792c5145f87fbcc30efca 3.31.1
sqlite 2022 3370200 cb25df0fb90b77be6660f6ace641bbea88f3d0441110d394ce418f35f7561bb0 3.37.2
sqlite 2024 3470200 aa73d8748095808471deaa8e6f34aa700e37f2f787f4425744f53fdd15a89c40 3.47.2
