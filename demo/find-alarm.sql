USE maaleservice;
-- Erstat teksten mellem anførselstegnene med measurement_id fra Postman.
SET @id = 'INDSAET-ID-HER';

SELECT m.id, m.turbine_id, m.measured_at, m.temperature_c, a.status AS alarmstatus
FROM measurements AS m
LEFT JOIN alarms AS a ON a.measurement_id = m.id
WHERE m.id = @id;

SELECT event_type
FROM domain_events
WHERE measurement_id = @id
ORDER BY CASE WHEN event_type = 'Sensor Value Received' THEN 1 ELSE 2 END;
