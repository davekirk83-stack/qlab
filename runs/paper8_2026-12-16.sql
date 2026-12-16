CREATE TABLE IF NOT EXISTS pb8_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb8_trades (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT, sym TEXT, side TEXT, opened TEXT, closed TEXT, ret REAL, how TEXT);
INSERT OR REPLACE INTO pb8_equity (d, equity, shadow_equity, open_positions, closed_total, closed_shadow) VALUES ('2026-12-16', 1994.3972, 1995.5094, 1, 181, 900);
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-16', 'DAX', 'L', '2026-12-15 01:00:00+00:00', '2026-12-15 05:00:00+00:00', 0.001043, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-16', 'DAX', 'S', '2026-12-15 05:45:00+00:00', '2026-12-15 07:30:00+00:00', -0.003277, 'regime');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-16', 'DAX', 'L', '2026-12-15 11:15:00+00:00', '2026-12-15 12:30:00+00:00', 0.002760, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-16', 'NQ', 'L', '2026-12-15 14:45:00+00:00', '2026-12-15 16:00:00+00:00', 0.004104, 'sold');
