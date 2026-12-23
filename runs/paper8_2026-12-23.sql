CREATE TABLE IF NOT EXISTS pb8_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb8_trades (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT, sym TEXT, side TEXT, opened TEXT, closed TEXT, ret REAL, how TEXT);
INSERT OR REPLACE INTO pb8_equity (d, equity, shadow_equity, open_positions, closed_total, closed_shadow) VALUES ('2026-12-23', 2002.3118, 1999.9786, 1, 201, 1000);
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-23', 'WALLST', 'S', '2026-12-22 02:30:00+00:00', '2026-12-22 04:30:00+00:00', 0.000921, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-23', 'WALLST', 'L', '2026-12-22 10:00:00+00:00', '2026-12-22 11:00:00+00:00', 0.001434, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-23', 'WALLST', 'L', '2026-12-22 17:00:00+00:00', '2026-12-22 18:15:00+00:00', 0.001786, 'sold');
