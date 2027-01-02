CREATE TABLE IF NOT EXISTS pb12_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb12_trades (d TEXT, sym TEXT, kind TEXT, opened TEXT, closed TEXT, entry REAL, stop REAL, target REAL, r_mult REAL, how TEXT, shadow INTEGER);
INSERT OR REPLACE INTO pb12_equity VALUES ('2027-01-02', 1631.2135, 1648.0941, 11, 19, 17);
INSERT INTO pb12_trades VALUES ('2027-01-02', 'XRPUSD', 'coin', '2026-12-22', '2027-01-01', 0.7787, 0.726807, 1.3982, -1.0300, 'stop', 0);