CREATE TABLE IF NOT EXISTS pb10_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb10_trades (d TEXT, sym TEXT, opened TEXT, closed TEXT, ret REAL, how TEXT, shadow INTEGER);
INSERT OR REPLACE INTO pb10_equity (d, equity, shadow_equity, open_positions, closed_total, closed_shadow) VALUES ('2026-12-26', 1994.7573, 1995.4096, 0, 1, 1);
CREATE TABLE IF NOT EXISTS pb10_cloud (d TEXT PRIMARY KEY, cloud_equity REAL, closed_cloud INTEGER);
INSERT OR REPLACE INTO pb10_cloud VALUES ('2026-12-26', 2000.0000, 0);
CREATE TABLE IF NOT EXISTS pb10_trade_cloud (sym TEXT, opened TEXT, cloud INTEGER, PRIMARY KEY (sym, opened));
INSERT OR REPLACE INTO pb10_trade_cloud VALUES ('LTCUSD', '2026-12-24 21:00:00+00:00', 0);
INSERT INTO pb10_trades (d, sym, opened, closed, ret, how, shadow) VALUES ('2026-12-26', 'LTCUSD', '2026-12-24 21:00:00+00:00', '2026-12-25 18:00:00+00:00', -0.026213, 'trend_flip', 0);