CREATE TABLE IF NOT EXISTS pb9_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb9_trades (d TEXT, sym TEXT, opened TEXT, closed TEXT, ret REAL, how TEXT, shadow INTEGER);
INSERT OR REPLACE INTO pb9_equity (d, equity, shadow_equity, open_positions, closed_total, closed_shadow) VALUES ('2026-12-28', 1977.5196, 1989.6535, 0, 5, 3);
INSERT INTO pb9_trades (d, sym, opened, closed, ret, how, shadow) VALUES ('2026-12-28', 'BTCUSD', '2026-12-24 06:00:00+00:00', '2026-12-28 00:00:00+00:00', 0.010155, 'trend_flip', 0);
INSERT INTO pb9_trades (d, sym, opened, closed, ret, how, shadow) VALUES ('2026-12-28', 'BTCUSD', '2026-12-27 15:00:00+00:00', '2026-12-28 00:00:00+00:00', -0.035505, 'trend_flip', 0);
INSERT INTO pb9_trades (d, sym, opened, closed, ret, how, shadow) VALUES ('2026-12-28', 'ETHUSD', '2026-12-27 09:00:00+00:00', '2026-12-28 00:00:00+00:00', -0.030273, 'trend_flip', 0);
INSERT INTO pb9_trades (d, sym, opened, closed, ret, how, shadow) VALUES ('2026-12-28', 'BTCUSD', '2026-12-24 18:00:00+00:00', '2026-12-28 00:00:00+00:00', -0.004897, 'trend_flip', 1);
INSERT INTO pb9_trades (d, sym, opened, closed, ret, how, shadow) VALUES ('2026-12-28', 'BTCUSD', '2026-12-25 03:00:00+00:00', '2026-12-28 00:00:00+00:00', -0.026900, 'trend_flip', 1);