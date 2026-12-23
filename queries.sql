-- Сколько игр в каждом жанре
SELECT g.name AS genre, COUNT(gg.game_id) AS games
FROM games_genre AS g
LEFT JOIN games_game_genres AS gg ON g.id = gg.genre_id
GROUP BY g.id, g.name
ORDER BY games DESC, genre;

-- Внешние оценки с учётом количества отзывов
SELECT g.title, SUM(r.total_reviews) AS reviews,
       ROUND(10.0 * SUM(r.positive_reviews) / NULLIF(SUM(r.total_reviews), 0), 1) AS score
FROM games_game AS g
JOIN integrations_externalgame AS e ON g.id = e.game_id
JOIN integrations_externalreviewstats AS r ON r.external_game_id = e.id
GROUP BY g.id, g.title
ORDER BY reviews DESC LIMIT 10;

-- Состояние библиотеки по пользователям
SELECT user_id, status, COUNT(*) AS entries, SUM(favorite) AS favorites
FROM library_usergame
GROUP BY user_id, status
ORDER BY user_id, status;

-- Средняя оценка именно пользователей GameVault
SELECT g.title, COUNT(r.id) AS votes, ROUND(AVG(r.rating), 1) AS score
FROM games_review AS r
JOIN games_game AS g ON g.id = r.game_id
GROUP BY g.id, g.title
ORDER BY score DESC, votes DESC;

-- План запроса по составному индексу
EXPLAIN QUERY PLAN
SELECT game_id FROM library_usergame
WHERE user_id = 1 AND favorite = 1 ORDER BY added_at DESC;

PRAGMA integrity_check;
PRAGMA foreign_key_check;
