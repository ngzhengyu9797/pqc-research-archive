#!/bin/bash
# Staging demo. The attack improvement is SIMULATED (edited attack model) and the human
# reviewer's keyboard input is piped in so the demo runs unattended.
cd "$(dirname "$0")"; D=demo_out; rm -rf $D; mkdir $D; cp attack_model.baseline.json attack_model.json
setm() { python3 - "$@" <<'P'
import json,sys
m=json.load(open("attack_model.json"))
for a in sys.argv[1:]:
    k,v=a.split("="); m[k]=float(v)
json.dump(m,open("attack_model.json","w"),indent=2)
P
}
C="python3 client.py"; S=$D/client_state.json
./manifest_tool keygen $D/root.pk $D/root.sk
./manifest_tool keygen $D/other.pk $D/other.sk
echo "== 1. client with no accepted suite"; $C run $S
echo "== 2. estimator pass under the baseline attack model"; python3 review.py $D/pub $D/staging; echo "(exit $?)"
echo "== 3. client is handed the unapproved proposal directly"
$C update $D/staging/proposal.json $D/staging/proposal.json.sig $D/root.pk $S
echo "== 4. human approves version 1"; echo "approve 1" | python3 approve.py $D/staging $D/pub $D/root.sk reviewer-demo; echo
$C update $D/pub/manifest.json $D/pub/manifest.json.sig $D/root.pk $S
$C run $S
cp $D/pub/manifest.json $D/v1.json; cp $D/pub/manifest.json.sig $D/v1.sig
echo "== 5. simulated better sieving (exponents 0.292->0.250, 0.265->0.225): estimator flags a review"
setm sieve_exponent_classical=0.25 sieve_exponent_quantum=0.225
python3 review.py $D/pub $D/staging; echo "(exit $?)"
echo "-- before approval the client still uses:"; $C run $S | head -1
echo "== 6. human declines"; echo "no" | python3 approve.py $D/staging $D/pub $D/root.sk reviewer-demo; echo
ls $D/pub; echo "-- client still uses:"; $C run $S | head -1
echo "== 7. estimator flags again, human approves version 2"
python3 review.py $D/pub $D/staging | tail -1
echo "approve 2" | python3 approve.py $D/staging $D/pub $D/root.sk reviewer-demo; echo
$C update $D/pub/manifest.json $D/pub/manifest.json.sig $D/root.pk $S
$C run $S
echo "== 8. older suite (version 1) replayed"; $C update $D/v1.json $D/v1.sig $D/root.pk $S
echo "== 9. unauthorized: version 3 signed by a different key"
sed 's/"version": 2/"version": 3/; s/ML-KEM-1024/ML-KEM-512/' $D/pub/manifest.json > $D/rogue.json
./manifest_tool sign $D/rogue.json $D/other.sk $D/rogue.sig
$C update $D/rogue.json $D/rogue.sig $D/root.pk $S
echo "== 10. unauthorized: approved version 2 edited, original signature reused"
$C update $D/rogue.json $D/pub/manifest.json.sig $D/root.pk $S
echo "-- client still uses:"; $C run $S | head -1
cp attack_model.baseline.json attack_model.json
