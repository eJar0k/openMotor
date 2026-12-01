#!/usr/bin/env bash
# Smoke test of dist/openMotor-srm1d.app. The transient solver registers and
# runs a motor headless twice (the second run loads Numba's compiled code from
# its cache, so it should be faster and give the same result), a fresh library
# has the three srm_1d-ready propellants, and the main window opens. Uses a
# temporary data folder, never the user's.
#
#   pyinstaller/smoke_test_macos.sh <motor.ric>
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APP="$ROOT/dist/openMotor-srm1d.app/Contents/MacOS/openMotor-srm1d"
MOTOR="$1"
WORK="$(mktemp -d)"
export OPENMOTOR_DATA_DIR="$WORK/data"
export QT_QPA_PLATFORM=offscreen
LOG="$OPENMOTOR_DATA_DIR/Logs/openMotor.log"

for run in 1 2; do
    start=$(date +%s)
    "$APP" -h --solver srm_1d-transient -o "$WORK/run$run.csv" "$MOTOR"
    echo "transient run $run: $(( $(date +%s) - start )) s, $(wc -l < "$WORK/run$run.csv") CSV lines"
done
grep -q 'Registered solvers: quasi-steady, srm_1d-transient' "$LOG"
cmp "$WORK/run1.csv" "$WORK/run2.csv"
python3 - "$WORK/run1.csv" <<'EOF'
import csv, sys
rows = list(csv.DictReader(open(sys.argv[1])))
p = [float(r['Chamber Pressure(psi)']) for r in rows]
i = p.index(max(p))
print('peak chamber pressure %.1f psi at %s s; last row at %s s' % (p[i], rows[i]['Time(s)'], rows[-1]['Time(s)']))
EOF
for name in 'Hairless Balless' 'Risky Batman V3' 'Stormtrooper 2.1'; do
    grep -q "name: $name" "$OPENMOTOR_DATA_DIR/propellants.yaml"
done
echo 'the fresh library has the srm_1d-ready propellants'

# The licences ship inside the bundle where the tester notes say they are.
for path in LICENSE-openMotor.txt LICENSE-srm_1d.txt third_party_licenses/README.txt; do
    test -f "$ROOT/dist/openMotor-srm1d.app/Contents/Resources/$path" || { echo "missing Contents/Resources/$path"; exit 1; }
done
echo 'licences are in Contents/Resources'

# The main window opens.
before=$(wc -l < "$LOG")
"$APP" &
pid=$!
opened=0
for _ in $(seq 120); do
    sleep 1
    if tail -n +"$((before + 1))" "$LOG" | grep -q 'Window opened'; then opened=1; break; fi
    kill -0 "$pid" 2>/dev/null || break
done
kill "$pid" 2>/dev/null || true
if [ "$opened" != 1 ]; then
    echo 'the main window did not open; end of the log:'
    tail -n 30 "$LOG"
    exit 1
fi
echo 'main window opened'
