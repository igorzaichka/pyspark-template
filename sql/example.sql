-- Example SparkSQL query demonstrating project SQL style conventions.
-- See .sqlfluff for dialect and capitalisation rules.

SELECT
    e.id,
    e.name,
    e.department,
    SUM(e.salary) AS total_salary,
    COUNT(*) AS headcount
FROM
    employees AS e
WHERE
    e.status = 'active'
    AND e.hire_date >= '2020-01-01'
GROUP BY
    e.id,
    e.name,
    e.department
ORDER BY
    total_salary DESC
