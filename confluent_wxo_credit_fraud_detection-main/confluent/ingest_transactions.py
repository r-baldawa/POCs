"""
ingest_transactions.py
======================
Ingest credit card transactions from JSONL file to Kafka topic.

This script reads transactions_kafka.jsonl and publishes each transaction
to the credit_card_transactions Kafka topic.

Usage:
    python ingest_transactions.py
"""

import os
import json
import logging
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Optional
from dotenv import load_dotenv
from confluent_kafka import Producer

load_dotenv()

# Setup logging
logging.basicConfig(
    format="%(asctime)s %(levelname)-8s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    level=logging.INFO,
)
log = logging.getLogger("transaction_ingester")

# Configuration
KAFKA_BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
KAFKA_TOPIC = os.environ.get("KAFKA_TOPIC_TRANSACTIONS", "credit_card_transactions")
INPUT_FILE = "sample_transaction/card_transactions.jsonl"
ENRICH_TRANSACTION_STATE = os.environ.get(
    "ENRICH_TRANSACTION_STATE", "true"
).lower() in {"1", "true", "yes"}

# Kafka configuration
kafka_config = {
    "bootstrap.servers": KAFKA_BOOTSTRAP_SERVERS,
    "security.protocol": "SASL_SSL",
    "sasl.mechanisms": "PLAIN",
    "sasl.username": os.environ.get("KAFKA_API_KEY", ""),
    "sasl.password": os.environ.get("KAFKA_API_SECRET", ""),
    "client.id": "transaction-ingester",
}


def delivery_report(err, msg):
    """Callback for message delivery reports."""
    if err:
        log.error("❌ Delivery failed for transaction %s: %s", 
                 msg.key().decode() if msg.key() else "unknown", err)
    else:
        log.info("✅ Transaction %s → topic=%s partition=%d offset=%d",
                msg.key().decode() if msg.key() else "unknown",
                msg.topic(), msg.partition(), msg.offset())


def parse_transaction_time(value: str) -> Optional[datetime]:
    """Parse ISO-8601 transaction timestamps from the mock JSONL file."""
    if not value:
        return None
    try:
        normalized = value.replace("Z", "+00:00")
        parsed = datetime.fromisoformat(normalized)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        return None


def is_declined(transaction: dict) -> bool:
    status = str(
        transaction.get("status")
        or transaction.get("decision")
        or transaction.get("authorization_status")
        or ""
    ).upper()
    return status in {"DECLINED", "DECLINE", "DENIED", "REJECTED"}


# def enrich_transaction_state(transaction: dict, user_state: dict) -> dict:
#     """
#     Add streaming-style state to a transaction before it is published.

#     This keeps the Flink SQL append-only while still giving downstream alerts
#     useful features. The logic is generic per user_id and does not rely on any
#     fixed mock user profile.
#     """
#     if not ENRICH_TRANSACTION_STATE:
#         return transaction

#     user_id = transaction.get("user_id", "unknown")
#     txn_time = parse_transaction_time(str(transaction.get("timestamp", "")))
#     amount = float(transaction.get("amount", 0) or 0)
#     history = user_state[user_id]

#     prior_amounts = history["amounts"]
#     prior_txns = history["recent_txns"]
#     previous_time = history["last_txn_time"]

#     if prior_amounts:
#         transaction["avg_spend_1yr"] = round(sum(prior_amounts) / len(prior_amounts), 2)
#     else:
#         transaction["avg_spend_1yr"] = None

#     if txn_time is not None:
#         cutoff = txn_time - timedelta(minutes=10)
#         while prior_txns and prior_txns[0]["timestamp"] < cutoff:
#             prior_txns.popleft()

#         transaction["txn_count_10min"] = len(prior_txns) + 1
#         transaction["decline_count_10min"] = sum(1 for item in prior_txns if item["declined"])
#         if is_declined(transaction):
#             transaction["decline_count_10min"] += 1

#         if previous_time is not None:
#             delta = txn_time - previous_time
#             transaction["minutes_since_last_txn"] = max(0, int(delta.total_seconds() // 60))
#         else:
#             transaction["minutes_since_last_txn"] = None
#     else:
#         transaction["txn_count_10min"] = 1
#         transaction["decline_count_10min"] = 1 if is_declined(transaction) else 0
#         transaction["minutes_since_last_txn"] = None

#     prior_amounts.append(amount)
#     if txn_time is not None:
#         prior_txns.append({"timestamp": txn_time, "declined": is_declined(transaction)})
#         history["last_txn_time"] = txn_time

#     return transaction

def enrich_transaction_state(transaction: dict, user_state: dict) -> dict:
    """
    Add streaming-style state to a transaction before it is published.

    This keeps the Flink SQL append-only while still giving downstream alerts
    useful features. The logic is generic per user_id and does not rely on any
    fixed mock user profile.
    """
    if not ENRICH_TRANSACTION_STATE:
        return transaction

    user_id = transaction.get("user_id", "unknown")
    txn_time = parse_transaction_time(str(transaction.get("timestamp", "")))
    amount = float(transaction.get("amount", 0) or 0)
    history = user_state[user_id]

    prior_amounts = history["amounts"]
    prior_txns = history["recent_txns"]
    previous_time = history["last_txn_time"]

    if prior_amounts:
        transaction["avg_spend_1yr"] = round(sum(prior_amounts) / len(prior_amounts), 2)
    else:
        transaction["avg_spend_1yr"] = None

    # --- Impossible travel: attach previous country ---
    prev_country = history.get("last_merchant_country")
    if prev_country is not None:
        transaction["prev_merchant_country"] = prev_country
    else:
        transaction["prev_merchant_country"] = None

    if txn_time is not None:
        cutoff = txn_time - timedelta(minutes=10)
        while prior_txns and prior_txns[0]["timestamp"] < cutoff:
            prior_txns.popleft()

        transaction["txn_count_10min"] = len(prior_txns) + 1
        transaction["decline_count_10min"] = sum(1 for item in prior_txns if item["declined"])
        if is_declined(transaction):
            transaction["decline_count_10min"] += 1

        if previous_time is not None:
            delta = txn_time - previous_time
            transaction["minutes_since_last_txn"] = max(0, int(delta.total_seconds() // 60))
        else:
            transaction["minutes_since_last_txn"] = None
    else:
        transaction["txn_count_10min"] = 1
        transaction["decline_count_10min"] = 1 if is_declined(transaction) else 0
        transaction["minutes_since_last_txn"] = None

    prior_amounts.append(amount)
    if txn_time is not None:
        prior_txns.append({"timestamp": txn_time, "declined": is_declined(transaction)})
        history["last_txn_time"] = txn_time

    # --- Update last merchant country for next transaction ---
    current_country = transaction.get("merchant_country")
    if current_country is not None:
        history["last_merchant_country"] = current_country.upper()

    return transaction

def load_transactions(input_file: str) -> list[dict]:
    """
    Load transactions from either the legacy JSONL file or a UC testcase JSON.

    UC files store transactions under a top-level "transactions" array, while
    the original demo file stores one transaction JSON object per line.
    """
    with open(input_file, "r", encoding="utf-8") as fh:
        content = fh.read().strip()

    if not content:
        return []

    if content[0] in "[{":
        try:
            payload = json.loads(content)
        except json.JSONDecodeError:
            payload = None

        if isinstance(payload, dict) and isinstance(payload.get("transactions"), list):
            return payload["transactions"]
        if isinstance(payload, list):
            return payload

    transactions = []
    for line_num, line in enumerate(content.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            transactions.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Failed to parse line {line_num}: {exc}") from exc

    return transactions


def ingest_transactions(
    input_file: str = INPUT_FILE,
    topic: str = KAFKA_TOPIC,
    key_field: str = "user_id",
    batch_size: int = 100,
) -> dict:
    """
    Ingest transactions from JSONL file to Kafka topic.
    
    Uses user_id as the message key to ensure all transactions for the same
    user go to the same partition (important for fraud detection and user analytics).
    
    Args:
        input_file: Path to JSONL file
        topic: Kafka topic name
        key_field: Field to use as Kafka message key (default: user_id)
        batch_size: Number of messages to buffer before flushing
        
    Returns:
        dict: Statistics about the ingestion
            {
                "total": int,
                "success": int,
                "failed": int,
            }
    """
    log.info("=" * 80)
    log.info("Credit Card Transaction Ingester")
    log.info("=" * 80)
    log.info("Input file      : %s", input_file)
    log.info("Kafka topic     : %s", topic)
    log.info("Bootstrap       : %s", KAFKA_BOOTSTRAP_SERVERS)
    log.info("Key field       : %s", key_field)
    log.info("State enrichment: %s", ENRICH_TRANSACTION_STATE)
    log.info("=" * 80)
    
    # Validate configuration
    if not os.environ.get("KAFKA_API_KEY"):
        log.error("KAFKA_API_KEY not set in environment")
        return {"total": 0, "success": 0, "failed": 0}
    
    if not os.environ.get("KAFKA_API_SECRET"):
        log.error("KAFKA_API_SECRET not set in environment")
        return {"total": 0, "success": 0, "failed": 0}
    
    if not os.path.exists(input_file):
        log.error("Input file not found: %s", input_file)
        return {"total": 0, "success": 0, "failed": 0}
    
    # Create producer
    producer = Producer(kafka_config)
    
    stats = {
        "total": 0,
        "success": 0,
        "failed": 0,
    }
    user_state = defaultdict(lambda: {
        "amounts": [],
        "recent_txns": deque(),
        "last_txn_time": None,
    })
    
    try:
        transactions = load_transactions(input_file)
        for line_num, transaction in enumerate(transactions, 1):
            try:
                if not isinstance(transaction, dict):
                    raise ValueError(f"transaction must be an object, got {type(transaction).__name__}")

                stats["total"] += 1
                transaction = enrich_transaction_state(transaction, user_state)

                # Extract key
                key = transaction.get(key_field, f"txn-{line_num}")

                # Produce to Kafka
                producer.produce(
                    topic=topic,
                    key=key.encode("utf-8"),
                    value=json.dumps(transaction).encode("utf-8"),
                    callback=delivery_report,
                )

                # Poll for delivery reports
                producer.poll(0)

                # Flush periodically
                if stats["total"] % batch_size == 0:
                    log.info("[PROGRESS] Sent %d transactions...", stats["total"])
                    producer.flush()

            except Exception as e:
                log.error("Failed to send transaction on line %d: %r", line_num, e)
                stats["failed"] += 1

        if not transactions:
            log.warning("No transactions found in input file: %s", input_file)

        # Final flush
        log.info("[FLUSH] Flushing remaining messages...")
        producer.flush()
        
        stats["success"] = stats["total"] - stats["failed"]
        
    except Exception as e:
        log.exception("Error during ingestion: %r", e)
    finally:
        producer.flush()
    
    return stats


def main():
    """Main entry point."""
    stats = ingest_transactions()
    
    log.info("=" * 80)
    log.info("Ingestion Complete")
    log.info("=" * 80)
    log.info("Total transactions : %d", stats["total"])
    log.info("Successfully sent  : %d", stats["success"])
    log.info("Failed             : %d", stats["failed"])
    log.info("=" * 80)
    
    if stats["failed"] > 0:
        log.warning("Some transactions failed to send. Check logs above.")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
