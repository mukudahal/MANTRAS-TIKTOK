# Checkpoint 3 — private inference infrastructure

**PARTIAL: temporary trial verified; persistent production host not established.**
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

## What remains before checkpoint 3 is complete

- [ ] Owner selects an existing machine and supplies chip/GPU/RAM and access path.
- [ ] Deploy on that persistent private host; verify service reachability from its intended production worker.
- [ ] Configure startup/restart and demonstrate recovery after a process/host restart.
- [ ] Validate the host's actual device, memory, disk and resolved environment. The supplied Linux lock is not a macOS deployment result.
- [ ] Benchmark representative narration/chunk lengths and resource limits; the sub-second greetings cannot certify twice-daily production.
- [ ] Restore the saved backup on the production host and establish owner-controlled key custody. Keep the key separate from any shared archive.

A server started in one workspace command session was not reachable from a
separate command session. The same-session authenticated API tests succeeded.
Cross-session persistence/reachability is therefore **unverified**, not an
established always-on service. Temporary workspace files and processes are not a
production host or its restart mechanism. No server is intentionally left running
by the completed trial.

## Reproducible Linux CPU setup for the selected host

The observed lock targets CPython 3.12 on Linux x86_64. It contains exact versions
and a pinned Qwen source commit, not a complete wheel-hash lock. Resolve and audit
a separate environment for macOS or another platform rather than treating these
CPU wheel pins as portable. Docker and a GPU were not needed for the demonstrated
short CPU trial.

Run from the repository on the selected host after creating an external private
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
service. Deploy supervision on the selected host and verify it before claiming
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

After the persistent-host work above, **checkpoint 4** prepares exact owner
reference transcripts, cleans clips, creates MANTRAS_SANSKRIT_MASTER and
MANTRAS_NEPALI_MASTER and produces actual full MP3s. **Checkpoint 5** validates
those outputs automatically before they can enter production. Subsequent visual,
originality, quality and Buffer checkpoints still apply before publishing.
