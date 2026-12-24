#!/usr/bin/env bash
# Corre Avisame dentro de un repositorio y guarda la memoria en la rama «memoria»,
# que tiene siempre un solo commit para no llenar el historial.
set -euo pipefail

programa="$(cd "$(dirname "$0")" && pwd)"
memoria="${RUNNER_TEMP:-$(mktemp -d)}/memoria.json"
rm -f "$memoria"

# Un código distinto de 2 es un error de conexión: seguir borraría lo recordado
estado=0
git ls-remote --exit-code --heads origin memoria > /dev/null || estado=$?
anterior=""
if [ "$estado" -eq 0 ]; then
  git fetch --quiet --depth=1 origin memoria
  anterior="$(git rev-parse FETCH_HEAD:memoria.json)"
  git cat-file blob "$anterior" > "$memoria"
elif [ "$estado" -ne 2 ]; then
  echo "No pude leer la memoria del repositorio."
  exit 1
fi

salida=0
PYTHONPATH="$programa" "${PYTHON:-python3}" -m avisame "$@" --memoria "$memoria" || salida=$?

if [ -f "$memoria" ]; then
  nueva="$(git hash-object -w --no-filters "$memoria")"
  if [ "$nueva" != "$anterior" ]; then
    arbol="$(printf '100644 blob %s\tmemoria.json\n' "$nueva" | git mktree)"
    commit="$(git -c user.name=Avisame -c user.email=avisame@users.noreply.github.com \
      commit-tree "$arbol" -m "Lo que Avisame recuerda")"
    git push --quiet --force origin "$commit:refs/heads/memoria"
  fi
fi
exit "$salida"
