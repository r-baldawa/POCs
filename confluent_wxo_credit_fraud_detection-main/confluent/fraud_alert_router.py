"""
fraud_alert_router.py
=====================

Consume candidate fraud alerts from the Confluent `anomaly_alerts` topic.

Each candidate alert is sent directly to the configured watsonx Orchestrate
fraud brain agent as a single JSON object.

Usage:
    python3 fraud_alert_router.py
"""

from __future__ import annotations

import json
import logging
import os
import time
from datetime import datetime, timedelta, timezone
from json import JSONDecodeError
from typing import Optional

import requests
import urllib3
from confluent_kafka import Consumer, KafkaException
from dotenv import load_dotenv

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
load_dotenv()


# Logging
logging.basicConfig(
    format="%(asctime)s %(levelname)-8s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    level=getattr(logging, os.environ.get("LOG_LEVEL", "INFO").upper(), logging.INFO),
)
log = logging.getLogger("fraud_alert_router")


# Kafka config
KAFKA_BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "")
KAFKA_API_KEY = os.environ.get("KAFKA_API_KEY", "")
KAFKA_API_SECRET = os.environ.get("KAFKA_API_SECRET", "")

FRAUD_ALERT_TOPIC = os.environ.get("FRAUD_ALERT_TOPIC", "anomaly_alerts")
FRAUD_ALERT_GROUP_ID = os.environ.get("FRAUD_ALERT_GROUP_ID", "fraud-alert-router")
FRAUD_ALERT_OFFSET_RESET = os.environ.get("FRAUD_ALERT_OFFSET_RESET", "latest")
FRAUD_ALERT_BATCH_SIZE = int(os.environ.get("FRAUD_ALERT_BATCH_SIZE", "1"))
FRAUD_ALERT_FLUSH_SECONDS = float(os.environ.get("FRAUD_ALERT_FLUSH_SECONDS", "5"))
FRAUD_ALERT_RETRY_SECONDS = float(os.environ.get("FRAUD_ALERT_RETRY_SECONDS", "5"))
FRAUD_ALERT_DRY_RUN = os.environ.get("FRAUD_ALERT_DRY_RUN", "").lower() in {"1", "true", "yes"}
FRAUD_ALERT_DEDUPE_BY_TRANSACTION_ID = os.environ.get(
    "FRAUD_ALERT_DEDUPE_BY_TRANSACTION_ID", "true"
).lower() in {"1", "true", "yes"}


# WXO config
WXO_API_KEY = os.environ.get("WXO_API_KEY", "")
WXO_BASE_URL = os.environ.get("WXO_BASE_URL", "").rstrip("/")
FRAUD_BRAIN_AGENT_ID = os.environ.get("FRAUD_BRAIN_AGENT_ID", "").strip()
FRAUD_NOTIFICATION_EMAIL = os.environ.get(
    "FRAUD_NOTIFICATION_EMAIL",
    os.environ.get("DEFAULT_USER_EMAIL", ""),
).strip()

_token: Optional[str] = None
_token_expiry: Optional[datetime] = None


def validate_env() -> list[str]:
    missing = []
    if not KAFKA_BOOTSTRAP_SERVERS:
        missing.append("KAFKA_BOOTSTRAP_SERVERS")
    if not KAFKA_API_KEY:
        missing.append("KAFKA_API_KEY")
    if not KAFKA_API_SECRET:
        missing.append("KAFKA_API_SECRET")
    if not FRAUD_ALERT_DRY_RUN:
        if not WXO_BASE_URL:
            missing.append("WXO_BASE_URL")
        if not WXO_API_KEY:
            missing.append("WXO_API_KEY")
        if not FRAUD_BRAIN_AGENT_ID:
            missing.append("FRAUD_BRAIN_AGENT_ID")
        if not FRAUD_NOTIFICATION_EMAIL:
            missing.append("FRAUD_NOTIFICATION_EMAIL")
    return missing


def make_consumer() -> Consumer:
    return Consumer({
        "bootstrap.servers": KAFKA_BOOTSTRAP_SERVERS,
        "security.protocol": "SASL_SSL",
        "sasl.mechanisms": "PLAIN",
        "sasl.username": KAFKA_API_KEY,
        "sasl.password": KAFKA_API_SECRET,
        "group.id": FRAUD_ALERT_GROUP_ID,
        "client.id": "fraud-alert-router",
        "auto.offset.reset": FRAUD_ALERT_OFFSET_RESET,
        "enable.auto.commit": False,
    })


def parse_json_response(resp: requests.Response) -> dict:
    try:
        return resp.json()
    except ValueError:
        return {"raw": resp.text}


def get_token() -> str:
    global _token, _token_expiry
    now = datetime.now(timezone.utc)

    if _token and _token_expiry and now < _token_expiry:
        return _token

    log.info("[AUTH] fetching IAM token...")
    resp = requests.post(
        "https://iam.cloud.ibm.com/identity/token",
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        },
        data={
            "grant_type": "urn:ibm:params:oauth:grant-type:apikey",
            "apikey": WXO_API_KEY,
        },
        timeout=15,
    )
    resp.raise_for_status()
    body = resp.json()
    _token = body["access_token"]
    expires_in = body.get("expires_in", 3600)
    _token_expiry = now + timedelta(seconds=max(60, expires_in - 300))

    return _token


def decode_alert(raw_value: bytes) -> dict:
    value = raw_value.decode("utf-8", errors="replace")
    try:
        return json.loads(value)
    except JSONDecodeError:
        return json.loads(value, strict=False)


def extract_assistant_reply(body: dict) -> str:
    choices = body.get("choices", [])
    if choices and isinstance(choices[0], dict):
        message = choices[0].get("message", {})
        if isinstance(message, dict):
            content = message.get("content", "")
            if isinstance(content, str):
                return content.strip()
    return ""


def alert_summary(alert: dict) -> str:
    tx_id = alert.get("transaction_id", "unknown")
    user_id = alert.get("user_id", "unknown")
    amount = alert.get("amount", "?")
    country = alert.get("merchant_country", "?")
    rules = alert.get("flink_state", {}).get("rules_matched", [])
    return f"{tx_id}/{user_id}/amount={amount}/country={country}/rules={rules}"


def with_notification_email(alert: dict) -> dict:
    enriched = dict(alert)
    if FRAUD_NOTIFICATION_EMAIL:
        enriched["email"] = FRAUD_NOTIFICATION_EMAIL
    return enriched


def invoke_brain_agent(alert: dict) -> dict:
    alert = with_notification_email(alert)

    if FRAUD_ALERT_DRY_RUN:
        return {
            "mode": "dry_run",
            "url": None,
            "body": alert,
            "assistant_reply": "DRY_RUN",
        }

    token = get_token()
    url = f"{WXO_BASE_URL}/v1/orchestrate/{FRAUD_BRAIN_AGENT_ID}/chat/completions"
    alert_json = json.dumps(alert, ensure_ascii=False)
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    payloads = [
        {
            "messages": [{"role": "user", "content": alert_json}],
            "additional_parameters": {"temperature": 0},
            "context": {},
            "stream": False,
        },
        {
            "messages": [{"role": "user", "content": alert_json}],
            "stream": False,
        },
    ]

    attempts = []
    for payload in payloads:
        resp = requests.post(url, json=payload, headers=headers, timeout=120, verify=False)
        body = parse_json_response(resp)
        if resp.ok:
            return {
                "mode": "wxo_agent",
                "url": url,
                "body": body,
                "assistant_reply": extract_assistant_reply(body),
            }
        attempts.append({
            "status_code": resp.status_code,
            "body": body,
        })

    raise RuntimeError(
        "Fraud brain agent invocation failed: "
        + json.dumps(attempts, ensure_ascii=True)
    )


def flush_batch(consumer: Consumer, batch: list[tuple[object, dict]]) -> None:
    if not batch:
        return

    log.info("[BATCH] processing %d alert(s)", len(batch))

    for msg, alert in batch:
        summary = alert_summary(alert)
        log.info("[SEND] sending single alert JSON to agent: %s", summary)
        result = invoke_brain_agent(alert)
        log.info(
            "[SENT] transaction=%s mode=%s via=%s",
            alert.get("transaction_id", "unknown"),
            result.get("mode", "wxo_agent"),
            result.get("url"),
        )
        log.info("[SENT] response=%s", json.dumps(result.get("body", {}), ensure_ascii=True)[:900])
        if result.get("assistant_reply"):
            log.info("[SENT] agent_reply=%s", result["assistant_reply"][:1500])
        consumer.commit(msg)


def main() -> int:
    missing = validate_env()
    if missing:
        raise SystemExit("Missing required configuration: " + ", ".join(missing))

    log.info("[MAIN] fraud alert router starting")
    log.info("[MAIN] topic             : %s", FRAUD_ALERT_TOPIC)
    log.info("[MAIN] group id          : %s", FRAUD_ALERT_GROUP_ID)
    log.info("[MAIN] offset reset      : %s", FRAUD_ALERT_OFFSET_RESET)
    log.info("[MAIN] batch size        : %s", FRAUD_ALERT_BATCH_SIZE)
    log.info("[MAIN] flush seconds     : %s", FRAUD_ALERT_FLUSH_SECONDS)
    log.info("[MAIN] dedupe tx ids      : %s", FRAUD_ALERT_DEDUPE_BY_TRANSACTION_ID)
    log.info("[MAIN] dry run           : %s", FRAUD_ALERT_DRY_RUN)
    log.info("[MAIN] fraud brain agent : %s", FRAUD_BRAIN_AGENT_ID)
    log.info("[MAIN] notification email: %s", FRAUD_NOTIFICATION_EMAIL)

    consumer = make_consumer()
    consumer.subscribe([FRAUD_ALERT_TOPIC])

    batch: list[tuple[object, dict]] = []
    batch_started_at: Optional[float] = None
    seen_transaction_ids: set[str] = set()

    try:
        while True:
            msg = consumer.poll(1.0)
            now = time.monotonic()

            if msg is not None:
                if msg.error():
                    raise KafkaException(msg.error())

                try:
                    alert = decode_alert(msg.value())
                except Exception as exc:
                    log.exception(
                        "[SKIP] failed to decode alert partition=%s offset=%s: %r",
                        msg.partition(),
                        msg.offset(),
                        exc,
                    )
                    consumer.commit(msg)
                    continue

                log.info(
                    "[ALERT] transaction=%s user=%s partition=%s offset=%s",
                    alert.get("transaction_id", "unknown"),
                    alert.get("user_id", "unknown"),
                    msg.partition(),
                    msg.offset(),
                )

                transaction_id = str(alert.get("transaction_id") or "")
                if (
                    FRAUD_ALERT_DEDUPE_BY_TRANSACTION_ID
                    and transaction_id
                    and transaction_id in seen_transaction_ids
                ):
                    log.info("[SKIP] duplicate transaction_id=%s", transaction_id)
                    consumer.commit(msg)
                    continue

                if FRAUD_ALERT_DEDUPE_BY_TRANSACTION_ID and transaction_id:
                    seen_transaction_ids.add(transaction_id)

                batch.append((msg, alert))
                if batch_started_at is None:
                    batch_started_at = now

            should_flush_by_size = len(batch) >= FRAUD_ALERT_BATCH_SIZE
            should_flush_by_age = (
                bool(batch)
                and batch_started_at is not None
                and now - batch_started_at >= FRAUD_ALERT_FLUSH_SECONDS
            )

            if should_flush_by_size or should_flush_by_age:
                try:
                    flush_batch(consumer, batch)
                    batch.clear()
                    batch_started_at = None
                except Exception as exc:
                    log.exception("[PROCESS] failed to send batch: %r", exc)
                    time.sleep(FRAUD_ALERT_RETRY_SECONDS)

    except KeyboardInterrupt:
        log.info("[MAIN] stopping...")
        if batch:
            flush_batch(consumer, batch)
    finally:
        consumer.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
