#!/usr/bin/env python3
"""
Rate limit test for the Laxmi Sunrise phishing API.

Dual-use load generator. The target is required and has no default: only run it
against a system you own or have written authorisation to test. The historical
run used this against criminal infrastructure; that is not a template.
"""

import asyncio
import sys
import time
from typing import Dict, List, Optional

import httpx

from nepali_test_data import NepaliUserData


def build_payload(step: str, user_data: Dict[str, str]) -> Dict[str, str]:
    """Build request payload for a specific step from a single user record."""
    if step == "create":
        return {
            "mobileNumber": user_data["mobileNumber"],
            "password": user_data["password"],
        }
    if step == "update":
        return {
            "password": user_data["password"],
            "accountHolderName": user_data["accountHolderName"],
            "dateOfBirth": user_data["dateOfBirth"],
            "accountBalance": user_data["accountBalance"],
        }
    if step == "otp":
        return {
            "password": user_data["password"],
            "otp": user_data["otp"],
        }
    raise ValueError(f"Invalid step: {step}")


async def test_rate_limit(
    target_url: str,
    num_requests: int = 50,
    concurrency: Optional[int] = None,
    delay_between_batches: float = 0.0,
    mobile_number: Optional[str] = None,
    account_holder_name: Optional[str] = None,
    password: Optional[str] = None,
    otp: Optional[str] = None,
    date_of_birth: Optional[str] = None,
    account_balance: Optional[str] = None,
    step: str = "all",  # create, update, otp, all
    dataset: Optional[List[Dict[str, str]]] = None,
):
    """
    Test rate limiting on the API endpoint.

    Args:
        target_url: The API endpoint URL
        num_requests: Total number of requests to send per step (each with distinct test data)
        concurrency: Max concurrent requests in flight (defaults to num_requests for full parallel run)
        delay_between_batches: Optional delay between batches in seconds (applies when concurrency < num_requests)
        mobile_number: Specific mobile number override (optional)
        account_holder_name: Specific name override (optional)
        password: Specific password override (optional)
        otp: Specific OTP override (optional, for step 3)
        date_of_birth: Specific date of birth YYYY-MM-DD override (optional, for step 2)
        account_balance: Specific account balance amount override (optional, for step 2)
        step: Which step to test - "create", "update", "otp", or "all"
        dataset: Optional pre-generated list of user records shared across steps
    """
    if num_requests <= 0:
        raise ValueError("num_requests must be greater than 0")

    effective_concurrency = num_requests if (concurrency is None or concurrency <= 0) else min(concurrency, num_requests)

    # Generate one shared dataset of `num_requests` different Nepali users for this run
    if dataset is None:
        dataset = NepaliUserData.generate_dataset(
            count=num_requests,
            mobile_number=mobile_number,
            account_holder_name=account_holder_name,
            password=password,
            otp=otp,
            date_of_birth=date_of_birth,
            account_balance=account_balance,
        )

    if step == "all":
        all_results = {}
        for current_step in ("create", "update", "otp"):
            all_results[current_step] = await test_rate_limit(
                target_url=target_url,
                num_requests=num_requests,
                concurrency=effective_concurrency,
                delay_between_batches=delay_between_batches,
                step=current_step,
                dataset=dataset,
            )

        print(f"\n{'='*60}")
        print("OVERALL ALL-STEPS SUMMARY")
        print(f"{'='*60}")
        for current_step, step_result in all_results.items():
            rate_info = (
                f"first 429 at #{step_result['first_rate_limit_at']}"
                if step_result["first_rate_limit_at"] is not None
                else "no 429 detected"
            )
            print(
                f"  {current_step.upper():<6} | 2xx: {step_result['success']:<3} | "
                f"429: {step_result['rate_limited']:<3} | err: {step_result['errors']:<3} | {rate_info}"
            )
        return all_results

    print(f"\n{'='*60}")
    print(f"Rate Limit Test - Step {step.upper()}")
    print(f"{'='*60}")
    print(f"Target: {target_url}")
    print(f"Total requests: {num_requests} (distinct Nepali records)")
    print(f"Concurrency: {effective_concurrency}")
    print(f"Delay between batches: {delay_between_batches}s")
    print(f"{'='*60}\n")

    sample = dataset[0]
    print(f"Test dataset: {len(dataset)} records shared across steps (sample #1):")
    print(f"  Mobile: {sample['mobileNumber']}")
    print(f"  Name: {sample['accountHolderName']}")
    print(f"  Password: {sample['password']}")
    if step == "update":
        print(f"  DOB: {sample['dateOfBirth']}")
        print(f"  Amount: {sample['accountBalance']}")
    if step == "otp":
        print(f"  OTP: {sample['otp']}")
    print()

    results = {
        "success": 0,
        "rate_limited": 0,
        "errors": 0,
        "status_codes": {},
        "response_times": [],
        "first_rate_limit_at": None,
    }

    semaphore = asyncio.Semaphore(effective_concurrency)
    limits = httpx.Limits(
        max_connections=effective_concurrency,
        max_keepalive_connections=effective_concurrency,
    )

    async def make_request(client: httpx.AsyncClient, request_num: int, user_data: Dict[str, str]) -> dict:
        payload = build_payload(step, user_data)
        async with semaphore:
            start = time.time()
            try:
                response = await client.post(
                    target_url,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                )
                elapsed = (time.time() - start) * 1000
                return {
                    "request_num": request_num,
                    "mobile": user_data["mobileNumber"],
                    "status": response.status_code,
                    "time_ms": elapsed,
                    "body": response.text[:200] if response.text else "",
                }
            except Exception as e:
                elapsed = (time.time() - start) * 1000
                return {
                    "request_num": request_num,
                    "mobile": user_data["mobileNumber"],
                    "status": 0,
                    "time_ms": elapsed,
                    "error": str(e),
                }

    def record_batch_results(batch_results: List[dict]) -> None:
        for r in batch_results:
            status = r["status"]
            results["status_codes"][status] = results["status_codes"].get(status, 0) + 1
            results["response_times"].append(r["time_ms"])

            if status in (200, 201):
                results["success"] += 1
                print(f"  ✓ Request {r['request_num']} ({r['mobile']}): {status} ({r['time_ms']:.0f}ms)")
            elif status == 429:
                results["rate_limited"] += 1
                if results["first_rate_limit_at"] is None:
                    results["first_rate_limit_at"] = r["request_num"]
                print(f"  ⚠ Request {r['request_num']} ({r['mobile']}): RATE LIMITED (429)")
            elif status == 400:
                results["errors"] += 1
                print(f"  ✗ Request {r['request_num']} ({r['mobile']}): 400 Bad Request - {r['body'][:100]}")
            elif status == 0:
                results["errors"] += 1
                print(f"  ✗ Request {r['request_num']} ({r['mobile']}): ERROR - {r.get('error', 'Unknown')}")
            else:
                results["errors"] += 1
                print(f"  ✗ Request {r['request_num']} ({r['mobile']}): {status} - {r['body'][:100]}")

    async with httpx.AsyncClient(timeout=30.0, limits=limits) as client:
        if effective_concurrency < num_requests:
            total_batches = (num_requests + effective_concurrency - 1) // effective_concurrency
            print(
                f"Running {num_requests} requests in {total_batches} batches "
                f"({effective_concurrency} requests in parallel per batch)..."
            )
            for batch_start in range(0, num_requests, effective_concurrency):
                batch_end = min(batch_start + effective_concurrency, num_requests)
                batch_num = batch_start // effective_concurrency + 1
                batch_size = batch_end - batch_start
                print(
                    f"Batch {batch_num}/{total_batches}: running {batch_size} "
                    f"requests in parallel (requests {batch_start + 1}-{batch_end})"
                )
                tasks = [make_request(client, i + 1, dataset[i]) for i in range(batch_start, batch_end)]
                batch_results = await asyncio.gather(*tasks)
                record_batch_results(batch_results)
                if delay_between_batches > 0 and batch_end < num_requests:
                    await asyncio.sleep(delay_between_batches)
        else:
            print(f"Running {num_requests} requests in parallel (concurrency={effective_concurrency})...")
            tasks = [make_request(client, i + 1, dataset[i]) for i in range(num_requests)]
            all_batch_results = await asyncio.gather(*tasks)
            record_batch_results(all_batch_results)

    print(f"\n{'='*60}")
    print("RATE LIMIT TEST SUMMARY")
    print(f"{'='*60}")
    print(f"Total requests: {num_requests}")
    print(f"Successful (2xx): {results['success']}")
    print(f"Rate limited (429): {results['rate_limited']}")
    print(f"Errors: {results['errors']}")
    print(f"\nStatus code distribution:")
    for code, count in sorted(results["status_codes"].items()):
        print(f"  {code}: {count}")

    if results["response_times"]:
        avg_time = sum(results["response_times"]) / len(results["response_times"])
        min_time = min(results["response_times"])
        max_time = max(results["response_times"])
        print(f"\nResponse times:")
        print(f"  Average: {avg_time:.0f}ms")
        print(f"  Min: {min_time:.0f}ms")
        print(f"  Max: {max_time:.0f}ms")

    if results["first_rate_limit_at"] is not None:
        print(f"\n⚠ First rate limit at request #{results['first_rate_limit_at']}")
        print(f"   Rate limit threshold: ~{results['first_rate_limit_at']} requests")
    else:
        print(f"\n✓ No rate limiting detected up to {num_requests} requests")

    return results


async def main():
    import argparse

    parser = argparse.ArgumentParser(description="Rate limit test for Laxmi Sunrise API")
    parser.add_argument("--url", required=True, help="Target URL (no default; authorised targets only)")
    parser.add_argument("--requests", "-n", type=int, default=50, help="Number of requests (each gets unique random data)")
    parser.add_argument(
        "--concurrency",
        "-c",
        type=int,
        default=None,
        help="Max concurrent requests in parallel (default: matches --requests)",
    )
    parser.add_argument("--delay", "-d", type=float, default=0.0, help="Delay between batches in seconds (default: 0.0)")
    parser.add_argument("--mobile", help="Specific mobile number (10 digits)")
    parser.add_argument("--name", help="Specific account holder name")
    parser.add_argument("--password", help="Specific password")
    parser.add_argument("--otp", help="Specific OTP (for step 3)")
    parser.add_argument("--dob", help="Specific date of birth YYYY-MM-DD (for step 2)")
    parser.add_argument("--amount", help="Specific account balance amount (for step 2)")
    parser.add_argument("--step", choices=["create", "update", "otp", "all"], default="all", help="Which step to test (default: all)")

    args = parser.parse_args()

    if args.requests <= 0:
        print("Error: --requests must be greater than 0")
        sys.exit(1)

    if args.concurrency is not None and args.concurrency <= 0:
        print("Error: --concurrency must be greater than 0")
        sys.exit(1)

    if args.mobile and (not args.mobile.isdigit() or len(args.mobile) != 10):
        print("Error: Mobile number must be 10 digits")
        sys.exit(1)

    if args.otp and (not args.otp.isdigit() or len(args.otp) != 6):
        print("Error: OTP must be 6 digits")
        sys.exit(1)

    await test_rate_limit(
        target_url=args.url,
        num_requests=args.requests,
        concurrency=args.concurrency,
        delay_between_batches=args.delay,
        mobile_number=args.mobile,
        account_holder_name=args.name,
        password=args.password,
        otp=args.otp,
        date_of_birth=args.dob,
        account_balance=args.amount,
        step=args.step,
    )


if __name__ == "__main__":
    asyncio.run(main())
