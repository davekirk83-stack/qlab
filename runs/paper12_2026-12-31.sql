CREATE TABLE IF NOT EXISTS pb12_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb12_trades (d TEXT, sym TEXT, kind TEXT, opened TEXT, closed TEXT, entry REAL, stop REAL, target REAL, r_mult REAL, how TEXT, shadow INTEGER);
INSERT OR REPLACE INTO pb12_equity VALUES ('2026-12-31', 1739.0213, 1711.6239, 17, 13, 14);
INSERT INTO pb12_trades VALUES ('2026-12-31', 'QNTUSD', 'coin', '2026-12-22', '2026-12-30', 124.14, 111.986, 224.62, -1.0204, 'stop', 0);
INSERT INTO pb12_trades VALUES ('2026-12-31', 'AGG', 'etf', '2026-12-18', '2026-12-30', 95.54, 95.165, 96.79, -1.2548, 'stop', 1);
INSERT INTO pb12_trades VALUES ('2026-12-31', 'TLT', 'etf', '2026-12-23', '2026-12-30', 79.89, 79.22, 82.81, -1.1192, 'stop', 1);