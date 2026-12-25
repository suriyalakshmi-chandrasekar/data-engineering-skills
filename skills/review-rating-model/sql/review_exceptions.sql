-- Rows a person has to look at. Empty result = safe to publish dim_review.
SELECT 'more than one calibrated rating' AS reason, r.reviewee_id AS user_id, c.cycle_year
FROM review r
JOIN review_cycle c ON c.cycle_id = r.cycle_id
WHERE c.cycle_type = 'annual' AND r.is_calibrated = 1 AND r.rating IS NOT NULL
GROUP BY r.reviewee_id, c.cycle_year
HAVING count(*) > 1
UNION ALL
SELECT DISTINCT 'no link to the HR employee ID', r.reviewee_id, c.cycle_year
FROM review r
JOIN review_cycle c ON c.cycle_id = r.cycle_id
LEFT JOIN review_user u ON u.user_id = r.reviewee_id
WHERE c.cycle_type = 'annual' AND r.is_calibrated = 1 AND r.rating IS NOT NULL
  AND u.employee_id IS NULL
UNION ALL
SELECT DISTINCT 'rating outside 1 to 5', r.reviewee_id, c.cycle_year
FROM review r
JOIN review_cycle c ON c.cycle_id = r.cycle_id
WHERE c.cycle_type = 'annual' AND r.is_calibrated = 1 AND r.rating NOT BETWEEN 1 AND 5
