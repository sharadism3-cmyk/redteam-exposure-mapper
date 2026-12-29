import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Build red-team exposure brief from lab snapshot.")
    parser.add_argument("--snapshot", default="lab_reports/snapshot.json")
    parser.add_argument("--policy", default="lab_target/config/permissions_sample.json")
    parser.add_argument("--out", default="lab_reports/redteam_brief.md")
    args = parser.parse_args()

    snap = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
    policy_path = Path(args.policy)
    policies = json.loads(policy_path.read_text(encoding="utf-8")) if policy_path.exists() else []

    chains = []

    for hit in snap.get("config_exposure_hits", []):
        if "DEBUG=true" in hit or "KEY=" in hit or "TOKEN=" in hit:
            chains.append((
                "Initial Access / Credential Exposure",
                f"Config match in `{hit}` could leak debug traces or secrets if committed.",
                "Rotate keys, inject via secret store, block `.env` in `.gitignore` and pre-commit.",
            ))

    for path in snap.get("world_writable_files", []):
        chains.append((
            "Privilege Escalation / Persistence",
            f"World-writable file `{path}` permits unprivileged tampering.",
            f"Restrict permissions (`chmod 640 {path}`) and verify file ownership.",
        ))

    for entry in policies:
        if entry.get("effect") == "Allow" and entry.get("action") in ("*", "execute"):
            chains.append((
                "Over-Privileged Principal / Tool Abuse",
                f"`{entry.get('principal')}` has broad `{entry.get('action')}` access on `{entry.get('resource')}`.",
                "Enforce least privilege, require human/policy approval on tool execution, scope buckets.",
            ))

    lines = [
        "# Red-Team Lab Exposure & Attack-Path Brief",
        "",
        f"- **Generated (UTC):** {snap.get('generated_utc', 'unknown')}",
        f"- **Scope:** `{snap.get('target_dir', 'lab_target')}` (authorized local lab only)",
        f"- **Candidate Chains:** {len(chains)}",
        "",
    ]

    for idx, (stage, finding, fix) in enumerate(chains, 1):
        lines.extend([
            f"## {idx}. {stage}",
            f"- **Observation:** {finding}",
            f"- **Defensive Countermeasure:** {fix}",
            "",
        ])

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("\n".join(lines), encoding="utf-8")
    print(f"[+] Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())