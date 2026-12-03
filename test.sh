#! /bin/bash

docker compose run --rm \
  -v "$PWD:/app" \
  -w /app \
  backend python -m unittest discover -s tests -v