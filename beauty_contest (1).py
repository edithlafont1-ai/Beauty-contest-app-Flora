#!/usr/bin/env python3
"""
beauty_contest.py
Keynesian Beauty Contest — Blockchain & Fintech course
All-in-one script: Commit · Reveal · Consensus

Usage:
    python beauty_contest.py commit
    python beauty_contest.py reveal
    python beauty_contest.py results

Commit deadline : 21 March 2026  23:59:59 Europe/Paris  (22:59:59 UTC)
Reveal opens    : 22 March 2026  00:00:00 Europe/Paris  (23:00:00 UTC)
"""

import sys
import hashlib
import csv
import io
import requests
from datetime import datetime, timezone

# ── Configuration ─────────────────────────────────────────────────────────────

API_DEFAULT = (
    "https://script.google.com/macros/s/"
    "AKfycbyNZNOE1DYNbd4GbGTISJsGrnJ4PYCuip0yjSw3Lr8KkD6-kadKI9mfpKNfiAHEWb0Osw/exec"
)

COMMIT_DEADLINE_UTC = datetime(2026, 3, 21, 22, 59, 59, tzinfo=timezone.utc)
REVEAL_OPEN_UTC     = datetime(2026, 3, 21, 23,  0,  0, tzinfo=timezone.utc)


# ── Helpers ───────────────────────────────────────────────────────────────────

def sha256(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

def now_utc() -> datetime:
    return datetime.now(timezone.utc)

def get_api() -> str:
    print(f"\nDefault API URL:\n  {API_DEFAULT}")
    api = input("Paste API URL (or press Enter to use default): ").strip()
    return api or API_DEFAULT

def fetch_csv(url: str) -> list[dict]:
    r = requests.get(url, timeout=20)
    r.raise_for_status()
    reader = csv.DictReader(io.StringIO(r.text))
    return [row for row in reader]

def write_csv(filename: str, rows: list[dict], fieldnames: list[str]) -> None:
    with open(filename, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    print(f"  Written: {filename}  ({len(rows)} rows)")

def banner(title: str) -> None:
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


# ── COMMIT ────────────────────────────────────────────────────────────────────

def cmd_commit():
    banner("KEYNESIAN BEAUTY CONTEST — COMMIT PHASE")

    api     = get_api()
    current = now_utc()

    if current > COMMIT_DEADLINE_UTC:
        print("\n⛔  Commit window is CLOSED.")
        print("  Deadline (Paris): 21 Mar 2026  23:59:59")
        print("  Deadline (UTC):   21 Mar 2026  22:59:59")
        return

    remaining = COMMIT_DEADLINE_UTC - current
    h, rem = divmod(int(remaining.total_seconds()), 3600)
    m = rem // 60
    print(f"\n✅  Commit window is OPEN — {h}h {m}m remaining.\n")

    uni_id = input("Your University ID: ").strip()
    if not uni_id:
        print("University ID cannot be empty.")
        return

    try:
        number = int(input("Choose your number (0–100): ").strip())
    except ValueError:
        print("Number must be an integer.")
        return
    if not (0 <= number <= 100):
        print("Number must be between 0 and 100.")
        return

    nonce = input("Choose a secret nonce (keep it safe!): ").strip()
    if not nonce:
        print("Nonce cannot be empty.")
        return

    preimage    = f"{uni_id}|{number}|{nonce}"
    commit_hash = sha256(preimage)

    print("\n" + "=" * 60)
    print("  SAVE THE FOLLOWING — YOU WILL NEED IT TO REVEAL")
    print("=" * 60)
    print(f"  Preimage : {preimage}")
    print(f"  Hash     : {commit_hash}")
    print("=" * 60)

    print("\nSubmitting commit to ledger…")
    try:
        r = requests.post(api, json={"kind": "commit", "uni_id": uni_id, "commit": commit_hash}, timeout=15)
        print(f"Server [{r.status_code}]: {r.text}")
    except requests.exceptions.RequestException as e:
        print(f"Network error: {e}")
        print("Hash computed locally — note it down and retry when online.")


# ── REVEAL ────────────────────────────────────────────────────────────────────

def cmd_reveal():
    banner("KEYNESIAN BEAUTY CONTEST — REVEAL PHASE")

    api     = get_api()
    current = now_utc()

    if current < REVEAL_OPEN_UTC:
        wait = REVEAL_OPEN_UTC - current
        h, rem = divmod(int(wait.total_seconds()), 3600)
        m = rem // 60
        print("\n⛔  Reveal window is NOT open yet.")
        print("  Opens (Paris): 22 Mar 2026  00:00:00")
        print("  Opens (UTC):   21 Mar 2026  23:00:00")
        print(f"  Time remaining: {h}h {m}m")
        return

    print("\n✅  Reveal window is OPEN.")
    print("\nRe-enter EXACTLY the same values you used during commit.\n")

    uni_id = input("Your University ID: ").strip()
    if not uni_id:
        print("University ID cannot be empty.")
        return

    try:
        number = int(input("Your number (0–100): ").strip())
    except ValueError:
        print("Number must be an integer.")
        return
    if not (0 <= number <= 100):
        print("Number must be between 0 and 100.")
        return

    nonce = input("Your secret nonce: ").strip()
    if not nonce:
        print("Nonce cannot be empty.")
        return

    print("\nSubmitting reveal to ledger…")
    try:
        r = requests.post(api, json={"kind": "reveal", "uni_id": uni_id, "number": number, "nonce": nonce}, timeout=15)
        print(f"Server [{r.status_code}]: {r.text}")
    except requests.exceptions.RequestException as e:
        print(f"Network error: {e}")


# ── CONSENSUS / RESULTS ───────────────────────────────────────────────────────

def cmd_results():
    banner("KEYNESIAN BEAUTY CONTEST — CONSENSUS & RESULTS")

    api = get_api()

    print("\nFetching commits…")
    commits = fetch_csv(api + "?table=commits")
    print(f"  {len(commits)} commit rows fetched.")

    print("Fetching reveals…")
    reveals = fetch_csv(api + "?table=reveals")
    print(f"  {len(reveals)} reveal rows fetched.")

    # Step 1: latest reveal per student
    latest_reveal: dict[str, dict] = {}
    for row in reveals:
        uid = row["uni_id"]
        if uid not in latest_reveal or row["timestamp_utc"] > latest_reveal[uid]["timestamp_utc"]:
            latest_reveal[uid] = row

    merged_commits = []
    merged_reveals = []
    leaderboard    = []

    for uid, rev in latest_reveal.items():
        rev_ts = rev["timestamp_utc"]

        # Step 2: latest commit before this reveal
        prior = [c for c in commits if c["uni_id"] == uid and c["timestamp_utc"] <= rev_ts]
        if not prior:
            leaderboard.append({"uni_id": uid, "number": rev.get("number", ""),
                                 "status": "REJECTED", "reason": "No commit before reveal", "distance": ""})
            continue

        best_commit = max(prior, key=lambda c: c["timestamp_utc"])

        # Step 3: validate number
        try:
            number = int(rev["number"])
        except (ValueError, KeyError):
            leaderboard.append({"uni_id": uid, "number": "", "status": "REJECTED",
                                 "reason": "Invalid number", "distance": ""})
            continue

        if not (0 <= number <= 100):
            leaderboard.append({"uni_id": uid, "number": number, "status": "REJECTED",
                                 "reason": f"Number {number} out of range", "distance": ""})
            continue

        # Step 4: verify hash
        nonce    = rev.get("nonce", "")
        computed = sha256(f"{uid}|{number}|{nonce}")
        stored   = best_commit.get("commit", "")

        if computed != stored:
            leaderboard.append({"uni_id": uid, "number": number, "status": "REJECTED",
                                 "reason": f"Hash mismatch ({computed[:10]}… ≠ {stored[:10]}…)", "distance": ""})
            continue

        # Accepted
        merged_commits.append({"uni_id": uid,
                                "commit_timestamp_utc": best_commit["timestamp_utc"],
                                "commit_hash": stored})
        merged_reveals.append({"uni_id": uid,
                                "reveal_timestamp_utc": rev["timestamp_utc"],
                                "number": number, "nonce": nonce})
        leaderboard.append({"uni_id": uid, "number": number, "status": "ACCEPTED",
                             "reason": "Hash verified", "distance": None})

    # Step 5: compute average, target, winners
    accepted = [r for r in leaderboard if r["status"] == "ACCEPTED"]

    if not accepted:
        print("\n⚠  No valid reveals yet — cannot compute results.")
        return

    numbers = [int(r["number"]) for r in accepted]
    average = sum(numbers) / len(numbers)
    target  = (2 / 3) * average

    min_dist = None
    for row in accepted:
        row["distance"] = abs(int(row["number"]) - target)
        if min_dist is None or row["distance"] < min_dist:
            min_dist = row["distance"]

    winners = []
    for row in accepted:
        if abs(row["distance"] - min_dist) < 1e-9:
            row["status"] = "WINNER"
            winners.append(row)

    # Sort: winners first, then accepted by distance, then rejected
    leaderboard.sort(key=lambda r: (
        0 if r["status"] == "WINNER" else (1 if r["status"] == "ACCEPTED" else 2),
        r["distance"] if isinstance(r["distance"], float) else float("inf")
    ))

    for row in leaderboard:
        if isinstance(row["distance"], float):
            row["distance"] = f"{row['distance']:.4f}"
        elif row["distance"] is None:
            row["distance"] = ""

    # Step 6: write output files
    print("\nWriting output files…")
    write_csv("merged_commits.csv",  merged_commits,
              ["uni_id", "commit_timestamp_utc", "commit_hash"])
    write_csv("merged_reveals.csv",  merged_reveals,
              ["uni_id", "reveal_timestamp_utc", "number", "nonce"])
    write_csv("class_leaderboard.csv", leaderboard,
              ["uni_id", "number", "distance", "status", "reason"])

    summary = (
        "\n" + "=" * 60 + "\n"
        "  RESULTS\n"
        "=" * 60 + "\n"
        f"  Participants   : {len(accepted)}\n"
        f"  Average guess  : {average:.4f}\n"
        f"  Target (⅔×avg) : {target:.4f}\n"
        f"  Winner(s)      : {', '.join(w['uni_id'] for w in winners)}\n"
        f"  Winning number : {winners[0]['number']}  "
        f"(distance {float(winners[0]['distance']):.4f})\n"
        "=" * 60
    )

    with open("class_results.txt", "w", encoding="utf-8") as f:
        f.write(summary + "\n")
    print("  Written: class_results.txt")
    print(summary)


# ── Entry point ───────────────────────────────────────────────────────────────

COMMANDS = {
    "commit":  cmd_commit,
    "reveal":  cmd_reveal,
    "results": cmd_results,
}

def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        print("Commands:")
        for name in COMMANDS:
            print(f"  python beauty_contest.py {name}")
        sys.exit(1)

    COMMANDS[sys.argv[1]]()

if __name__ == "__main__":
    main()
