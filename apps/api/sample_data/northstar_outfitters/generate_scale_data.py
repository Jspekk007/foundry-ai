#!/usr/bin/env python3
"""Generate deterministic, PII-free Northstar order rows for local scale runs."""

import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_OUTPUT = ROOT / "generated" / "synthetic_orders.csv"
PRODUCTS = (
    ("NFO-DP24", 84),
    ("NFO-MUG16", 24),
    ("NFO-LANT300", 39),
    ("NFO-POLE2", 68),
    ("NFO-RS01", 92),
)
REGIONS = ("North America", "Europe", "APAC")
CHANNELS = ("Direct web", "Wholesale")
STATUSES = ("delivered", "delivered", "delivered", "returned", "in_transit")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orders", type=int, default=10_000)
    parser.add_argument("--seed", type=int, default=20261118)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if not 1 <= args.orders <= 50_000:
        raise SystemExit("--orders must be between 1 and 50000.")

    randomizer = random.Random(args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    start_date = date(2026, 1, 1)
    last_date = date(2026, 11, 30)
    date_span = (last_date - start_date).days

    with args.output.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(
            [
                "order_id",
                "order_date",
                "region",
                "channel",
                "sku",
                "quantity",
                "unit_price_usd",
                "discount_pct",
                "merchandise_subtotal_after_discount_usd",
                "status",
                "carrier",
                "delivery_delay_days",
                "customer_segment",
                "synthetic_record",
            ]
        )

        for order_number in range(1, args.orders + 1):
            sku, unit_price = randomizer.choice(PRODUCTS)
            quantity = randomizer.choices((1, 2, 3), weights=(78, 19, 3))[0]
            discount_pct = randomizer.choices(
                (0, 10, 15, 20), weights=(67, 16, 11, 6)
            )[0]
            subtotal = unit_price * quantity
            discounted_subtotal = round(subtotal * (1 - discount_pct / 100), 2)
            order_date = start_date + timedelta(
                days=randomizer.randint(0, date_span)
            )
            status = randomizer.choice(STATUSES)
            carrier = randomizer.choice(("ParcelNorth", "TrailPost", "CivicShip"))
            delay_days = (
                randomizer.choices((0, 1, 2, 3, 5), weights=(56, 20, 12, 8, 4))[0]
                if status in {"delivered", "returned"}
                else ""
            )

            writer.writerow(
                [
                    f"NS-{260000 + order_number}",
                    order_date.isoformat(),
                    randomizer.choices(REGIONS, weights=(72, 20, 8))[0],
                    randomizer.choices(CHANNELS, weights=(74, 26))[0],
                    sku,
                    quantity,
                    unit_price,
                    discount_pct,
                    f"{discounted_subtotal:.2f}",
                    status,
                    carrier,
                    delay_days,
                    randomizer.choice(
                        (
                            "Weekend Explorer",
                            "Trail Regular",
                            "Guide and Group Buyer",
                            "Gift and Seasonal Buyer",
                        )
                    ),
                    "yes",
                ]
            )

    print(f"Wrote {args.orders:,} synthetic orders to {args.output.resolve()}")


if __name__ == "__main__":
    main()
