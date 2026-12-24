CREATE TABLE IF NOT EXISTS pb8_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb8_trades (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT, sym TEXT, side TEXT, opened TEXT, closed TEXT, ret REAL, how TEXT);
INSERT OR REPLACE INTO pb8_equity (d, equity, shadow_equity, open_positions, closed_total, closed_shadow) VALUES ('2026-12-24', 2004.6524, 1999.5036, 0, 205, 1020);
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-24', 'WALLST', 'S', '2026-12-23 07:00:00+00:00', '2026-12-23 08:15:00+00:00', 0.000585, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-24', 'DAX', 'S', '2026-12-22 23:45:00+00:00', '2026-12-23 00:15:00+00:00', -0.000600, 'regime');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-24', 'NQ', 'L', '2026-12-23 14:30:00+00:00', '2026-12-23 14:45:00+00:00', 0.006108, 'regime');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-24', 'NQ', 'S', '2026-12-23 14:30:00+00:00', '2026-12-23 14:45:00+00:00', -0.001416, 'regime');
