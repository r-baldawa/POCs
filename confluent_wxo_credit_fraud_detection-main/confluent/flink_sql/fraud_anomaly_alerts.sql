-- =============================================================================
-- Flink SQL: Credit Card Fraud Candidate Alerts
-- =============================================================================
-- Source : credit_card_transactions  (Kafka, written by ingest_transactions.py)
-- Sink   : anomaly_alerts            (Kafka, consumed by fraud_alert_router.py)
--
-- Purpose:
--   Build lightweight candidate anomaly alerts.
--   The downstream WXO fraud brain agent performs final risk scoring, flag type
--   selection, reasoning, and any follow-up actions.
--
-- Current transaction payload fields:
--   transaction_id, user_id, card_last4, amount, mcc, merchant_country,
--   channel, timestamp
--
-- Future-compatible optional fields:
--   status / decision / authorization_status  -> used for decline_count_10min
--   home_country                              -> used for foreign_country
--   prev_merchant_country                     -> used for impossible_travel
--
-- Notes:
--   - This query is append-only. It avoids OVER/window aggregations because
--     those can produce update/delete changelog records, while a plain Kafka
--     topic sink such as anomaly_alerts accepts append records only.
--   - If upstream later adds txn_count_10min, decline_count_10min, or
--     minutes_since_last_txn to each message, this query will pass them through.
--     Until then it uses append-safe defaults.
--
-- =============================================================================

INSERT INTO `default`.`cluster_0`.`anomaly_alerts`

WITH raw_values AS (
    SELECT
        CAST(val AS STRING) AS val_str
    FROM `default`.`cluster_0`.`credit_card_transactions`
),

parsed_transactions AS (
    SELECT
        val_str,

        JSON_VALUE(val_str, '$.transaction_id') AS transaction_id,
        JSON_VALUE(val_str, '$.user_id') AS user_id,
        JSON_VALUE(val_str, '$.card_last4') AS card_last4,
        CAST(JSON_VALUE(val_str, '$.amount') AS DOUBLE) AS amount,
        JSON_VALUE(val_str, '$.mcc') AS mcc,
        UPPER(JSON_VALUE(val_str, '$.merchant_country')) AS merchant_country,
        JSON_VALUE(val_str, '$.channel') AS channel,
        JSON_VALUE(val_str, '$.timestamp') AS transaction_ts,
        TO_TIMESTAMP(
            JSON_VALUE(val_str, '$.timestamp'),
            'yyyy-MM-dd''T''HH:mm:ss''Z'''
        ) AS txn_time,

        UPPER(COALESCE(
            JSON_VALUE(val_str, '$.status'),
            JSON_VALUE(val_str, '$.decision'),
            JSON_VALUE(val_str, '$.authorization_status'),
            ''
        )) AS auth_status,

        UPPER(JSON_VALUE(val_str, '$.home_country')) AS home_country,
        CAST(JSON_VALUE(val_str, '$.avg_spend_1yr') AS DOUBLE) AS avg_spend_1yr,
        CAST(JSON_VALUE(val_str, '$.txn_count_10min') AS BIGINT) AS txn_count_10min,
        CAST(JSON_VALUE(val_str, '$.decline_count_10min') AS BIGINT) AS decline_count_10min,
        CAST(JSON_VALUE(val_str, '$.minutes_since_last_txn') AS BIGINT) AS minutes_since_last_txn,
        UPPER(JSON_VALUE(val_str, '$.prev_merchant_country')) AS prev_merchant_country

    FROM raw_values
),

raw_transactions AS (
    SELECT *
    FROM parsed_transactions
    WHERE transaction_id IS NOT NULL
      AND user_id IS NOT NULL
      AND amount IS NOT NULL
      AND txn_time IS NOT NULL
),

scored AS (
    SELECT
        *,

        CASE
            WHEN avg_spend_1yr IS NOT NULL AND amount >= avg_spend_1yr * 5 THEN TRUE
            ELSE FALSE
        END AS rule_amount_5x_avg,

        CASE
            WHEN avg_spend_1yr IS NOT NULL AND amount >= avg_spend_1yr * 3 THEN TRUE
            ELSE FALSE
        END AS rule_amount_3x_avg,

        CASE
            WHEN amount >= 1000 THEN TRUE
            ELSE FALSE
        END AS rule_high_amount,

        CASE
            WHEN amount >= 5000 THEN TRUE
            ELSE FALSE
        END AS rule_extreme_amount,

        CASE
            WHEN merchant_country IS NOT NULL
             AND home_country IS NOT NULL
             AND merchant_country <> home_country THEN TRUE
            ELSE FALSE
        END AS rule_foreign_country,

        CASE
            WHEN merchant_country IN ('NG', 'RU', 'PK', 'VN', 'UA', 'KP', 'VE', 'MM') THEN TRUE
            ELSE FALSE
        END AS rule_high_risk_country,

        CASE
            WHEN mcc IN ('6051', '7995', '6012', '4829', '5999', '5966', '5967', '5969', '7273', '7800', '6300') THEN TRUE
            ELSE FALSE
        END AS rule_high_risk_mcc,

        CASE
            WHEN COALESCE(txn_count_10min, 1) >= 3 THEN TRUE
            ELSE FALSE
        END AS rule_velocity_burst,

        CASE
            WHEN COALESCE(decline_count_10min, 0) >= 2 THEN TRUE
            ELSE FALSE
        END AS rule_decline_burst,

        CASE
            WHEN prev_merchant_country IS NOT NULL
             AND merchant_country IS NOT NULL
             AND prev_merchant_country <> merchant_country
             AND minutes_since_last_txn IS NOT NULL
             AND minutes_since_last_txn <= 60
            THEN TRUE
            ELSE FALSE
        END AS rule_impossible_travel

    FROM raw_transactions
),

alerts AS (
    SELECT
        *,
        REGEXP_REPLACE(
            CONCAT(
                CASE WHEN rule_amount_5x_avg THEN '"amount_5x_avg",' ELSE '' END,
                CASE WHEN rule_amount_3x_avg AND NOT rule_amount_5x_avg THEN '"amount_3x_avg",' ELSE '' END,
                CASE WHEN rule_extreme_amount THEN '"extreme_amount",' ELSE '' END,
                CASE WHEN rule_high_amount THEN '"high_amount",' ELSE '' END,
                CASE WHEN rule_foreign_country THEN '"foreign_country",' ELSE '' END,
                CASE WHEN rule_high_risk_country THEN '"high_risk_country",' ELSE '' END,
                CASE WHEN rule_high_risk_mcc THEN '"high_risk_mcc",' ELSE '' END,
                CASE WHEN rule_velocity_burst THEN '"velocity_burst",' ELSE '' END,
                CASE WHEN rule_decline_burst THEN '"decline_burst",' ELSE '' END,
                CASE WHEN rule_impossible_travel THEN '"impossible_travel",' ELSE '' END
            ),
            ',$',
            ''
        ) AS rules_body
    FROM scored
    WHERE rule_amount_5x_avg
       OR rule_extreme_amount
       OR rule_impossible_travel
       OR (
            rule_high_amount
            AND (
                rule_foreign_country
                OR rule_high_risk_country
                OR rule_high_risk_mcc
                OR rule_velocity_burst
                OR rule_decline_burst
            )
        )
       OR (
            rule_amount_3x_avg
            AND (
                rule_foreign_country
                OR rule_high_risk_country
                OR rule_high_risk_mcc
            )
        )
       OR (
            rule_foreign_country
            AND (
                rule_high_risk_country
                OR rule_high_risk_mcc
                OR rule_decline_burst
            )
        )
       OR (
            rule_high_risk_mcc
            AND (
                rule_high_risk_country
                OR rule_velocity_burst
                OR rule_decline_burst
            )
        )
       OR (
            rule_velocity_burst
            AND rule_decline_burst
        )
)

SELECT
    CAST(user_id AS BYTES) AS `key`,

    CAST(CONCAT(
        '{"transaction_id":"', transaction_id,
        '","user_id":"', user_id,
        '","card_last4":"', COALESCE(card_last4, ''),
        '","amount":', CAST(ROUND(amount, 2) AS STRING),
        ',"mcc":"', COALESCE(mcc, ''),
        '","merchant_country":"', COALESCE(merchant_country, ''),
        '","channel":"', COALESCE(channel, ''),
        '","timestamp":"', transaction_ts,
        '","flink_state":{',
            '"avg_spend_1yr":',
                CASE
                    WHEN avg_spend_1yr IS NULL THEN 'null'
                    ELSE CAST(ROUND(avg_spend_1yr, 2) AS STRING)
                END,
            ',"txn_count_10min":', CAST(COALESCE(txn_count_10min, 1) AS STRING),
            ',"decline_count_10min":', CAST(COALESCE(decline_count_10min, 0) AS STRING),
            ',"minutes_since_last_txn":',
                CASE
                    WHEN minutes_since_last_txn IS NULL THEN 'null'
                    ELSE CAST(minutes_since_last_txn AS STRING)
                END,
            ',"prev_merchant_country":"', COALESCE(prev_merchant_country, ''),
            '","rules_matched":[', rules_body, ']',
        '}}'
    ) AS BYTES) AS `val`

FROM alerts;