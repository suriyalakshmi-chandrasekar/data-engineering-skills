-- One calibrated rating per employee per annual cycle.
-- An employee with more than one calibrated rating is left out here and shows up in review_exceptions.sql.
WITH calibrated AS (
  SELECT
    r.reviewee_id,
    c.cycle_year,
    r.rating,
    count(*) OVER (PARTITION BY r.reviewee_id, c.cycle_year) AS ratings_in_cycle
  FROM review r
  JOIN review_cycle c ON c.cycle_id = r.cycle_id
  WHERE c.cycle_type = 'annual'
    AND r.is_calibrated = 1
    AND r.rating IS NOT NULL
)
SELECT
  u.employee_id,
  c.cycle_year,
  c.rating,
  CASE WHEN c.rating >= 4 THEN 1 ELSE 0 END AS is_top_performer
FROM calibrated c
JOIN review_user u ON u.user_id = c.reviewee_id
WHERE c.ratings_in_cycle = 1
  AND u.employee_id IS NOT NULL
