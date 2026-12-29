INSERT OR REPLACE INTO pb5_equity (d, equity, shadow_equity, open_positions, closed_total, closed_shadow) VALUES ('2026-12-29', 1975.8552, 1989.6454, 0, 1, 1);
CREATE TABLE IF NOT EXISTS pb5_v11_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
INSERT OR REPLACE INTO pb5_v11_equity (d, equity, shadow_equity, open_positions, closed_total, closed_shadow) VALUES ('2026-12-29', 1776.9697, 1738.7303, 0, 16, 16);
INSERT INTO pb5_trades (d, sym, opened, closed, ret, how, shadow) VALUES ('2026-12-29', 'INJUSD@v11', '2026-12-25 08:00:00+00:00', '2026-12-28 08:00:00+00:00', -0.080483, 'stop', 0);
INSERT INTO pb5_trades (d, sym, opened, closed, ret, how, shadow) VALUES ('2026-12-29', 'XRPUSD@v11', '2026-12-25 04:00:00+00:00', '2026-12-28 04:00:00+00:00', -0.060982, 'stop', 0);
INSERT INTO pb5_trades (d, sym, opened, closed, ret, how, shadow) VALUES ('2026-12-29', 'UNIUSD@v11', '2026-12-25 04:00:00+00:00', '2026-12-29 00:00:00+00:00', 0.062408, 'hold', 1);
INSERT INTO pb5_trades (d, sym, opened, closed, ret, how, shadow) VALUES ('2026-12-29', 'INJUSD', '2026-12-25 08:00:00+00:00', '2026-12-28 08:00:00+00:00', -0.080483, 'stop', 0);
INSERT INTO pb5_trades (d, sym, opened, closed, ret, how, shadow) VALUES ('2026-12-29', 'UNIUSD', '2026-12-25 08:00:00+00:00', '2026-12-28 08:00:00+00:00', -0.034515, 'hold', 1);