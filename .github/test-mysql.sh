#!/usr/bin/env bash
set -euo pipefail

response=$(curl --silent --show-error --fail --retry 8 --retry-connrefused \
  --json '{"turbine_id":"VM-17","measured_at":"2026-11-25T10:15:00Z","temperature_c":85}' \
  http://localhost:8000/measurements)
measurement_id=$(jq -er 'select(.alarm_required == true) | .measurement_id' <<< "$response")
[[ $measurement_id =~ ^[0-9a-f-]{36}$ ]]

query="SELECT m.temperature_c, a.status, GROUP_CONCAT(e.event_type ORDER BY e.event_type)
       FROM measurements m
       JOIN alarms a ON a.measurement_id=m.id
       JOIN domain_events e ON e.measurement_id=m.id
       WHERE m.id='$measurement_id' AND m.turbine_id='VM-17'
       GROUP BY m.id, m.temperature_c, a.status"
actual=$(docker compose exec -T db sh -c \
  'MYSQL_PWD="$MYSQL_PASSWORD" exec mysql -u "$MYSQL_USER" -D "$MYSQL_DATABASE" -BN -e "$1"' sh "$query")
[[ "$actual" == $'85\topen\tAnomaly Detected,Sensor Value Received' ]]
