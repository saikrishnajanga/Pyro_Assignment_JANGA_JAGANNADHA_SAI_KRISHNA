-- Pyro Internship Assignment, Part C (MySQL 8)

-- Q8. Create the table and load the sample data
DROP TABLE IF EXISTS OTA_REPORT;

CREATE TABLE OTA_REPORT (
    TIMSI       VARCHAR(15) NOT NULL,      -- text, so leading zeros are kept
    MSG_SEQ     INT         NOT NULL,
    CDT         DATETIME    NOT NULL,
    MDT         DATETIME    NULL,          -- NULL = no final status received
    DLR_STATUS  ENUM('DELIVERED', 'FAILED') NOT NULL,
    PRIMARY KEY (TIMSI, MSG_SEQ)
);

INSERT INTO OTA_REPORT (TIMSI, MSG_SEQ, CDT, MDT, DLR_STATUS) VALUES
    ('001010000000001', 1, '2026-11-01 10:00:00', '2026-11-01 10:00:40', 'DELIVERED'),
    ('001010000000001', 2, '2026-11-01 10:00:05', '2026-11-01 10:01:30', 'DELIVERED'),
    ('001010000000002', 1, '2026-11-01 10:02:00', '2026-11-01 10:04:10', 'DELIVERED'),
    ('001010000000002', 2, '2026-11-01 10:02:10', '2026-11-01 10:06:20', 'DELIVERED'),
    ('001010000000003', 1, '2026-11-01 10:05:00', '2026-11-01 10:07:00', 'DELIVERED'),
    ('001010000000003', 2, '2026-11-01 10:05:30', '2026-11-01 10:12:45', 'DELIVERED'),
    ('001010000000004', 1, '2026-11-01 10:10:00', '2026-11-01 10:22:10', 'DELIVERED'),
    ('001010000000005', 1, '2026-11-01 10:15:00', '2026-11-01 10:20:00', 'DELIVERED'),
    ('001010000000005', 2, '2026-11-01 10:15:20', '2026-11-01 10:48:30', 'DELIVERED'),
    ('001010000000006', 1, '2026-11-01 10:20:00', '2026-11-01 12:05:00', 'DELIVERED'),
    ('001010000000007', 1, '2026-11-01 10:30:00', '2026-11-01 10:33:00', 'DELIVERED'),
    ('001010000000008', 1, '2026-11-01 10:40:00', NULL, 'FAILED');

-- Q9. Delivery time per TIMSI: first CDT to last MDT
-- A TIMSI with no MDT at all shows NULL.
SELECT
    TIMSI,
    MIN(CDT) AS first_cdt,
    MAX(MDT) AS last_mdt,
    TIMESTAMPDIFF(SECOND, MIN(CDT), MAX(MDT)) AS delivery_seconds,
    ROUND(TIMESTAMPDIFF(SECOND, MIN(CDT), MAX(MDT)) / 60, 2) AS delivery_minutes,
    CASE WHEN SUM(DLR_STATUS <> 'DELIVERED' OR MDT IS NULL) = 0
         THEN 'YES' ELSE 'NO' END AS fully_delivered
FROM OTA_REPORT
GROUP BY TIMSI
ORDER BY TIMSI;

-- Q10. Slot distribution of delivered TIMSIs
-- Rule: a TIMSI is delivered only if ALL its messages are DELIVERED and have an MDT.
-- Boundaries: the upper limit belongs to the slot (exactly 300 s is in 0-5 min).
WITH delivered AS (
    SELECT TIMSI, TIMESTAMPDIFF(SECOND, MIN(CDT), MAX(MDT)) AS secs
    FROM OTA_REPORT
    GROUP BY TIMSI
    HAVING SUM(DLR_STATUS <> 'DELIVERED' OR MDT IS NULL) = 0
),
slot_def AS (
    SELECT 1 AS slot_no, '0-5 min' AS slot_label, -1 AS low_s, 300 AS high_s
    UNION ALL SELECT 2, '5-10 min',    300, 600
    UNION ALL SELECT 3, '10-15 min',   600, 900
    UNION ALL SELECT 4, '15-60 min',   900, 3600
    UNION ALL SELECT 5, 'over 60 min', 3600, 2147483647
),
counts AS (
    SELECT s.slot_no, s.slot_label, COUNT(d.TIMSI) AS timsi_count
    FROM slot_def s
    LEFT JOIN delivered d ON d.secs > s.low_s AND d.secs <= s.high_s
    GROUP BY s.slot_no, s.slot_label
)
SELECT
    slot_label,
    timsi_count,
    ROUND(100.0 * timsi_count / NULLIF(SUM(timsi_count) OVER (), 0), 2) AS percentage,
    ROUND(100.0 * SUM(timsi_count) OVER (ORDER BY slot_no)
          / NULLIF(SUM(timsi_count) OVER (), 0), 2) AS cumulative_percentage
FROM counts
ORDER BY slot_no;

-- Q11. TIMSIs that were never delivered (not a single DELIVERED message)
SELECT TIMSI
FROM OTA_REPORT
GROUP BY TIMSI
HAVING SUM(DLR_STATUS = 'DELIVERED') = 0
ORDER BY TIMSI;

-- Q12. TIMESTAMPDIFF(MINUTE, ...) returns only completed minutes and drops the rest.
-- A delivery of 5 min 59 s would become 5 and be wrongly counted in the 0-5 min slot.
-- Seconds keep the full precision of the data, so slot boundaries are applied correctly.
