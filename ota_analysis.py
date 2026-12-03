
"""Pyro Internship Assignment, Part D: OTA delivery analysis and TBCD coding."""

import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"

# Upper limit belongs to the slot.
SLOTS = [
    ("0-5 min", 300),
    ("5-10 min", 600),
    ("10-15 min", 900),
    ("15-60 min", 3600),
    ("over 60 min", float("inf")),
]


def parse_time(text):
    """Return datetime or None for invalid/empty values."""
    if not isinstance(text, str) or not text.strip():
        return None

    try:
        return datetime.strptime(text.strip(), TIME_FORMAT)
    except ValueError:
        return None


def delivery_times(csv_path):
    """Return delivery times and TIMSIs not successfully delivered."""

    messages = defaultdict(list)

    with open(csv_path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)

        required_columns = {"TIMSI", "CDT", "MDT", "DLR_STATUS"}
        if not required_columns.issubset(reader.fieldnames or []):
            raise ValueError("CSV is missing required columns.")

        for row in reader:
            timsi = (row["TIMSI"] or "").strip()

            if not timsi:
                continue

            delivered = (
                (row["DLR_STATUS"] or "").strip().upper()
                == "DELIVERED"
            )

            messages[timsi].append(
                (
                    parse_time(row["CDT"]),
                    parse_time(row["MDT"]),
                    delivered
                )
            )

    times = {}
    not_delivered = []

    for timsi, rows in sorted(messages.items()):

        # Every message must be delivered and have valid timestamps.
        if not all(
            delivered and cdt is not None and mdt is not None
            for cdt, mdt, delivered in rows
        ):
            not_delivered.append(timsi)
            continue

        first_cdt = min(cdt for cdt, _, _ in rows)
        last_mdt = max(mdt for _, mdt, _ in rows)

        seconds = (last_mdt - first_cdt).total_seconds()

        # Reject negative delivery duration.
        if seconds < 0:
            not_delivered.append(timsi)
            continue

        times[timsi] = seconds

    return times, not_delivered


def slot_table(times):
    """Return slot label, count, percentage and cumulative percentage."""

    counts = [0] * len(SLOTS)

    for seconds in times.values():

        if seconds < 0:
            raise ValueError("Delivery time cannot be negative.")

        for i, (_, high) in enumerate(SLOTS):
            if seconds <= high:
                counts[i] += 1
                break

    total = len(times)

    table = []
    running = 0

    for (label, _), count in zip(SLOTS, counts):

        running += count

        percent = (
            100 * count / total if total else 0.0
        )

        cumulative = (
            100 * running / total if total else 0.0
        )

        table.append(
            (label, count, percent, cumulative)
        )

    return table


def print_table(table):

    print(f"{'Slot':<13}{'TIMSIs':>7}{'%':>9}{'Cum %':>9}")

    for label, count, percent, cumulative in table:

        print(
            f"{label:<13}{count:>7}"
            f"{percent:>9.2f}{cumulative:>9.2f}"
        )


def save_chart(table, path):

    labels = [row[0] for row in table]
    percents = [row[2] for row in table]

    fig, ax = plt.subplots(figsize=(8, 4.5))

    bars = ax.bar(labels, percents, color="gray")

    ax.bar_label(bars, fmt="%.2f%%", padding=3)

    ax.set_title("OTA delivery time of delivered TIMSIs")
    ax.set_xlabel("Delivery time slot")
    ax.set_ylabel("Percentage of delivered TIMSIs")

    ax.set_ylim(0, max(percents + [1]) * 1.2)

    ax.spines[["top", "right"]].set_visible(False)

    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def decode_tbcd(hex_string):
    """Decode TBCD hex, e.g. '21 43 F5' -> '12345'."""

    try:
        data = bytes.fromhex(hex_string)
    except (ValueError, TypeError):
        raise ValueError("Invalid hexadecimal input.")

    if not data:
        return ""

    digits = []

    for index, byte in enumerate(data):

        low = byte & 0x0F
        high = (byte >> 4) & 0x0F

        # Low nibble must always be a decimal digit.
        if low > 9:
            raise ValueError("Invalid TBCD low nibble.")

        digits.append(str(low))

        # F is permitted only as the final high-nibble filler.
        if high == 0x0F:

            if index != len(data) - 1:
                raise ValueError("TBCD filler found before final byte.")

            break

        if high > 9:
            raise ValueError("Invalid TBCD high nibble.")

        digits.append(str(high))

    return "".join(digits)


def encode_tbcd(digits):
    """Encode decimal digits as TBCD hex."""

    if not isinstance(digits, str):
        raise ValueError("Input must be a string.")

    if not digits or not (digits.isascii() and digits.isdigit()):
        raise ValueError("Input must contain only digits 0-9.")

    if len(digits) % 2:
        digits += "F"

    return " ".join(
        digits[i + 1] + digits[i]
        for i in range(0, len(digits), 2)
    )


def main():

    csv_path = BASE_DIR / "ota_report_sample.csv"

    if not csv_path.exists():
        raise FileNotFoundError(
            f"CSV file not found: {csv_path}"
        )

    times, not_delivered = delivery_times(csv_path)

    table = slot_table(times)

    print("\nOTA DELIVERY ANALYSIS")
    print_table(table)

    print("\nNot delivered:",
          ", ".join(not_delivered) or "none")

    print("\nTotal delivered TIMSIs:", len(times))
    print("Total not delivered TIMSIs:", len(not_delivered))

    chart_path = BASE_DIR / "ota_slots.png"
    save_chart(table, chart_path)

    print("\nChart saved:", chart_path)

    # TBCD demonstration.
    sample = "00 01 01 21 43 65 87 F9"

    decoded = decode_tbcd(sample)
    encoded = encode_tbcd("001010123456789")

    print("\nTBCD TESTING")
    print("Input hex:", sample)
    print("decode_tbcd:", decoded)
    print("encode_tbcd:", encoded)


if __name__ == "__main__":
    main()
