CREATE TABLE IF NOT EXISTS pb8_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb8_trades (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT, sym TEXT, side TEXT, opened TEXT, closed TEXT, ret REAL, how TEXT);
INSERT OR REPLACE INTO pb8_equity (d, equity, shadow_equity, open_positions, closed_total, closed_shadow) VALUES ('2026-12-01', 1987.6016, 2000.8222, 0, 123, 610);
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-01', 'WALLST', 'S', '2026-11-30 02:30:00+00:00', '2026-11-30 06:15:00+00:00', 0.000637, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-01', 'WALLST', 'L', '2026-11-30 12:00:00+00:00', '2026-11-30 12:15:00+00:00', 0.001940, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-01', 'WALLST', 'S', '2026-11-30 14:30:00+00:00', '2026-11-30 14:45:00+00:00', 0.002441, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-01', 'NQ', 'S', '2026-11-30 20:45:00+00:00', '2026-11-30 21:00:00+00:00', 0.004625, 'regime');
