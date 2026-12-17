#!/bin/sh
# Her açılışta şemayı güncel tutar (idempotent), sonra asıl komutu çalıştırır.
set -e
if [ "${RUN_MIGRATIONS:-1}" = "1" ]; then
  flask db upgrade
fi
exec "$@"
