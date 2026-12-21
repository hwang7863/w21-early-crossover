Parked changes awaiting owner approval (not active).
- worker-compaction.patch: Worker compacts snapshots older than 90 days into the lossless column layout
  (research/codec.py w21-cols-v1). Readers already accept it. Apply with `git am`, then deploy the Worker from the owner's machine.
