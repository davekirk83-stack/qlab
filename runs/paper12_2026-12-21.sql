CREATE TABLE IF NOT EXISTS pb12_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb12_trades (d TEXT, sym TEXT, kind TEXT, opened TEXT, closed TEXT, entry REAL, stop REAL, target REAL, r_mult REAL, how TEXT, shadow INTEGER);
INSERT OR REPLACE INTO pb12_equity VALUES ('2026-12-21', 1793.5736, 1816.0566, 10, 10, 9);
INSERT INTO pb12_trades VALUES ('2026-12-21', 'ONDOUSD', 'coin', '2026-12-17', '2026-12-20', 0.20587, 0.188454, 0.47223, -1.0236, 'stop', 1);