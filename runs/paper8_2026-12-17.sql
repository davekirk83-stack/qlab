CREATE TABLE IF NOT EXISTS pb8_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb8_trades (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT, sym TEXT, side TEXT, opened TEXT, closed TEXT, ret REAL, how TEXT);
INSERT OR REPLACE INTO pb8_equity (d, equity, shadow_equity, open_positions, closed_total, closed_shadow) VALUES ('2026-12-17', 1997.2050, 1993.6738, 1, 186, 925);
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-17', 'WALLST', 'L', '2026-12-16 14:30:00+00:00', '2026-12-16 14:45:00+00:00', 0.002977, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-17', 'WALLST', 'S', '2026-12-16 18:45:00+00:00', '2026-12-16 20:45:00+00:00', 0.002608, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-17', 'DAX', 'L', '2026-12-15 18:30:00+00:00', '2026-12-16 00:00:00+00:00', -0.003584, 'regime');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-17', 'DAX', 'L', '2026-12-16 14:30:00+00:00', '2026-12-16 16:30:00+00:00', 0.001502, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-17', 'NQ', 'S', '2026-12-16 20:15:00+00:00', '2026-12-16 21:00:00+00:00', 0.002128, 'regime');
