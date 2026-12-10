"""
CLI - Main Entry Point for Vash
=====================================
Phase 3 - all subcommands active:

    vash hash identify <hash>
    vash hash crack <hash> -w wordlist.txt [-s salt]
    vash encode <text> --type base64
    vash decode <text> --type base64

Phase 4:
    vash history identify  [-n N]  -- show last N identify results from DB
    vash history crack     [-n N]  -- show last N crack results from DB

Every identify / crack result is automatically saved to results/vash.db.
encode/decode results are not persisted to the DB (Phase 4 covers
identify/crack only - see vash-project-plan.md if that scope ever changes).
"""

from __future__ import annotations

import argparse
import json
import sys

from vash.identifier import identify
from vash.cracker import crack
from vash.encoder import encode, decode
from vash.storage import (
    save_identify_result,
    save_crack_result,
    load_identify_results,
    load_crack_results,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vash",
        description="Vash - Password/Hash Toolkit (simplified, inspired by DEPI Team)",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # ---- hash <subcommand> ----
    hash_parser = subparsers.add_parser("hash", help="Hash-related commands (identify/crack)")
    hash_subparsers = hash_parser.add_subparsers(dest="hash_command", required=True)

    identify_parser = hash_subparsers.add_parser(
        "identify", help="Identify the hash type (Phase 1)"
    )
    identify_parser.add_argument("value", help="Hash value to identify")

    crack_parser = hash_subparsers.add_parser(
        "crack", help="Crack the hash with a dictionary attack (Phase 2)"
    )
    crack_parser.add_argument("value", help="Hash value to crack")
    crack_parser.add_argument(
        "-w", "--wordlist", required=True, help="Path to the wordlist file"
    )
    crack_parser.add_argument(
        "-t", "--type", required=True,
        choices=["MD5", "SHA-1", "SHA-256", "NTLM", "bcrypt"],
        help="Hash type (use 'hash identify' first if unsure)",
    )
    crack_parser.add_argument(
        "-s", "--salt", default=None,
        help="Salt to combine with each candidate word (tried both as word+salt "
             "and salt+word). Default: no salt. Not valid with --type bcrypt, "
             "whose salt is already embedded in the hash string.",
    )

    # ---- history <subcommand> (Phase 4) ----
    history_parser = subparsers.add_parser(
        "history", help="Show saved results from the database (Phase 4)"
    )
    history_subparsers = history_parser.add_subparsers(dest="history_command", required=True)

    hist_identify = history_subparsers.add_parser(
        "identify", help="Show last identify results"
    )
    hist_identify.add_argument(
        "-n", "--limit", type=int, default=20,
        help="Number of results to show (default: 20)"
    )

    hist_crack = history_subparsers.add_parser(
        "crack", help="Show last crack results"
    )
    hist_crack.add_argument(
        "-n", "--limit", type=int, default=20,
        help="Number of results to show (default: 20)"
    )

    # ---- encode / decode (Phase 5) ----
    encode_parser = subparsers.add_parser(
        "encode", help="Encode text (Phase 5)"
    )
    encode_parser.add_argument("text", help="Text to encode")
    encode_parser.add_argument("--type", required=True, choices=["base64"])

    decode_parser = subparsers.add_parser(
        "decode", help="Decode text (Phase 5)"
    )
    decode_parser.add_argument("text", help="Text to decode")
    decode_parser.add_argument("--type", required=True, choices=["base64"])

    return parser


def _handle_history_identify(limit: int) -> int:
    """Print the last `limit` identify results stored in the DB."""
    rows = load_identify_results(limit=limit)
    if not rows:
        print("[*] No identify results in database yet.")
        return 0
    print(f"[*] Last {len(rows)} identify result(s) — newest first:\n")
    sep = "-" * 70
    for row in rows:
        print(sep)
        print(f"  ID         : {row['id']}")
        print(f"  Hash       : {row['hash_value']}")
        print(f"  Best guess : {row['best_guess'] or 'Unknown'}  "
              f"(confidence: {row['confidence'] or 'N/A'}%)")
        # Pretty-print all guesses stored as JSON
        try:
            guesses = json.loads(row["all_guesses"] or "[]")
            if len(guesses) > 1:
                print("  All guesses:")
                for g in guesses:
                    print(f"      • {g['name']:<10} {g['confidence']:>3}%  {g.get('note','')}")
        except (json.JSONDecodeError, TypeError):
            pass
        print(f"  Saved at   : {row['created_at']}")
    print(sep)
    return 0


def _handle_history_crack(limit: int) -> int:
    """Print the last `limit` crack results stored in the DB."""
    rows = load_crack_results(limit=limit)
    if not rows:
        print("[*] No crack results in database yet.")
        return 0
    print(f"[*] Last {len(rows)} crack result(s) — newest first:\n")
    sep = "-" * 70
    for row in rows:
        status = "[+] FOUND" if row["success"] else "[-] NOT FOUND"
        print(sep)
        print(f"  ID         : {row['id']}")
        print(f"  Hash       : {row['hash_value']}")
        print(f"  Type       : {row['hash_type']}")
        print(f"  Wordlist   : {row['wordlist']}")
        if row["salt"]:
            print(f"  Salt       : {row['salt']}")
        print(f"  Result     : {status}")
        if row["password"]:
            print(f"  Password   : {row['password']}")
        print(f"  Saved at   : {row['created_at']}")
    print(sep)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    # ------------------------------------------------------------------ hash
    if args.command == "hash":
        if args.hash_command == "identify":
            result = identify(args.value)
            print(result)

            # ---- persist to DB ----
            best = result.best
            all_guesses = [
                {"name": g.name, "confidence": g.confidence, "note": g.note}
                for g in result.guesses
            ]
            row_id = save_identify_result(
                hash_value=result.raw_input,
                best_guess=best.name if best else None,
                confidence=best.confidence if best else None,
                all_guesses=all_guesses,
            )
            print(f"[db] Result saved (id={row_id}) -> results/vash.db")
            return 0

        if args.hash_command == "crack":
            try:
                found = crack(args.value, args.type, args.wordlist, salt=args.salt)
            except (ValueError, RuntimeError) as e:
                print(f"[!] {e}", file=sys.stderr)
                return 2

            if found is not None:
                print(f"[+] Password found: {found}")
            else:
                print("[-] Password not found in wordlist.")

            # ---- persist to DB ----
            row_id = save_crack_result(
                hash_value=args.value,
                hash_type=args.type,
                wordlist=args.wordlist,
                password=found,
                salt=args.salt,
            )
            print(f"[db] Result saved (id={row_id}) -> results/vash.db")
            return 0 if found is not None else 1

    # --------------------------------------------------------------- history
    if args.command == "history":
        if args.history_command == "identify":
            return _handle_history_identify(args.limit)
        if args.history_command == "crack":
            return _handle_history_crack(args.limit)

    # --------------------------------------------------------- encode/decode
    if args.command == "encode":
        try:
            print(encode(args.text, args.type))
            return 0
        except (TypeError, ValueError) as e:
            print(f"[!] {e}", file=sys.stderr)
            return 2

    if args.command == "decode":
        try:
            print(decode(args.text, args.type))
            return 0
        except (TypeError, ValueError) as e:
            print(f"[!] {e}", file=sys.stderr)
            return 2

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
