> Historical evidence: the owner has discontinued voice cloning and rejected the cloned samples. Do not run clone generation or activate these profiles. Private backups are retained inactive. The current direction is [male devotional audio](MALE_DEVOTIONAL_AUDIO.md).

# Checkpoint 3 — private inference infrastructure

**COMPLETE for private cloud infrastructure qualification; production release remains HELD.**
December 3, 2026. No additional paid service was used. No video was published.
The owner authorized eventual TikTok resumption; no further permission question
is required once the agreed content, voice, graphics and publishing checks pass.

## Verified results

| Component | Observed result |
| --- | --- |
| Actual weights | Main 4,043,216,528 bytes and codec 682,293,092 bytes downloaded; both SHA-256 values match pinned LFS identities |
| Full recorded snapshot | All 9 recorded Volt artifact entries passed actual size/hash verification, including metadata |
| Runtime | PyTorch 2.8.0+cpu, Qwen runtime at reviewed commit, CPU bfloat16, 4 threads; pip check passed |
| Model load | 2.29 seconds in the initial trial |
| Initial Nepali trial | 18.64 s generation for 0.72 s audio |
| Initial Sanskrit trial | 5.37 s generation for 0.80 s audio |
| Memory | Sampled peak process RSS 5,288,157,184 bytes, approximately 4.93 GiB |
| Network during initial trial | HF offline flags plus a Python connection guard; zero attempted Python connections observed. This is not OS-level network isolation |
| Local API | Authenticated health and both language inference calls passed in one host execution session; unauthenticated request returned 401 |
| Storage | Owner references/profile registry outside Git; root/directories mode 0700, recordings, registry, tokens and keys mode 0600 |
| Reference substitution | Registered private excerpt hashes checked before loading; changed or missing references rejected |
| Encrypted backup | SecretBox XSalsa20-Poly1305; five private files restored byte-for-byte in a separate private directory |
| Durable recovery | Encrypted archive and raw recovery key saved as separate private owner file objects, not in Git. They are in the same private account, not independent key custody |
| Environment | Exact observed version lock recorded; 198 installed notice files retained privately across 94 distributions |

Sanitized measurements are in [the trial record](../data/private_voice_infrastructure_trial.json).
No original recording, voice fingerprint, embedding, recovery key, private file
identifier or generated preview is included in that public record.

These trials used ten-second owner-recording excerpts, reference-only conditioning
and short greetings. They do not establish correct pronunciation, chanting,
voice identity, full-script coverage or a sustainable daily production rate.
The HTTP benchmark has a 64-token generation cap and all results are HELD.
It has no publishing endpoint and always returns release approval false.
Master profiles are not created by this trial.

## Cloud-only deployment decision and remaining gates

The owner works from a phone. The deployment target is cloud-only, with no Mac,
phone compute or additional paid service required by this implementation. A
restartable job can restore durable private state instead of keeping a personal
computer running. This architecture still needs a verified unattended executor.

The cloud worker in `src/cloud_voice_worker.py` authenticates the encrypted
backup on every invocation, refuses modified cached references, verifies pinned
model bytes before inference and writes private restart state atomically. It
never approves production or publishes. In an actual cold-worker test it restored
five private files and generated both held greetings. A separate process then
validated those five cached files and linked its receipt to the previous run.
An additional restoration fetched the saved archive and key afresh through the
owner's private files and recovered all five files (7,661,421 bytes).
These are real recovery tests in the current managed Linux cloud environment,
not evidence of an independent scheduled host or survival of workspace deletion.

The subsequent unattended run executed shell commands in managed Linux, fetched
the saved archive and separate key, restored all five files, checked a second
restoration byte-for-byte, verified private permissions and rejected a tampered
archive. Its sanitized receipt was saved privately. This is observed execution,
not an inference from the presence of a schedule.

A further cold-rebuild rehearsal used an empty external directory, newly created
Python environment, the pinned dependency lock, a new public model download/cache
and the saved private backup. No previous runtime or model was copied. Dependency
validation passed, all nine recorded artifacts verified, five private files
restored and both language inference calls completed. Worker time including model
download was 164.48 seconds, excluding dependency installation. This demonstrates
reconstruction without the prior runtime; the old workspace itself was not deleted.

Checkpoint 3 closes the original infrastructure qualification: a usable managed
cloud execution route, verified weights, protected/restorable references and a
measured CPU baseline without additional paid services. It does not certify an
always-on service, unlimited account allowance, a production voice or sustainable
twice-daily publishing. Continuing account capacity and full-duration production
belong to the production rollout/reliability gates and remain mandatory.

- [x] Verify actual model weights, private storage, authenticated local API and encrypted backup.
- [x] Demonstrate worker process restart and fresh durable-file restoration.
- [x] Benchmark longer narration using the cloud CPU, without accepting voice quality.
- [x] Verify unattended cloud recovery execution with private file access and a durable receipt.
- [ ] Production reliability gate: demonstrate the full 90–240 seconds/day workload within actual account limits.
- [x] Reconstruct from a blank directory with a fresh runtime/model download and restored durable inputs.
- [ ] Production rollout: repeat on a newly provisioned environment and preserve future generated assets/state durably.

### Representative narration and budget evidence

Two held Nepali narration trials produced 26.88 and 28.72 seconds of audio in
150.80 and 160.57 seconds wall time. Sampled peak RSS reached 6,040,854,528 bytes
(about 5.63 GiB). CPU consumption was approximately 22.2 CPU-seconds per generated
audio-second. This is a throughput measurement, not a voice/pronunciation pass.

Vercel Sandbox's documented Hobby allowance of five active CPU-hours/month would
not cover that measured baseline: even 90 audio-seconds/day for 31 days projects
to about 17.2 CPU-hours before setup/retries. No hosting resource or upgrade was
created. The existing ChatGPT cloud can perform the demonstrated tests, but
unlimited free daily production capacity and unattended execution are not yet
proven. Keep the $0 target as a gate, not a guarantee.

A server started in one workspace command session was not reachable from another.
Same-session API checks passed. The batch worker avoids relying on that endpoint;
no always-on server is claimed or intentionally left running.

## Reproducible Linux CPU setup for a cloud worker

The observed lock targets CPython 3.12 on Linux x86_64. It contains exact versions
and a pinned Qwen source commit, not a complete wheel-hash lock. Resolve and audit
a separate environment for macOS or another platform rather than treating these
CPU wheel pins as portable. Docker and a GPU were not needed for the demonstrated
short CPU trial.

Run from the repository on a managed Linux cloud worker after creating an external private
root. The setup below downloads public model weights only; it does not upload
owner recordings or enable production generation.

```bash
export MANTRAS_VOICE_ROOT="$HOME/.local/share/mantras-private-voice"
umask 077
mkdir -p "$MANTRAS_VOICE_ROOT"
chmod 700 "$MANTRAS_VOICE_ROOT"
python3.12 -m venv "$MANTRAS_VOICE_ROOT/venv"
"$MANTRAS_VOICE_ROOT/venv/bin/python" -m pip install -r requirements-private-voice-linux-cpu.lock
"$MANTRAS_VOICE_ROOT/venv/bin/python" -m scripts.prepare_private_voice --root "$MANTRAS_VOICE_ROOT" download
```

For restoration, obtain the private encrypted archive and separate raw recovery
key through the owner's private files, set key permissions to 0600, then use:

```bash
"$MANTRAS_VOICE_ROOT/venv/bin/python" -m scripts.prepare_private_voice \
  --root "$MANTRAS_VOICE_ROOT" restore --archive /private/path/reference-backup.vault \
  --key /private/path/reference-recovery.key --destination "$MANTRAS_VOICE_ROOT"
"$MANTRAS_VOICE_ROOT/venv/bin/python" -m src.private_voice_host --root "$MANTRAS_VOICE_ROOT" --port 3901
```

The final command runs in the foreground; it is not an installed persistent
service. Deploy supervision on a managed Linux cloud worker and verify it before claiming
startup/recovery. The host binds only 127.0.0.1 and refuses a public bind address.
Read the token locally from auth.token as raw bytes and hex-encode it for the
Bearer header; never paste it into Git, logs, a workflow variable or a public URL.
Clients may send only language and text to POST /benchmark. Arbitrary reference
URLs, filenames, voice IDs, paid providers and public publication are not accepted.
All benchmark outputs stay within the external private root.

The 12 Hz trial completed despite warnings about absent optional SoX/FlashAttention
and a tokenizer-class naming mismatch. These are recorded, not treated as proof
of pronunciation or production compatibility. A separate SoX executable is not
installed by the Python sox package. Keep installed native-library notices; the
private environment retains them without distributing its binaries here.

## Publishing and the next checkpoint

The nonpublishing catalog preflight returned no ready item. The current legacy
catalog entry lacks required script, scene, narration and review fields. Owner
voice acceptance, genuine 3D pilots and TikTok-only Buffer delivery are also not
validated by this infrastructure trial. Consequently no resume flag was enabled
and no TikTok upload was attempted. Publication authorization is retained.

**Checkpoint 4 is now active:** prepare exact owner
reference transcripts, clean clips, create MANTRAS_SANSKRIT_MASTER and
MANTRAS_NEPALI_MASTER, and produce actual full MP3s. **Checkpoint 5** validates
those outputs automatically before they can enter production. Subsequent visual,
originality, quality and Buffer checkpoints still apply before publishing.

## Reproduce the cold-recovery rehearsal

Use the pinned lock in a fresh Linux Python 3.12 virtual environment and an empty
external private root. Fetch the encrypted archive and separate recovery key
through the owner account; never commit either or their identifiers. From the
repository, with the key mode 0600, run:

```bash
HF_HOME=/private/path/fresh-public-model-cache python -m src.cloud_voice_worker \
  --root /private/path/new-worker \
  --archive /private/path/reference-backup.vault \
  --key /private/path/reference-recovery.key
```

Do not pass `--model-seed` for a cold download. The worker restores references,
downloads the pinned public model, verifies its recorded artifacts, performs
both HELD smoke calls and writes private worker-state.json. This is a batch
worker, not a public endpoint. Keep original private sources and account access
available; losing both the backup and key prevents restoration.
